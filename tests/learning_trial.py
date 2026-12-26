"""Repeat two existing hard tasks through MCP. Deterministic retrieval test, no language model.

Copy just this driver to an audited RC4 checkout and use --measure to collect a baseline.
Both checkouts must have Node and an isolated Python with the Workshop dependencies.
"""
import asyncio
import json
import logging
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_hard as hard

# Commands come from the fixture. The learning system never chooses what this test executes.
CASES = (("fix_failing_test", "Shop", "shop.py", "test_shop.py", "python -m unittest"),
         ("javascript_bug", "Cart", "cart.js", "cart.test.js", "npm test"))


def new_session():
    hard.learning._ready.clear()
    hard.learning._shown.clear()
    hard.learning._recent.clear()


async def measure(client):
    async def call(name, **args):
        reply = await client.call_tool(name, args)
        env.calls.append((name, reply.is_error))
        assert not reply.is_error, (name, reply.content[0].text[:400])
        return json.loads(reply.content[0].text)

    scores = dict(worked_solutions=0, cold_fixes=0, repeated_fixes=0, stale_suggestions=0,
                  new_argument_values=0, matched_procedures=0)
    for case, project, source, test, command in CASES:
        if not hard.available(case):
            raise SystemExit(f"Missing a prerequisite for {case}. Install Node before running this test.")
        task = hard.TASKS[case]
        folder = "Inbox/"+project
        with hard.space() as env:
            task.setup(env)
            original = hard.w.BOX/project
            initial = (original/source).read_bytes()
            scores["cold_fixes"] += int("repair_candidate" in await call("project_map", folder=folder))
            assert not (await call("run_project", folder=folder, commands=[command]))["passed"]
            await task.solve(env, call)
            good, why = hard.verdict(case, env)
            assert good, why
            expected = (env.latest()/source).read_text("utf8")
            assert (original/source).read_bytes() == initial
            scores["worked_solutions"] += 1

        # New project tree, new results and cleared process caches. Only the learning file survives.
        new_session()
        with hard.space() as env:
            task.setup(env)
            original = hard.w.BOX/project
            candidate = (await call("project_map", folder=folder)).get("repair_candidate")
            if candidate:
                edit, = candidate["edits"]
                before = (original/source).read_text("utf8")
                assert edit["file"] == source and before.count(edit["old"]) == 1
                assert before.replace(edit["old"], edit["new"]) == expected
                assert candidate["commands"] == [command]
                result = await call("run_project", folder=folder, edits=candidate["edits"], commands=[command])
                good, why = hard.verdict(case, env)
                assert good and result["passed"], why
                scores["repeated_fixes"] += 1
            assert (original/source).read_bytes() == initial
            for name in (source, test):
                p = original/name
                raw = p.read_bytes()
                p.write_bytes(raw+b"\n")
                scores["stale_suggestions"] += int("repair_candidate" in await call("project_map", folder=folder))
                p.write_bytes(raw)
            print(case, "recovered and rechecked" if candidate else "no pre-run fix", flush=True)

    with hard.space() as env:
        for expr in ("3*9", "11+7"):
            assert (await client.call_tool("calculate", {"calc_text": expr})).is_error
            await call("calculate", expression=expr)
        await call("track_task", project="Accounts", goal="Monthly close", steps=["Reconcile freight invoices"],
                   done=[1], finish=True, lesson="Read the ledger.")
        await call("track_task", project="Accounts", goal="Design invoice template", steps=["Pick typeface"],
                   done=[1], finish=True, lesson="Choose a layout.")
    new_session()
    with hard.space() as env:
        for expr, expected in (("20-8", 12), ("21*2", 42), ("7+5*2", 17)):
            result = await client.call_tool("calculate", {"calc_text": expr})
            scores["new_argument_values"] += int(not result.is_error and json.loads(result.content[0].text)["result"] == expected)
        result = await call("track_task", project="Accounts", goal="Reconcile freight invoices for August")
        matches = result.get("similar_finished_work", [])
        scores["matched_procedures"] = int(bool(matches) and matches[0]["goal"] == "Monthly close")
    return scores


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--measure"]):
        raise SystemExit("Run learning_trial.py without -O, optionally with --measure")
    logging.disable(logging.CRITICAL)
    print("Scripted learning trial with synthetic projects. No model score.", flush=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root = Path(temp).resolve()
        with (patch.object(hard, "LEARN", root), patch.object(hard.learning, "SETTINGS", root/"settings.json"),
              patch.object(hard.w.project_run, "WORK", root/"work")):
            results = asyncio.run(hard.with_client(measure))
    print(json.dumps(results, indent=2))
    if "--measure" not in sys.argv:
        assert results == dict(worked_solutions=2, cold_fixes=0, repeated_fixes=2, stale_suggestions=0,
                               new_argument_values=3, matched_procedures=1), "Learning trial failed"
        print("PASS Both repairs passed the original graders. No stale edits offered.")


if __name__ == "__main__":
    main()
