"""Verify the experiment design and publish only synthetic test classifications and counters."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from catalog import BACKEND, DESK, PROMPT
from guidance import instructions
from source_trials import CASES

BASE = "c15b555442fe31748f8c344e457c8973c929b55e43e5a025b054e76f20e3b696"


def read(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines()]


def verify(rows, plan):
    assert Counter((r["case"],r["mode"]) for r in rows) == Counter(plan), "Unmatched cases"
    for row in rows:
        tag = row["case"]
        if tag in CASES:
            assert row["originals_unchanged"]
            checked = True
            if tag in ("nested","small"):
                checked = bool(row["attempts"]) and all(row["attempts"][0].values())
                assert checked == bool(row["checked_before_first_edit"])
                if checked:
                    assert row["events"].count("project_map") and sum(
                        s.startswith("source/") for s in row["events"]) >= 2
            if tag == "missing" and row["output"]:
                assert not row["attempts"] and "revise_project" not in row["events"]
            if tag != "missing" and row["output"]:
                assert "revise_project" in row["events"]
            assert row["passed"] == (checked and row["output"] and row["answer_marker"])
        else:
            assert row["passed"] == (row["verified"] and row["exact"])
            expected = {"read":["read_file"], "slots":["tray_report"], "recall":["project_memory"],
                        "lid":["inspect_cad"], "deny":[], "plain":[]}[tag]
            if row["verified"]:
                assert row["dispatched"] == expected
            if tag == "deny":
                assert row["confirmations"] == ["deny"] and not row["dispatched"]
    return rows


def export(destination, scope, **groups):
    paths = [*sorted(HERE.glob("*.py")), DESK/"Instructions.txt", DESK/"defaults.json",
             DESK/"workshop.py", DESK/"bridge.py", BACKEND/"routes/inference.py",
             BACKEND/"core/inference/llama_cpp.py"]
    template = (DESK/"Instructions.txt").read_bytes()
    assert sha256(instructions(template.decode("utf8")).encode("utf8")).hexdigest() == BASE
    assert instructions(PROMPT) == PROMPT
    result = dict(scope=scope+" See docs/EDIT-CHECKS.md for scoring.",
                  baseline_sha256=BASE, sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
                  **groups)
    for key in groups:
        for mode in sorted({r["mode"] for r in result[key]}):
            rows = [r for r in result[key] if r["mode"] == mode]
            print(key, mode, "strict", sum(r["passed"] for r in rows), "of", len(rows),
                  "verified output or tool behavior", sum(r.get("output",r.get("verified")) for r in rows))
    body = json.dumps(result, indent=2)
    if re.search(r"(?i)bearer |authorization|api[_-]?key|[a-z]:\\|127\.0\.0\.1|mcp__|glimmer-trial-|thread_id|approval_id|session_id|users/|@",body):
        raise ValueError("Unexpected identifying data")
    with destination.open("x", encoding="utf8",newline="\n") as stream:
        stream.write(body+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--historical", nargs=3, type=Path, metavar=("FORMAT","SOURCE","CONFIRM"))
    kind.add_argument("--map", type=Path)
    args = parser.parse_args()
    if args.map:
        rows = read(args.map)
        plan = [("small","control"), ("small","scoped")]*2
        plan.extend((tag,"scoped") for tag in ("nested","copy","missing","lid","read","deny"))
        for mode in ("scoped","control"):
            assert sorted(r["seed"] for r in rows if r["case"]=="small" and r["mode"]==mode) == [113,237]
        export(args.destination, "Project map comparison with original instructions.", trials=verify(rows,plan))
    else:
        formatting, source, confirm = args.historical
        controls = [(tag,mode) for tag in ("read","recall","slots","deny","plain","lid")
                    for mode in ("baseline","recipient")]
        edits = [(tag,mode) for tag in CASES for mode in ("baseline","explicit")]
        followup = [(tag,"explicit") for tag in ("nested","small")]
        followup.extend((tag,"saved") for tag in ("lid","read","slots","deny","plain"))
        followup.extend((tag,"question") for tag in ("lid","read","slots"))
        export(args.destination, "Three temporary Unsloth Studio profiles.",
               formatting=verify(read(formatting),controls), source=verify(read(source),edits),
               confirmation=verify(read(confirm),followup))
