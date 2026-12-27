"""Find the fastest load settings for this PC with a test shaped like real assistant work.

Each candidate reloads the current model in Unsloth Studio, reads a long prompt, writes code, then reads
a tool result and continues. A setting that looks faster is measured again, in turns with the best one so
far, and wins only if the gain is larger than the normal variation between runs. Context size, model and
GPU layers never change. The owner decides whether to keep the result. Nothing runs in the background.
"""
import argparse
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

D = Path(__file__).resolve().parent
SAVED = D/'Speed profile.json'
BASE = 'http://127.0.0.1:8888'
SPARE_MIB = 400
MIN_GAIN = .04  # Smaller gains are not worth a change.
MAX_CHANCE = .01  # How often shuffled timings may show a gain this large.
CARRY = ('gpu_memory_mode', 'gpu_layers', 'n_cpu_moe', 'cache_type_kv', 'disable_vision', 'speculative_type',
         'n_batch', 'n_ubatch', 'ctx_checkpoints', 'cache_ram', 'spec_draft_n_max')


class Studio:
    def __init__(self):
        import requests
        from unsloth_cli.commands import start
        self.http = requests.Session()
        self.http.trust_env = False
        self.http.headers['Authorization'] = 'Bearer '+start._agent_api_key(BASE, None)

    def status(self):
        reply = self.http.get(BASE+'/api/inference/status', timeout=30, allow_redirects=False)
        reply.raise_for_status()
        return reply.json()

    def load(self, options):
        reply = self.http.post(BASE+'/api/inference/load', json=options, timeout=900, allow_redirects=False)
        if not reply.ok:
            raise RuntimeError(f'load refused, HTTP {reply.status_code}')
        for _ in range(120):
            state = self.status()
            if state.get('active_model') and not state.get('loading'):
                return state
            time.sleep(1)
        raise RuntimeError('model did not finish loading')

    def chat(self, model, messages, tokens, thread):
        """(seconds to first token, tokens written, seconds writing, text). No seed: a fixed seed turns caching off."""
        body = dict(model=model, messages=messages, stream=True, stream_options=dict(include_usage=True), temperature=.15,
                    reasoning_effort='low', enable_tools=False, max_tokens=tokens, thread_id=thread)
        start, first, used, text = time.monotonic(), None, 0, ''
        with self.http.post(BASE+'/v1/chat/completions', json=body, stream=True, timeout=900, allow_redirects=False) as reply:
            reply.raise_for_status()
            for line in reply.iter_lines(chunk_size=1):
                if not line.startswith(b'data:') or line[5:].strip() == b'[DONE]':
                    continue
                frame = json.loads(line[5:])
                used = (frame.get('usage') or {}).get('completion_tokens') or used
                for choice in frame.get('choices') or []:
                    delta = choice.get('delta') or {}
                    piece = delta.get('content') or delta.get('reasoning_content') or ''
                    if piece:
                        first = first or time.monotonic()
                        text += delta.get('content') or ''
        end = time.monotonic()
        if first is None or used < 8:
            raise RuntimeError('the model gave no usable output')
        return first-start, used, end-first, text


