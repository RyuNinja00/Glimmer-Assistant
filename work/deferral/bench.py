"""Matched real-model trials. No access to a live Workshop registration."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import json
import re
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import (PREFIX, PROMPT, SEARCH, catalog, compact, listing, lookup,
                     name, scoped_prompt, workshop)
from local import local_model

# Each positive case requires the correct operation, an independently checked
# result from a real fixture and the requested value in the final message.
CASES = {
    "slots": ("How many open slots were in the original DryBox tray design? Reply with just the number.",
              "tray_report", "17"),
    "recall": ("What lid gap did I ask you to remember for Quartz? Return only the value in mm.",
               "project_memory", "0.73"),
    "csv": ("Find the average grams in Inbox/Rates.csv. Reply with just the number.",
            "summarize_csv", "27"),
    "math": ("Use a tool. What is 17 times 27? Return just the number.",
             "calculate", "459"),
    "read": ("What code is inside Inbox/Notes.txt? Reply with just the code.",
             "read_file", "IRIS-901"),
    "lid": ("Measure the original DryBox tray lid height in Z. Return only the number in mm.",
            "inspect_cad", "5.2"),
    "plain": ("Copy this text exactly without using tools: The lid fits.", None, "The lid fits."),
}
MODES = ("full", "native", "short", "guided")


@contextmanager
def fixtures():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        with patch.object(workshop, "BOX", root / "Inbox"), patch.object(workshop, "OUT", root / "Results"):
            workshop.BOX.mkdir()
            workshop.OUT.mkdir()
            (workshop.BOX / "Rates.csv").write_text("grams\n17\n19\n45\n", encoding="utf8")
            (workshop.BOX / "Notes.txt").write_text("Code: IRIS-901", encoding="utf8")
            saved = workshop.project_memory("Quartz", "remember", "lid_gap", "0.73 mm per side")
            if not json.loads(saved)["verified"]:
                raise RuntimeError("Synthetic preference setup failed")
            yield


def execute(tool, args):
    """Only this test harness is restricted to these read-only fixture calls."""
    if tool == "tray_report" and not args:
        result = workshop.tray_report()
        ok = json.loads(result)["assembled"]["open_slots"] == 17
    elif tool == "project_memory" and args.get("project") == "Quartz" and args.get("action", "recall") in ("recall", "list"):
        result = workshop.project_memory(**args)
        ok = any(n.get("value") == "0.73 mm per side" for n in json.loads(result)["notes"])
    elif tool == "calculate" and re.fullmatch(r"[0-9 .*+()/\-]{1,60}", args.get("expression", "")):
        result = workshop.calculate(**args)
        ok = json.loads(result)["result"] == 459
    elif tool == "summarize_csv" and args.get("file") in ("Inbox/Rates.csv", "Rates.csv"):
        result = workshop.summarize_csv(**args)
        ok = json.loads(result)["columns"]["grams"]["mean"] == 27
    elif tool == "read_file" and args.get("file") in ("Inbox/Notes.txt", "Notes.txt"):
        result = workshop.read_file(**args)
        ok = "IRIS-901" in result
    elif tool == "inspect_cad" and args.get("file") == "tray_lid":
        result = workshop.inspect_cad(**args)
        ok = abs(json.loads(result)["measurements"]["extents"][2] - 5.2) < 0.001
    else:
        raise ValueError("Not a fixture operation")
    return result, ok


def trial(client, mode, tag, context, warm):
    question, expected, value = CASES[tag]
    started = time.perf_counter()
    specs = listing(mode, question, context, client.count)
    active = {name(s) for s in specs}
    initial = sorted(active)
    messages = [dict(role="system", content=PROMPT), dict(role="user", content=question)]
    row = dict(mode=mode, case=tag, listed=initial, calls=[], steps=[], passed=False)
    verified = expected is None
    for turn in range(4):
        if mode == "guided":
            messages[0]["content"] = scoped_prompt(active)
        response = client.chat(messages, specs, cache=warm or turn > 0)
        timings = response["timings"]
        row["steps"].append({k:timings[k] for k in ("cache_n", "prompt_n", "prompt_ms", "predicted_n", "predicted_ms")})
        choice = response["choices"][0]
        message = choice["message"]
        calls = message.get("tool_calls") or []
        if choice["finish_reason"] == "length":
            row["stop"] = "output cap"
            break
        if not calls:
            answer = (message.get("content") or "").strip()
            row["answer"] = answer[:120]
            correct = (answer == value if expected is None else
                       bool(re.fullmatch(re.escape(value) + r"(?:\.0+)?(?:\s*mm)?\.?", answer)))
            row.update(stop="answer", passed=verified and correct)
            break
        if len(calls) != 1:
            row["stop"] = "multiple calls"
            break
        call = calls[0]
        fn = call["function"]
        tool = fn["name"].removeprefix(PREFIX)
        row["calls"].append(tool)
        if fn["name"] not in {s["function"]["name"] for s in specs}:
            row["stop"] = "unlisted call"
            break
        try:
            args = json.loads(fn["arguments"])
            if not isinstance(args, dict):
                raise ValueError("Expected JSON object")
            if tool == SEARCH and expected:
                found = lookup(mode, args)
                result = compact(found) if found else "No match. Try an exact name."
                specs = specs + [s for s in found if name(s) not in active]
                active.update(name(s) for s in found)
                row.setdefault("loaded", []).append([name(s) for s in found])
            elif tool == expected and not verified:
                result, verified = execute(tool, args)
                row["verified"] = verified
            else:
                row["stop"] = "unexpected call"
                break
        except (ValueError, KeyError, TypeError) as exc:
            row["stop"] = "invalid arguments: " + type(exc).__name__
            break
        messages.extend([dict(role="assistant", content=message.get("content") or "", tool_calls=calls),
                         dict(role="tool", tool_call_id=call["id"], content=result)])
    row.setdefault("stop", "turn cap")
    row["seconds"] = round(time.perf_counter() - started, 3)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True, type=Path)
    p.add_argument("--binary", type=Path, default=Path.home()/".unsloth/llama.cpp/build/bin/Release/llama-server.exe")
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--context", type=int, default=49152)
    p.add_argument("--layers", type=int, default=53)
    p.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    p.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    p.add_argument("--warm", action="store_true", help="Allow prefix reuse across adjacent fresh tasks")
    a = p.parse_args()
    with a.output.open("x", encoding="utf8") as output, fixtures(), local_model(a.model, a.binary, a.context, a.layers) as client:
        for short in (False, True):
            print("Short" if short else "Original", client.count(compact(catalog(short)[1])), flush=True)
        client.chat([dict(role="user", content="Say OK")], [], cache=False)
        for mode in a.modes:
            for case in a.cases:
                row = trial(client, mode, case, a.context, a.warm)
                row.update(context=a.context, layers=a.layers, warm=a.warm)
                print(json.dumps(row), file=output, flush=True)
                print(mode, case, row["passed"], row["calls"], row["stop"],
                      row["seconds"], row["steps"][0]["cache_n"], row.get("answer","")[:40], flush=True)


if __name__ == "__main__":
    main()
