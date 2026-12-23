"""Find the fastest load settings for this PC with a test shaped like real assistant work.

Each candidate reloads the current model in Unsloth Studio, reads a long prompt, writes code, then reads
a tool result and continues. Context size, model and GPU layers never change. The owner decides whether
to keep the result. Nothing runs in the background.
"""
import argparse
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


def measure(studio, model, size=8000, tokens=320, rounds=2):
    rows = []
    for _ in range(rounds):
        ask, follow = workload(size)
        thread = 'speed-'+uuid.uuid4().hex
        read, used, wrote, text = studio.chat(model, ask, tokens, thread)
        again, used2, wrote2, _ = studio.chat(model, ask+[dict(role='assistant', content=text or 'Done.'), follow], tokens//2, thread)
        rows.append((read, again, (used+used2)/max(.01, wrote+wrote2)))
    middle = lambda i: sorted(r[i] for r in rows)[len(rows)//2] if len(rows) % 2 else sum(r[i] for r in rows)/len(rows)
    read, again, rate = middle(0), middle(1), middle(2)
    # A typical tool step: read a new result, write about 250 tokens, and now and then re-read the chat.
    return dict(first_read_s=round(read, 2), follow_up_s=round(again, 2), tokens_per_s=round(rate, 1),
                step_s=round(again+250/rate+.15*read, 2))


def tune(studio, base, trial=measure, vram=free_vram, say=print):
    """Change one thing at a time and keep it only when it is clearly faster. Returns (best options, rows)."""
    rows = []

    def attempt(label, options):
        row = dict(name=label, options={k: v for k, v in options.items() if k != 'model_path'})
        try:
            state = studio.load(dict(options, force_reload=True))
            if base.get('max_seq_length') and state.get('context_length') and state['context_length'] < base['max_seq_length']:
                raise RuntimeError(f"context shrank to {state['context_length']}")
            wanted = options.get('speculative_type')
            if wanted == 'dflash' and (state.get('spec_fallback_reason') or state.get('spec_drafter_kind') not in (None, 'dflash')):
                raise RuntimeError('no drafter is available for this model')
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
        rows.append(row)
        return row

    best, first = dict(base), attempt('Current settings', base)
    if 'skipped' in first:
        raise RuntimeError('The current settings could not be measured: '+first['skipped'])
    top = first['step_s']

    def try_set(changes):
        nonlocal best, top
        leader = best
        for label, change in changes:
            if all(best.get(k) == v for k, v in change.items()):
                continue
            row = attempt(label, {**best, **change})
            # Differences under 4% are within normal variation.
            if 'skipped' not in row and row['step_s'] < top*.96:
                leader, top = {**best, **change}, row['step_s']
        best = leader
    try_set([('Prompt batch 1024', dict(n_ubatch=1024, n_batch=2048)), ('Prompt batch 2048', dict(n_ubatch=2048, n_batch=2048))])
    try_set([('Speculation: ngram', dict(speculative_type='ngram')), ('Speculation: drafter', dict(speculative_type='dflash')),
             ('Speculation: off', dict(speculative_type='off'))])
    return best, rows, round(100*(first['step_s']-top)/first['step_s'], 1)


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
    if not args.yes and input('This reloads the model up to six times and takes several minutes. Close other chats. Start? [y/N] ').strip().lower() not in ('y', 'yes'):
        return
    trial = (lambda s, m: measure(s, m, 800, 48, 1)) if args.quick else measure
    keep = base
    try:
        best, rows, gain = tune(studio, base, trial)
        (D/'Speed results.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
        if best == base:
            print('Your current settings are already the fastest of those tested.')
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
