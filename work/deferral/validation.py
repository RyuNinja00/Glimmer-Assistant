"""Check the selective catalog and validate the new result files before export."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workflows import KEEP, TASKS, descriptions
from catalog import BACKEND, DESK, SHORT, workshop
from report import sha
from inventory import run as handlers


def metadata():
    def tools():
        return asyncio.run(workshop.server.list_tools())

    before = tools()
    assert {t.name for t in before} == SHORT.keys() and len(before) == 23
    assert KEEP < SHORT.keys()
    try:
        with descriptions("selective"):
            current = tools()
            for a, b in zip(before, current, strict=True):
                assert b.description == (a.description if a.name in KEEP else SHORT[a.name])
                assert a == b.model_copy(update={"description":a.description})
            raise RuntimeError("Restore after failure")
    except RuntimeError as e:
        assert str(e) == "Restore after failure"
    assert tools() == before
    print("PASS selective descriptions, names, schemas, annotations and restoration")
    return before, current


def inventory():
    full, selected = metadata()
    roots = workshop.BOX, workshop.OUT
    with descriptions("selective"):
        # Reuse the complete handler suite. Its 'full' mode does no additional replacement.
        assert asyncio.run(handlers("full")) == selected
    assert asyncio.run(workshop.server.list_tools()) == full and roots == (workshop.BOX, workshop.OUT)
    print("PASS 23 handlers under selective descriptions")


def replay_rows(rows):
    expected = [(k,t,m) for k,t in (("replay","read"),("replay","lid"))
                for m in ("full","short","revised","restore")] + [("recovered","lid","revised")]
    assert Counter((r["phase"],r["case"],r["mode"]) for r in rows if r["phase"] != "format") == Counter(expected)
    assert Counter((r["case"],r["reminder"]) for r in rows if r["phase"] == "format") == Counter(
        (t, b) for t in ("read","recall","slots","deny","plain") for b in (True,False))
    for r in rows:
        assert r["passed"] == (r["verified"] and r["exact"])
        assert r["history"] == (0 if r["phase"] == "format" else 13 if r["case"] == "read" else 17)
        if r["verified"]:
            required = {"lid":["inspect_cad"],"read":["read_file"],"slots":["tray_report"],
                        "recall":["project_memory"],"deny":[],"plain":[]}
            assert r["dispatched"] == required[r["case"]]
        if r["case"] == "deny":
            assert not r["dispatched"] and r["confirmations"] == ["deny"]
    return rows


def workflow_rows(rows):
    modes = ["full","short","selective"]
    assert Counter((r["mode"],r["case"]) for r in rows) == Counter(
        (m,t) for m in modes for t in (*TASKS, "lid"))
    for r in rows:
        assert r["originals_unchanged"] and r["passed"] == (r["artifact"] and r["answer_marker"])
        if r["artifact"]:
            if r["case"] == "stock":
                assert r["stock_visits"] == 1
            else:
                required = dict(edit="revise_project",part="build_cad",offers="shop_compare",lid="inspect_cad")
                assert required[r["case"]] in r["dispatched"]
    for mode in modes:
        group = [r for r in rows if r["mode"] == mode]
        print(mode, "checks", sum(r["passed"] for r in group), "verified operations",
              sum(r["artifact"] for r in group), "seconds", round(sum(r["seconds"] for r in group),3))
    return rows


def retry_rows(rows):
    assert len(rows) == 5
    assert [(r["case"], r["mode"]) for r in rows] == [
        ("lid","selective"), ("read","selective"), ("edit","selective"), ("edit","short"), ("edit","full")]
    for row in rows[:2]:
        expected = "inspect_cad" if row["case"] == "lid" else "read_file"
        if row["verified"]:
            assert row["dispatched"] == [expected]
        assert row["passed"] == (row["verified"] and row["exact"])
    for row in rows[2:]:
        assert row["originals_unchanged"]
        assert row["passed"] == (row["artifact"] and row["answer_marker"])
        if row["artifact"]:
            assert "revise_project" in row["completed"]
        print(row["mode"], "copy", row["artifact"], "source checks", row["sources_before_edit"])
    return rows


def export(replay, workflows, retry, output):
    def read(p):
        return [json.loads(line) for line in p.read_text("utf8").splitlines()]
    metadata()
    sources = [*sorted(HERE.glob("*.py")), DESK/"Instructions.txt", DESK/"defaults.json",
               DESK/"workshop.py", DESK/"bridge.py", DESK.parent/"Glimmer-Lab/cad.py",
               BACKEND/"core/inference/llama_cpp.py", BACKEND/"routes/inference.py",
               *sorted((BACKEND.parent/"frontend/dist/assets").glob("chat-adapter-*.js"))]
    data = dict(scope="Synthetic Unsloth Studio tests. See docs/TOOL-WORKFLOWS.md for scoring and scope.",
                sha256={p.name:sha(p) for p in sources}, replay=replay_rows(read(replay)),
                workflows=workflow_rows(read(workflows)), recheck=retry_rows(read(retry)))
    # These records contain only counters, classifications and public tool names.
    text = json.dumps(data, indent=2, ensure_ascii=True)
    import re
    if re.search(r'(?i)bearer |authorization|api[_-]?key|[a-z]:\\|127\.0\.0\.1|mcp__|glimmer-trial-|thread_id|approval_id|session_id|users/|@',text):
        raise ValueError("Unexpected private data")
    with output.open("x", encoding="utf8", newline="\n") as f:
        f.write(text+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", nargs=4, type=Path, metavar=("REPLAY","WORKFLOWS","RECHECK","OUTPUT"))
    args = parser.parse_args()
    if args.export:
        export(*args.export)
    else:
        inventory()