def free_vram():
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=memory.free,memory.total', '--format=csv,noheader,nounits'], capture_output=True,
                             text=True, timeout=10, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
        return tuple(int(x) for x in out.splitlines()[0].split(','))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def workload(size):
    """New text each time, so one candidate never benefits from another's cache."""
    tag = uuid.uuid4().hex[:8]
    code = '\n'.join(f'def step_{tag}_{i}(rows, limit={i}):\n    """Return rows above {i}."""\n    return [r for r in rows if r["value"] > limit and r["kind"] == "{i%7}"]\n'
                     for i in range(max(4, size//45)))
    ask = [dict(role='system', content=f'Session {tag}. You are a careful programmer.'),
           dict(role='user', content='Here is a module.\n```python\n'+code+'```\nRewrite the first six functions with type hints and short docstrings. Code only.')]
    result = json.dumps(dict(passed=False, output='\n'.join(f'test_{i} ... ok' for i in range(60))+f'\nNameError: name step_{tag}_3x is not defined'))
    return ask, dict(role='user', content='Test output:\n'+result+'\nFix the problem. Show only the corrected function.')


def measure(studio, model, size=8000, tokens=320, rounds=4):
    rows = []
    for _ in range(rounds+1):
        ask, follow = workload(size)
        thread = 'speed-'+uuid.uuid4().hex
        read, used, wrote, text = studio.chat(model, ask, tokens, thread)
        again, used2, wrote2, _ = studio.chat(model, ask+[dict(role='assistant', content=text or 'Done.'), follow], tokens//2, thread)
        rows.append((read, again, (used+used2)/max(.01, wrote+wrote2)))
    # The first round after a load is not typical: ngram speculation has nothing to draw on yet.
    rows = rows[1:]
    mean = lambda values: sum(values)/len(values)
    # A typical tool step: read a new result, write about 250 tokens, and now and then re-read the chat.
    steps = [round(again+250/rate+.15*read, 2) for read, again, rate in rows]
    return dict(first_read_s=round(mean([r[0] for r in rows]), 2), follow_up_s=round(mean([r[1] for r in rows]), 2),
                tokens_per_s=round(mean([r[2] for r in rows]), 1), step_s=round(mean(steps), 2), steps=steps)


def compare(old, new):
    """(gain, chance): the share of time saved, and how often shuffling the timings gives a gain at least as large."""
    gain = 1-(sum(new)/len(new))/(sum(old)/len(old))
    pool, limit = old+new, sum(new)+1e-9
    draws = [sum(c) <= limit for c in combinations(pool, len(new))]
    return gain, sum(draws)/len(draws)


def tune(studio, base, trial=measure, vram=free_vram, say=print):
    """Change one thing at a time and keep it only when it is clearly faster. Returns (best options, rows, percent saved)."""
    rows = []

    def attempt(label, options):
        """Load, measure and check one setting. A row with 'skipped' cannot be used."""
        row = dict(name=label, options={k: v for k, v in options.items() if k != 'model_path'})
        try:
            state = studio.load(dict(options, force_reload=True))
            if base.get('max_seq_length') and state.get('context_length') and state['context_length'] < base['max_seq_length']:
                raise RuntimeError(f"context shrank to {state['context_length']}")
            wanted = options.get('speculative_type')
            # A requested mode can silently fall back. Keep missing telemetry
            # distinct from a measured result and never save fallback as a win.
            kind = state.get('spec_drafter_kind')
            row['reported_speculation'] = state.get('speculative_type')
            row['drafter_kind'] = kind
            row['fallback'] = bool(state.get('spec_fallback_reason'))
            if wanted == 'dflash' and (row['fallback'] or kind not in ('dflash', 'dflash2')):
                raise RuntimeError('no drafter confirmed for this model')
            if wanted in ('ngram', 'off') and row['fallback']:
                raise RuntimeError('the requested setting fell back to another mode')
            row.update(trial(studio, state['active_model']))
            memory = vram()
            if memory:
                row['free_vram_mib'] = memory[0]
                if memory[0] < SPARE_MIB:
                    raise RuntimeError(f'only {memory[0]} MiB of graphics memory left')
            say(f"{label:26} step {row['step_s']:6.2f} s   first read {row['first_read_s']:6.2f} s   {row['tokens_per_s']:6.1f} tokens/s")
        except Exception as exc:
            row['skipped'] = str(exc)[:160]
            say(f"{label:26} skipped: {row['skipped']}")
        return row

    def confirm(row, options):
        """Measure the leader and the challenger in turns, so drift and luck do not decide. Returns the gain or None."""
        say(f"{row['name']:26} looked faster. Checking it against the best settings so far...")
        times = {False: [], True: []}
        for challenger in (False, True, True, False):
            again = attempt('  '+(row['name'] if challenger else 'Best so far'), options if challenger else best)
            if 'skipped' in again:
                row['confirmation'] = dict(kept=False, reason=again['skipped'])
                return None
            times[challenger] += again['steps']
        gain, chance = compare(times[False], times[True])
        kept = gain >= MIN_GAIN and chance <= MAX_CHANCE
        row['confirmation'] = dict(kept=kept, gain_percent=round(100*gain, 1), chance=round(chance, 4),
                                   best_so_far_steps=times[False], steps=times[True])
        say(f"{row['name']:26} "+(f'confirmed, {100*gain:.0f}% faster' if kept else 'not kept: no clear gain when repeated'))
        return gain if kept else None

    best, first = dict(base), attempt('Current settings', base)
    rows.append(first)
    if 'skipped' in first:
        raise RuntimeError('The current settings could not be measured: '+first['skipped'])
    top, left = first['step_s'], 1.0

    def try_set(changes):
        nonlocal best, top, left
        found = []
        for label, change in changes:
            if all(best.get(k) == v for k, v in change.items()):
                continue
            row = attempt(label, {**best, **change})
            rows.append(row)
            if 'skipped' not in row and row['step_s'] < top:
                found.append((row['step_s'], row, {**best, **change}))
        # Fastest first. The first pass only picks what to repeat. It never decides.
        for step, row, options in sorted(found, key=lambda x: x[0]):
            gain = confirm(row, options)
            if gain is not None:
                best, top, left = options, step, left*(1-gain)
                break
    try_set([('Prompt batch 1024', dict(n_ubatch=1024, n_batch=2048)), ('Prompt batch 2048', dict(n_ubatch=2048, n_batch=2048))])
    try_set([('Speculation: ngram', dict(speculative_type='ngram')), ('Speculation: drafter', dict(speculative_type='dflash')),
             ('Speculation: off', dict(speculative_type='off'))])
    return best, rows, round(100*(1-left), 1)


def current(state, model_path):
    options = {k: state[k] for k in CARRY if state.get(k) is not None}
    # Report names differ slightly from load names.
    options.update(model_path=str(model_path), max_seq_length=state['context_length'], n_parallel=state.get('parallel_slots') or 1)
    return options


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, help='The GGUF file that is loaded now')
    parser.add_argument('--load-saved', action='store_true', help='Load the model with the saved fast settings')
    parser.add_argument('--quick', action='store_true', help='Smaller test')
    parser.add_argument('--yes', action='store_true', help='Keep the best result without asking')
    args = parser.parse_args()
    studio = Studio()
    if args.load_saved:
        options = json.loads(SAVED.read_bytes())['options']
        print('Loading', Path(options['model_path']).name)
        studio.load(options)
        print('Ready.')
        return
    state = studio.status()
    if not state.get('active_model'):
        raise SystemExit('Load your usual model in Unsloth Studio first, with the settings you use every day.')
    known = [args.model, state.get('model_identifier')]
    model = next((Path(x) for x in known if x and Path(x).is_file()), None)
    if model is None:
        import tkinter
        from tkinter import filedialog
        window = tkinter.Tk()
        window.withdraw()
        chosen = filedialog.askopenfilename(title='Choose the GGUF file that is loaded now', filetypes=[('Model', '*.gguf')])
        window.destroy()
        if not chosen:
            raise SystemExit('No file chosen. Nothing changed.')
        model = Path(chosen)
    base = current(state, model)
    print('Current settings:', {k: v for k, v in base.items() if k != 'model_path'})
    if not args.yes and input('This reloads the model many times and usually takes 10 to 30 minutes. Close other chats. Start? [y/N] ').strip().lower() not in ('y', 'yes'):
        return
    trial = (lambda s, m: measure(s, m, 800, 48, 3)) if args.quick else measure
    keep = base
    try:
        best, rows, gain = tune(studio, base, trial)
        (D/'Speed results.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
        if best == base:
            print('Nothing tested was clearly faster than your current settings.')
        else:
            print(f'Fastest settings save about {gain}% per step:', {k: v for k, v in best.items() if base.get(k) != v})
            if args.yes or input('Use them now and save them? [y/N] ').strip().lower() in ('y', 'yes'):
                keep = best
                SAVED.write_text(json.dumps(dict(options=best, gain_percent=gain, measured=time.strftime('%Y-%m-%d')), indent=2), encoding='utf8')
                print('Saved. Run "Speed test.cmd" --load-saved to load the model this way again.')
    finally:
        print('Loading the chosen settings...')
        studio.load(dict(keep, force_reload=True))
        print('Ready.')


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, KeyError, ValueError) as exc:
        sys.exit(f'Speed test stopped. {exc}')
