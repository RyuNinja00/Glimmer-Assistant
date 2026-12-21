"""Replay controlled histories on the real temporary Unsloth Studio HTTP bridge."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registered as api

# This reminder is confined to the experimental requests, never saved on a card.
FORMAT = ("When the user requests only a value, code or other exact output, call the necessary tools "
          "directly. Keep the visible reply in that format from the first character. Preserve approval "
          "requests, essential warnings and truthful error reports.")


def prior(tag, recovered=False):
    from bench import CASES
    from continuity import Conversation
    from types import SimpleNamespace
    history = Conversation(SimpleNamespace(count=None)).history
    # Reconstruct from verified target values. No private chat logs are used.
    for key in ("recall", "read", "csv", "math", "slots", "lid"):
        if key == tag:
            return history
        question, _, answer = CASES[key]
        if key == "read" and not recovered:
            answer = ""  # Unexpected list_files aborted this turn in the original direct run.
        history.extend([dict(role="user", content=question), dict(role="assistant", content=answer)])
    raise ValueError(tag)


@contextmanager
def wording(mode, tag):
    from catalog import SHORT
    from candidate import REVISED
    from check import compact_listing, workshop
    from bench import CASES
    if mode == "restore":
        target = CASES[tag][1]
        with patch.dict(SHORT, {**REVISED, target:SHORT[target]}), compact_listing(workshop.server):
            yield
    else:
        with api.descriptions(mode):
            yield


@contextmanager
def observe(client, trace):
    # Count visible text around tool events without retaining any text or model reasoning.
    call = client.call

    def instrument(path, *args, **kwargs):
        response = call(path, *args, **kwargs)
        if path == "/v1/chat/count_tokens":
            prompt = response.get("prompt") or ""
            trace["rendered_prompt"] = bool(prompt)
            return response
        if path != "/v1/chat/completions":
            return response
        stream = response.iter_lines

        def frames(*a, **kw):
            started = False
            for line in stream(*a, **kw):
                if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
                    event = json.loads(line[5:])
                    if event.get("type") == "tool_start":
                        started = True
                    if not started:
                        for choice in event.get("choices", []):
                            trace["leading_chars"] += len((choice.get("delta", {}).get("content") or "").strip())
                yield line
        response.iter_lines = frames
        return response

    with patch.object(client, "call", instrument):
        yield


def trial(client, sid, card, mode, tag, history, reminder=False):
    cfg = dict(card, description=card["description"] + ("\n\n"+FORMAT if reminder else ""))
    trace = dict(leading_chars=0, reminder=reminder)
    with observe(client, trace):
        row = api.run_turn(client, sid, cfg, mode, tag, history, uuid.uuid4().hex)
    row.update(trace, dispatched=list(client.dispatches))
    return row


def experiment(client, sid, card, out):
    original = api.allowed

    def allowed(name, args):
        if name == "list_files":
            return args.get("folder", "Inbox") == "Inbox"
        return original(name, args)

    with patch.object(api, "allowed", allowed):
        for tag, modes in (("read", ["full","short","revised","restore"]),
                           ("lid", ["restore","revised","short","full"])):
            for mode in modes:
                with wording(mode, tag):
                    api.refresh(client, sid)
                    row = trial(client, sid, card, mode, tag, prior(tag))
                    print(json.dumps(dict(row, phase="replay")), file=out, flush=True)
                    if tag == "lid" and mode == "revised":
                        row = trial(client, sid, card, mode, tag, prior(tag, True))
                        print(json.dumps(dict(row, phase="recovered")), file=out, flush=True)
        with wording("short", "read"):
            api.refresh(client, sid)
            for i, tag in enumerate(("read", "recall", "slots", "deny", "plain")):
                for remind in ((True,False) if i%2 else (False,True)):
                    row = trial(client, sid, card, "short", tag, [], remind)
                    print(json.dumps(dict(row, phase="format")), file=out, flush=True)


def run(experiment):
    p = argparse.ArgumentParser(description=experiment.__doc__)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if not __debug__:
        raise SystemExit("Use Python without -O")
    with args.output.open("x", encoding="utf8") as out, api.isolated() as (client, root):
        from bench import fixtures
        with fixtures(), api.registration(client, root) as (sid, card):
            api.refresh(client, sid)
            client.load(args.model)
            experiment(client, sid, card, out)
            api.refresh(client, sid)
    assert not root.exists()
    print("Temporary profile removed")


if __name__ == "__main__":
    run(experiment)
