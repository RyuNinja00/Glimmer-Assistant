"""RC5 learning checks. Real in-memory MCP, synthetic projects, no live services."""
import argparse
import asyncio
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_rc4 import Workspace, learning, w
import paired_hard
import test_results
import workshop_activity as activity
from live_metrics import RequestClock, read_stream, complete_calls, timing_breakdown

CODE = "def charge(count):\n    return 8 if count >= 5 else 12\n"
TEST = ("import unittest\nfrom rates import charge\n"
        "class Order(unittest.TestCase):\n"
        "    def test_contract(self): self.assertEqual(charge(5), 12)\n"
        "    def test_bulk(self): self.assertEqual(charge(6), 8)\n")
FIX = [dict(file="rates.py", old=">= 5", new="> 5")]
CMD = ["python -m unittest"]


class LiveMetrics(unittest.TestCase):
    def test_tool_and_generation_time_are_distinct(self):
        data = dict(requests=[
            dict(seconds=1, prompt_ms=0, predicted_ms=900, predicted_n=45, draft_n=60, draft_n_accepted=0),
            dict(seconds=2, prompt_ms=300, predicted_ms=1600, predicted_n=55)],
            tool_timings=[dict(status="returned", seconds=.01), dict(status="mcp_error", seconds=.1)])
        summary = timing_breakdown(data)
        self.assertEqual((summary["tool_errors"], summary["tool_seconds"]), (1, .11))
        self.assertEqual((summary["request_seconds"], summary["prompt_ms"], summary["generation_ms"]), (3, 300, 2500))
        self.assertEqual(summary["generation_tokens_per_second"], 40)
        self.assertEqual((summary["draft_requests"], summary["drafts"], summary["accepted"]), (1, 60, 0))
        data["requests"].append(dict(seconds=.5))
        self.assertIsNone(timing_breakdown(data)["generation_tokens_per_second"])
        self.assertIsNone(timing_breakdown(data)["prompt_ms"])
        self.assertIsNone(timing_breakdown(dict(requests=[], tool_timings=[]))["accepted"])

    def test_stop_targets_only_one_active_project_command(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        gate = threading.Event()
        entered = [threading.Event(), threading.Event()]
        def wait(i):
            with activity.project_commands():
                entered[i].set()
                gate.wait(5)
                return activity.cancelled()
        with patch.object(activity, '_last_stop', None), ThreadPoolExecutor(2) as pool:
            try:
                a = pool.submit(activity.observe('run_project', wait), 0)
                self.assertTrue(entered[0].wait(3))
                token = activity.snapshot()['active'][0]['run_id']
                b = pool.submit(activity.observe('run_project', wait), 1)
                self.assertTrue(entered[1].wait(3))
                self.assertFalse(activity.cancel('not-a-run'))
                self.assertTrue(activity.cancel(token))
                self.assertFalse(activity.cancel(token))
            finally:
                gate.set()
            self.assertTrue(a.result())
            self.assertFalse(b.result())
            self.assertFalse(activity.cancel(token))
            self.assertFalse(activity.snapshot()['last_stop']['interrupted'])
            with patch.object(activity.time, 'monotonic', return_value=activity._last_stop[2]+301):
                self.assertNotIn('last_stop', activity.snapshot())
        self.assertFalse(activity.cancelled())

    def test_parallel_activity_has_no_arguments_or_answers_and_expires(self):
        ticks = [0]
        def second(value):
            ticks[0] = 2
            live = activity.snapshot()
            self.assertEqual([r["tool"] for r in live["active"]], ["run_project", "calculate"])
            self.assertNotIn(value, repr(live))
            self.assertIn("working", activity.describe(live)[0])
            return value
        def first(value):
            ticks[0] = 1
            self.assertEqual(activity.observe("calculate", second)(value), value)
            self.assertNotIn(value, repr(activity.snapshot()))
            return json.dumps({"outcome": "tests_failed", "output": value})
        with patch.object(activity, "_last", None), patch.object(activity.time, "monotonic", lambda: ticks[0]):
            activity.observe("run_project", first)("private test sentinel")
            state = activity.snapshot()
            self.assertEqual(state["active"], [])
            self.assertEqual(state["last"]["status"], "tests_failed")
            self.assertIn("Tests failed", activity.describe(state)[1])
            with self.assertRaises(ZeroDivisionError):
                activity.observe("calculate", lambda: 1/0)()
            self.assertEqual(activity.snapshot()["last"]["status"], "error")
            ticks[0] = 303
            self.assertIsNone(activity.snapshot()["last"])

    def test_split_unicode_call_and_usage(self):
        now = iter([1, 1.2, 1.3, 1.4, 2])
        clock = RequestClock(lambda: next(now))
        args = json.dumps({"file": "Inbox\\résumé.txt"}, ensure_ascii=False)
        frames = [{"reasoning_content": "hidden"},
                  {"tool_calls": [{"index": 0, "id": "a", "function": {"name": "read_", "arguments": args[:9]}}]},
                  {"tool_calls": [{"index": 0, "function": {"name": "file", "arguments": args[9:]}}]}]
        data = [{"choices": [{"delta": d}]} for d in frames]
        data += [{"choices": [{"finish_reason": "tool_calls"}]},
                 {"usage": {"prompt_tokens": 321}, "timings": {"cache_n": 0}}]
        lines = [b"data: "+json.dumps(f).encode() for f in data]+[b"data: [DONE]"]
        choice, usage, timings = read_stream(lines, clock)
        calls = choice["message"]["tool_calls"]
        self.assertEqual(calls[0]["function"], {"name": "read_file", "arguments": args})
        seen = set()
        self.assertTrue(complete_calls(calls, choice["finish_reason"], seen))
        self.assertFalse(complete_calls(calls, choice["finish_reason"], seen))
        self.assertEqual(usage["prompt_tokens"], 321)
        row = clock.finish(timings)
        self.assertEqual((row["first_delta"], row["first_useful"], row["seconds"]), (.2, .3, 1))
        self.assertEqual(row["cache_n"], 0)
        self.assertIsNone(row["draft_n"])
        self.assertNotIn("hidden", repr(row))

    def test_disconnect_and_incomplete_batches(self):
        call = {"id": "write", "function": {"name": "stage_code", "arguments": "{}"}}
        chunk = b"data: "+json.dumps({"choices": [{"delta": {"tool_calls": [call]}}]}).encode()
        end = b'data: {"choices":[{"finish_reason":"tool_calls"}]}'
        for frames in ([chunk], [chunk, end], [chunk, b"data: [DONE]"],
                       [chunk, end, chunk, b"data: [DONE]"], [chunk, b'data: {"error":true}']):
            with self.assertRaises(ValueError):
                read_stream(frames, RequestClock())
        for batch in ([], {}, [None], [call, call], [dict(call, id="")], [call, dict(call, function={})],
                      [call, dict(id="b", function={"name": "stage_code"})],
                      [call, dict(id="b", function={"name": "read_file", "arguments": ""})]):
            seen = set()
            self.assertFalse(complete_calls(batch, "tool_calls", seen))
            self.assertFalse(seen)
        self.assertFalse(complete_calls([call], "length", set()))


class Repeat(Workspace):
    def setUp(self):
        super().setUp()
        self.folder = "Inbox/Orders"
        self.src = self.project("Orders", {"rates.py": CODE, "test_rates.py": TEST})

    def run_check(self, folder=None, **kw):
        return self.ok("run_project", folder=folder or self.folder, commands=kw.pop("commands", CMD), **kw)

    def teach(self):
        self.assertFalse(self.run_check()["passed"])
        out = self.run_check(edits=FIX)
        self.assertTrue(out["passed"])
        return out

    def test_required_secondary_check_cannot_be_certified_by_a_suite_retry(self):
        self.ok("track_task", project="Orders", goal="Check rates and packaging")
        stage = self.teach()["folder"]
        failed = self.run_check(stage, commands=["glimmer-fixture-unavailable-513c"])
        self.assertEqual(failed["outcome"], "not_started")
        self.assertTrue(self.ok("run_project", **failed["retry_check"])["passed"])
        receipt = self.ok("track_task", project="Orders", finish=True)["latest_stage"]
        self.assertTrue(receipt["test_run_passed"])
        self.assertEqual(receipt["verification"], "suite_only")
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified,plan FROM recipes WHERE project='orders'").fetchone(), (0, "[]"))

    def test_repeated_suites_do_not_verify_an_unstarted_step(self):
        self.ok("track_task", project="Orders", goal="Test and package")
        folder = self.teach()["folder"]
        missing = self.run_check(folder, commands=["glimmer-fixture-unavailable-513c"])
        first = self.ok("run_project", **missing["retry_check"])
        self.assertEqual(first["prior_launch_log"], missing["log"])
        # Keep the one-shot hint. Ordinary passes still need no history scan.
        with patch.object(w.project_run, "run_history", side_effect=AssertionError("Unneeded scan")):
            for _ in range(2):
                later = self.run_check(folder)
                self.assertTrue(later["passed"])
                self.assertNotIn("prior_launch_log", later)
        receipt = self.ok("track_task", project="Orders", finish=True)["latest_stage"]
        self.assertEqual(receipt["test_log"], later["log"])
        self.assertEqual(receipt["verification"], "suite_only")
        self.assertEqual(receipt["incomplete_step"], {"log": missing["log"], "outcome": "not_started"})
        self.assertEqual(self.rows("SELECT verified,plan FROM recipes WHERE project='orders'"), [(0, "[]")])

    def test_node_suite_after_failed_packaging_and_actual_recovery(self):
        self.ok("track_task", project="Box", goal="Test and package")
        src = self.project("Box", {
            "value.js": "module.exports = 10;\n",
            "value.test.js": "require('node:test')('positive',()=>require('node:assert').ok(require('./value')>0));\n",
            "package.js": "require('node:assert').strictEqual(require('./value'),21);\n"})
        suite = ["node --test"]
        plan = suite+["node package.js"]
        bad = self.run_check("Inbox/Box", commands=plan, edits=[dict(file="value.js", old="10;", new="20;")])
        self.assertEqual(bad["outcome"], "command_failed")
        self.assertEqual(bad["tests"][0]["passed"], 1)
        self.assertTrue(self.run_check(bad["folder"], commands=suite)["passed"])
        partial = self.ok("resume_project", project="Box")["latest"]
        self.assertEqual(partial["incomplete_step"], {"log": bad["log"], "outcome": "command_failed"})
        self.assertNotIn("retry_check", partial)
        fixed = self.run_check("Inbox/Box", commands=plan, edits=[dict(file="value.js", old="10;", new="21;")])
        self.assertTrue(fixed["passed"])
        self.assertNotIn("incomplete_step", self.ok("resume_project", project="Box")["latest"])
        # On the same copy, rerunning the complete plan supersedes the missing step.
        folder = fixed["folder"]
        self.assertTrue(self.run_check(folder, commands=suite)["passed"])
        self.assertFalse(self.run_check(folder, commands=["glimmer-fixture-unavailable-513c"])["passed"])
        for _ in range(2):
            self.assertTrue(self.run_check(folder, commands=suite)["passed"])
        self.assertIn("incomplete_step", self.ok("resume_project", project="Box")["latest"])
        self.assertTrue(self.run_check(folder, commands=plan)["passed"])
        self.assertTrue(self.run_check(folder, commands=suite)["passed"])
        receipt = self.ok("track_task", project="Box", finish=True)["latest_stage"]
        self.assertNotIn("incomplete_step", receipt)
        self.assertTrue(receipt["test_run_passed"])
        self.assertEqual(self.rows("SELECT verified FROM recipes WHERE project='box'"), [(1,)])
        self.assertIn("10;", (src/"value.js").read_text())

    def test_build_suite_and_separate_packaging_step(self):
        # A passing test suite alone cannot verify a deliverable made by another step.
        goal = "Generate, test and package product"
        self.ok("track_task", project="Kit", goal=goal, steps=["Build and check"])
        original = self.project("Kit", {
            "generate.py":"from pathlib import Path\nPath('price.txt').write_text('17')\n",
            "test_kit.py":"import unittest, pathlib\nclass Test(unittest.TestCase):\n"
                          "    def test_exists(self): self.assertTrue(pathlib.Path('price.txt').exists())\n",
            "pack.py":"from pathlib import Path\nassert Path('price.txt').read_text() == '19'\nprint('Packed 19')\n"})
        commands = ["python generate.py", "python -m unittest", "python pack.py"]
        bad = self.run_check("Inbox/Kit", commands=commands)
        self.assertFalse(bad["passed"])
        self.assertEqual(bad["tests"][0]["passed"], 1)
        self.assertNotIn("retry_check", bad)
        good = self.run_check("Inbox/Kit", edits=[dict(file="generate.py", old="'17'", new="'19'")], commands=commands)
        self.assertEqual(good["outcome"], "tests_passed")
        self.assertIn("Packed 19", good["commands"][-1]["output"])
        self.assertFalse((original/"price.txt").exists())
        self.assertIn("'17'", (original/"generate.py").read_text())
        self.assertFalse((self.root/good["folder"]/"price.txt").exists())
        receipt = self.ok("track_task", project="Kit", goal=goal, done=[1], finish=True)["latest_stage"]
        self.assertTrue(receipt["test_run_passed"])
        self.assertEqual(receipt["folder"], good["folder"])
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified FROM recipes WHERE project='kit'").fetchone(), (1,))

    def test_resume_between_approval_steps_does_not_invent_results(self):
        # A pending or denied client action never reached the server. Simulate
        # that boundary by withholding the call, then use a new MCP session.
        self.ok("track_task", project="Flyer", goal="Check page", steps=["Stage", "Test"])
        state = self.ok("resume_project", project="Flyer")
        self.assertIsNone(state["latest"])
        self.assertIn("Stage", state["task"]["next"])
        page = self.ok("stage_code", project="Flyer", files={"index.html": "<p>Ready</p>"})
        self.ok("track_task", project="Flyer", done=[1])
        state = self.ok("resume_project", project="Flyer")
        self.assertEqual(state["latest"]["folder"], page["relative_folder"])
        self.assertEqual(state["latest"]["browser_tests"], [])
        self.assertIn("Test", state["task"]["next"])
        self.assertFalse(state["task"]["finished"])
        self.assertEqual(len(list(w.OUT.glob("Code-*"))), 1)

    def test_finish_checks_the_last_stage_not_the_note_or_older_run(self):
        self.ok("track_task", project="Orders", goal="Fix rates", steps=["Test"])
        good = self.teach()
        bad = self.run_check(good["folder"], edits=[dict(file="rates.py", old="> 5", new=">= 5")])
        old = self.run_check(good["folder"])
        self.assertTrue(old["passed"])
        self.assertEqual(old["newer_stage"], bad["folder"])
        self.assertIn("older folder", old["next"])
        out = self.ok("track_task", project="Orders", done=[1], note="All tests passed", finish=True)
        self.assertEqual(out["latest_stage"]["folder"], bad["folder"])
        self.assertFalse(out["latest_stage"]["test_run_passed"])
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified,plan FROM recipes WHERE project='orders'").fetchone(), (0, "[]"))
        self.ok("track_task", project="Orders", goal="Review")
        self.assertNotIn("latest_stage", self.ok("track_task", project="Orders", finish=True))
        self.ok("track_task", project="Orders", goal="Fix rates again")
        good = self.run_check(edits=FIX)
        out = self.ok("track_task", project="Orders", finish=True)
        self.assertTrue(out["latest_stage"]["test_run_passed"])
        self.assertEqual(out["latest_stage"]["folder"], good["folder"])

    def test_older_result_advice_without_a_plan_and_stale_or_unrelated_links(self):
        first = self.teach()["folder"]
        self.assertNotIn("newer_stage", self.run_check(first))
        second = self.run_check(first, edits=[dict(file="rates.py", old="> 5", new=">= 6")])["folder"]
        self.assertEqual(self.run_check(first)["newer_stage"], second)
        self.assertNotIn("newer_stage", self.run_check(second))
        self.assertEqual(self.ok("resume_project", project="Orders")["latest"]["folder"], second)
        self.ok("track_task", project="Orders", goal="Another task")
        self.assertNotIn("latest_stage", self.ok("track_task", project="Orders", finish=True))
        self.project("Another", {"rates.py": CODE, "test_rates.py": TEST})
        unrelated = self.ok("revise_project", project="Orders", folder="Inbox/Another", edits=FIX)
        self.assertNotIn("newer_stage", self.run_check(first))
        (w.OUT.parent/unrelated["relative_folder"]/w.TRACK).unlink()
        self.ok("track_task", project="Orders", goal="Read results", steps=["Review tests"])
        checked = self.run_check(first)
        self.assertNotIn("newer_stage", checked)
        self.assertIn("Review tests", checked["task_next"])

    def test_repeated_goal_at_close_keeps_the_active_plan_and_proof_only(self):
        goal = "Check rates"
        self.ok("track_task", project="Orders", goal=goal, steps=["Check"], note="First note")
        start = w.tasks.load("Orders")["started"]
        good = self.teach()
        out = self.ok("track_task", project="Orders", goal="Check  rates", done=[1], finish=True)
        self.assertEqual(out["latest_stage"]["folder"], good["folder"])
        self.assertTrue(out["latest_stage"]["test_run_passed"])
        self.assertEqual(w.tasks.load("Orders")["started"], start)
        self.assertIn("First note", out["notes"])
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified FROM recipes WHERE project='orders'").fetchone(), (1,))
        # Starting the same task again is a new plan. Never inherit a previous stage.
        self.ok("track_task", project="Orders", goal=goal)
        self.assertNotIn("latest_stage", self.ok("track_task", project="Orders", goal=goal, finish=True))
        self.ok("track_task", project="Orders", goal=goal)
        stage = self.run_check(edits=FIX)["folder"]
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Missing check")):
            self.run_check(stage, commands=["python -V"])
        last = self.ok("track_task", project="Orders", goal=goal, finish=True)["latest_stage"]
        self.assertFalse(last["last_command_passed"])
        self.assertEqual(last["retry_check"]["folder"], stage)
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified FROM recipes WHERE project='orders'").fetchone(), (0,))

    def test_retry_setup_failure_keeps_exact_stage(self):
        with patch.object(w.project_run, "assemble", side_effect=OSError("Copy interrupted")):
            reason = self.fails("run_project", "Edits staged", "without repeating edits", folder=self.folder,
                                edits=FIX, commands=CMD)
        latest = self.ok("resume_project", project="Orders")["latest"]
        self.assertIn(latest["folder"], reason)
        self.assertNotIn("last_run", latest)
        self.assertTrue(self.run_check(latest["folder"])["passed"])
        self.assertEqual(len(list(w.OUT.glob("Code-*"))), 1)
        self.assertEqual((self.src/"rates.py").read_text(), CODE)

    def test_retry_failed_start_on_same_stage_and_show_outcome(self):
        self.ok("track_task", project="Orders", goal="Fix rates")
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Unavailable command")):
            stopped = self.run_check(edits=FIX)
        self.assertEqual(stopped["outcome"], "not_started")
        self.assertEqual(activity.snapshot()["last"]["status"], "not_started")
        self.assertFalse(stopped["passed"])
        self.assertNotIn("retry_check", stopped)
        self.assertIn("without repeating edits", stopped["next"])
        stage = stopped["folder"]
        self.assertTrue(stopped["matches_manifest"])
        self.assertEqual(self.ok("resume_project", project="Orders")["latest"]["last_run"]["outcome"], "not_started")
        self.assertEqual(self.run_check(stage, commands=["python -m unittest discover -p nothing.py"])["outcome"],
                         "no_active_tests")
        self.assertEqual(self.run_check(stage)["outcome"], "tests_passed")
        self.assertEqual(self.run_check(stage, commands=["python --version"])["outcome"], "command_passed")
        receipt = self.ok("track_task", project="Orders", finish=True)["latest_stage"]
        self.assertTrue(receipt["test_run_passed"] and receipt["earlier_test_run"])
        self.assertEqual(receipt["last_outcome"], "command_passed")
        self.assertEqual(len(list(w.OUT.glob("Code-*"))), 1)

    def test_passing_suite_before_unstarted_extra_step_needs_a_clean_run(self):
        # A real transfer trial mixed a valid test with an unavailable follow-up.
        # A successful first step alone cannot certify the requested run.
        resolve = w.project_run.resolve

        def available(args, cwd, workshop):
            if args[0] == "unavailable-check":
                raise ValueError("No such command on this machine")
            return resolve(args, cwd, workshop)

        with patch.object(w.project_run, "resolve", side_effect=available):
            mixed = self.run_check(commands=CMD+["unavailable-check"], edits=FIX)
            stage = mixed["folder"]
            self.assertTrue(mixed["tests"][0]["passed"])
            self.assertTrue(mixed["matches_manifest"])
            self.assertFalse(mixed["passed"])
            self.assertEqual(mixed["outcome"], "not_started")
            self.assertIn("last command", mixed["next"])
            self.assertEqual(mixed["retry_check"], {"folder": stage, "commands": CMD})
            self.assertFalse(self.run_check(stage, commands=["unavailable-check"])["passed"])
        latest = self.ok("resume_project", project="Orders")["latest"]
        self.assertEqual(latest["folder"], stage)
        self.assertFalse(w.project_run.passing_tests(latest))
        self.assertEqual(latest["retry_check"], mixed["retry_check"])
        self.assertEqual(self.ok("apply_project", folder=stage)["retry_check"], mixed["retry_check"])
        recovered = self.ok("run_project", **latest["retry_check"])
        self.assertEqual(recovered["outcome"], "tests_passed")
        self.assertEqual(recovered["prior_launch_log"], latest["last_run"]["log"])
        self.assertIn("extra check", recovered["next"])
        self.assertTrue(recovered["matches_manifest"])
        self.assertNotIn("retry_check", self.ok("resume_project", project="Orders")["latest"])
        self.assertTrue(w.project_run.passing_tests(self.ok("resume_project", project="Orders")["latest"]))
        self.assertEqual(len(list(w.OUT.glob("Code-*"))), 1)
        self.assertEqual((self.src/"rates.py").read_text(), CODE)

    def test_later_unavailable_check_keeps_earlier_proof_but_cannot_teach_a_verified_recipe(self):
        self.ok("track_task", project="Orders", goal="Check rates and validate the boundary")
        good = self.teach()
        stage = good["folder"]
        # A separate read-only boundary check works with the normal runner.
        check = ['python -c "from rates import charge; print(charge(5))"']
        actual = self.run_check(stage, commands=check)
        self.assertEqual(actual["outcome"], "command_passed")
        self.assertEqual(actual["commands"][0]["output"].strip(), "12")
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Extra check unavailable")):
            failed = self.run_check(stage, commands=check)
        self.assertEqual(failed["outcome"], "not_started")
        receipt = self.ok("track_task", project="Orders", finish=True)["latest_stage"]
        self.assertEqual(receipt["folder"], stage)
        self.assertEqual(receipt["last_outcome"], "not_started")
        self.assertFalse(receipt["last_command_passed"])
        self.assertTrue(receipt["earlier_test_run"] and receipt["test_run_passed"])
        self.assertEqual(receipt["test_log"], good["log"])
        self.assertEqual(receipt["verification"], "incomplete")
        self.assertEqual(receipt["retry_check"], {"folder": stage, "commands": CMD})
        self.assertEqual(failed["retry_check"], receipt["retry_check"])
        with learning.database() as db:
            self.assertEqual(db.execute("SELECT verified,plan FROM recipes WHERE project='orders'").fetchone(), (0, "[]"))
        retry = self.run_check(stage)
        self.assertTrue(retry["passed"])
        self.assertEqual(retry["prior_launch_log"], failed["log"])
        self.assertNotIn("from rates", str(retry))
        self.assertNotIn("prior_launch_log", self.run_check(stage))
        self.assertEqual((self.src/"rates.py").read_text(), CODE)

    def test_recovered_suite_keeps_failed_launch_distinct_in_delivery(self):
        self.ok("track_task", project="Orders", goal="Verify project")
        stage = self.teach()["folder"]
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Extra check unavailable")):
            failure = self.run_check(stage, commands=["python -V"])
        retry = self.ok("run_project", **failure["retry_check"])
        state = self.ok("resume_project", project="Orders")["latest"]
        self.assertEqual(state["last_run"]["prior_launch_log"], failure["log"])
        receipt = self.ok("track_task", project="Orders", finish=True)["latest_stage"]
        self.assertEqual(receipt["test_log"], retry["log"])
        self.assertTrue(receipt["test_run_passed"] and receipt["last_command_passed"])
        self.assertEqual(receipt["prior_launch_log"], failure["log"])
        self.assertIn("extra check", receipt["verification_next"])
        self.assertNotIn("retry_check", receipt)

    def test_no_scan_for_ordinary_suite_and_independent_pending_retries(self):
        first = self.teach()["folder"]
        second = self.run_check(edits=FIX)["folder"]
        with patch.object(w.project_run, "run_history", side_effect=AssertionError("Unneeded history scan")):
            self.assertTrue(self.run_check(first)["passed"])
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Unavailable")):
            failed = {stage: self.run_check(stage, commands=["python -V"]) for stage in (first, second)}
        for stage in (second, first):
            self.assertTrue(w.tasks.awaiting_retry("Orders", stage))
            self.assertEqual(self.run_check(stage)["prior_launch_log"], failed[stage]["log"])
            self.assertFalse(w.tasks.awaiting_retry("Orders", stage))
            with patch.object(w.project_run, "run_history", side_effect=AssertionError("Unneeded history scan")):
                self.assertNotIn("prior_launch_log", self.run_check(stage))
        # A stale marker cannot create evidence, even after reloading the saved task.
        w.tasks.follow("Orders", "Synthetic stale hint", tested_folder=first, retry=True)
        self.assertNotIn("prior_launch_log", self.run_check(first))
        self.assertFalse(w.tasks.awaiting_retry("Orders", first))

    def test_recheck_requires_the_same_recorded_copy_and_an_independent_test(self):
        def unavailable(folder):
            with patch.object(w.project_run, "resolve", side_effect=ValueError("Unavailable")):
                return self.run_check(folder, commands=["python --version"])
        passed = self.teach()
        folder = passed["folder"]
        with patch.object(w.project_run, "resolve", side_effect=ValueError("Runner unavailable")):
            self.assertNotIn("retry_check", self.run_check(folder))
        self.assertIn("retry_check", unavailable(folder))
        other = self.ok("revise_project", folder=folder, edits=[dict(file="rates.py", old="> 5", new=">= 5")])
        self.assertNotIn("retry_check", unavailable(other["relative_folder"]))
        self.assertEqual(self.run_check(other["relative_folder"])["outcome"], "tests_failed")
        self.assertNotIn("retry_check", unavailable(other["relative_folder"]))
        for extra in (dict(input_text="private input"), dict(commands=["cd ."]+CMD),
                      dict(commands=["python --version"]+CMD), dict(commands=CMD+["python --version"])):
            self.assertTrue(self.run_check(folder, **extra)["passed"])
            self.assertNotIn("retry_check", unavailable(folder))
        self.assertTrue(self.run_check(folder)["passed"])
        self.assertIn("retry_check", unavailable(folder))
        (w.OUT.parent/folder/"extra.py").write_text("# changed after verification")
        self.assertNotIn("retry_check", unavailable(folder))
        self.assertNotIn("retry_check", self.ok("resume_project", project="Orders")["latest"])

    def test_documented_check_is_a_fixed_suggestion_only(self):
        doc = self.src/"CURRENT.md"
        doc.write_text("For this project run only: python -m unittest.\n")
        checks = self.ok("project_map", folder=self.folder)["suggested_checks"]
        self.assertEqual(checks[0], CMD)
        self.assertIn("*test*.py", checks[1][0])
        self.assertEqual(self.run_check(commands=checks[0])["outcome"], "tests_failed")
        self.assertEqual(self.ok("revise_project", folder=self.folder, edits=FIX)["suggested_checks"][0], CMD)
        for other in ("Never run: python -m unittest", "Tests: python -m unittest && echo other",
                      "Tests: python -m unittest discover -s other", "Tests: python -m unittest; echo other"):
            doc.write_text(other)
            self.assertNotIn(CMD, self.ok("project_map", folder=self.folder)["suggested_checks"])

    def test_modified_run_cannot_certify_restored_copy(self):
        folder = self.ok("revise_project", folder=self.folder, edits=[])["relative_folder"]
        path = w.OUT.parent/folder/"rates.py"
        original = path.read_bytes()
        path.write_text(CODE.replace(">=", ">"))
        run = self.run_check(folder)
        self.assertTrue(run["passed"])
        self.assertFalse(run["matches_manifest"])
        path.write_bytes(original)
        self.assertNotIn("last_run", self.ok("resume_project", project="Orders")["latest"])

    def test_interleaved_diagnostic_keeps_same_plan_evidence(self):
        self.assertFalse(self.run_check()["passed"])
        self.assertTrue(self.run_check(commands=["python -V"])["passed"])
        self.assertTrue(self.run_check(edits=FIX)["passed"])
        self.assertIn("repair_candidate", self.ok("project_map", folder=self.folder))

    def test_old_matching_and_conflicting_repairs(self):
        self.teach()
        with learning.database() as db:
            project, sig, raw = db.execute("SELECT project,sig,evidence FROM repairs").fetchone()
            for i in range(28):
                other = dict(json.loads(raw), project_sha=str(i))
                db.execute("INSERT INTO repairs(project,sig,kind,change,seen,evidence) VALUES(?,?,'code',?,5,?)",
                           (project, sig, str(i), json.dumps(other)))
        self.assertIn("repair_candidate", self.ok("project_map", folder=self.folder))
        with learning.database() as db:
            other = json.loads(raw)
            other["edits"][0]["new"] = "    return 12"
            db.execute("INSERT INTO repairs(project,sig,kind,change,seen,evidence) VALUES(?,?,'code','other',8,?)",
                       (project, sig, json.dumps(other)))
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))

    def test_version_query_does_not_clear_failed_tests(self):
        good = self.teach()
        bad = self.run_check(good["folder"], edits=[dict(file="rates.py", old="> 5", new=">= 5")])
        self.assertTrue(self.run_check(bad["folder"], commands=["python -V"])["passed"])
        out = self.ok("resume_project", project="Orders")
        for item in (out["latest"], self.ok("apply_project", folder=bad["folder"])):
            self.assertTrue(item["last_run"]["passed"])
            self.assertFalse(item["last_test_run"]["passed"])
        self.assertEqual(out["previous_passing_run"]["folder"], good["folder"])

    def test_added_file_invalidates_recorded_run(self):
        good = self.teach()
        (w.OUT.parent/good["folder"]/"injected.py").write_text("extra = True")
        latest = self.ok("resume_project", project="Orders")["latest"]
        self.assertNotIn("last_run", latest)
        self.assertNotIn("last_test_run", latest)
        self.assertNotEqual(latest["integrity"], "recorded files match")

    def test_read_only_project_shorthand(self):
        self.assertEqual(self.ok("project_map", folder="Orders")["folder"], self.folder)
        self.assertIn("rates.py", json.dumps(self.ok("search_project", folder="Orders", query="charge")))

    def test_from_first_failure_to_next_chat(self):
        first = self.run_check()
        self.assertFalse(first["passed"])
        self.assertIn("test_contract", first["tests"][0]["failure"])
        self.assertEqual(first["tests"][0]["total"], 2)
        good = self.run_check(edits=FIX)
        self.assertTrue(good["passed"])
        self.assertEqual(good["tests"][0]["passed"], 2)
        learning._ready.clear()
        learning._recent.clear()
        learning._shown.clear()
        hint = self.ok("project_map", folder=self.folder)["repair_candidate"]
        self.assertEqual(hint["commands"], CMD)
        self.assertIn("test_contract", hint["failure"])
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=good["folder"]))
        out = self.run_check()
        self.assertEqual(hint["edits"], out["repair_candidate"]["edits"])
        self.assertIn("seen_before", out)
        self.assertTrue(self.run_check(edits=hint["edits"])["passed"])
        self.assertEqual((self.src/"rates.py").read_text(), CODE)
        repair = learning.report()["repairs"][0]
        self.assertGreaterEqual(repair["helped"], 1)
        self.assertEqual(learning.forget(repair["id"]), 1)
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))

    def test_stale_test_source_other_project_and_disabled_learning(self):
        self.teach()
        self.assertIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.project("Other", {"rates.py": CODE, "test_rates.py": TEST})
        self.assertNotIn("seen_before", self.run_check("Inbox/Other"))
        self.assertNotIn("repair_candidate", self.ok("project_map", folder="Inbox/Other"))
        for name, body in (("rates.py", CODE+"# revised\n"), ("test_rates.py", TEST+"# revised\n")):
            p = self.src/name
            before = p.read_bytes()
            p.write_bytes(body.encode())
            self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))
            self.assertNotIn("repair_candidate", self.run_check())
            p.write_bytes(before)
        learning.SETTINGS.write_text('{"enabled":"off"}')
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.assertNotIn("seen_before", self.run_check())

    def test_changed_written_contract_overrides_old_passing_repair(self):
        contract = self.src/"RULES.md"
        contract.write_text("Discount starts above five.")
        self.teach()
        self.assertIn("repair_candidate", self.ok("project_map", folder=self.folder))
        contract.write_text("New contract. Discount starts at five. The old tests need updating.")
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.assertNotIn("repair_candidate", self.run_check())

    def test_wrong_check_or_changed_test_does_not_teach_a_fix(self):
        for edits, commands in ((FIX, ["python -V"]), (FIX+[dict(file="test_rates.py", old="charge(5)", new="charge(4)")], CMD)):
            self.run_check()
            self.assertTrue(self.run_check(edits=edits, commands=commands)["passed"])
            self.assertEqual(learning.report()["repairs"], [])

    def test_new_failure_is_not_success(self):
        self.project("Bugs", {"rates.py": CODE.replace("count >=", "missing >="), "test_rates.py": TEST})
        failed = self.run_check("Inbox/Bugs", edits=[])
        self.assertFalse(failed["passed"])
        staged = self.ok("revise_project", folder="Inbox/Bugs", edits=[])["relative_folder"]
        self.assertFalse(self.run_check(staged)["passed"])
        self.assertFalse(self.run_check(staged, edits=[dict(file="rates.py", old="missing", new="another")])["passed"])
        self.assertEqual(learning.report()["repairs"], [])
        self.assertEqual(learning.report()["run_outcomes"]["failed"], 3)

    def test_resume_and_preview_know_which_version_passed(self):
        good = self.teach()
        bad = self.run_check(good["folder"], edits=[dict(file="rates.py", old="> 5", new=">= 5")])
        latest = self.ok("resume_project", project="Orders")
        self.assertEqual(latest["latest"]["folder"], bad["folder"])
        self.assertFalse(latest["latest"]["last_run"]["passed"])
        self.assertIn("test_contract", latest["latest"]["last_run"]["tests"][0]["failure"])
        self.assertEqual(latest["previous_passing_run"]["folder"], good["folder"])
        self.assertFalse(latest["previous_passing_run"]["applies_to_latest"])
        self.assertIn("repair_candidate", latest)
        preview = self.ok("apply_project", folder=good["folder"])
        self.assertEqual(preview["last_run"]["tests"][0]["passed"], 2)
        self.assertFalse(self.ok("apply_project", folder=bad["folder"])["last_run"]["passed"])

    def test_nested_test_plan_is_replayable_and_beats_version_check(self):
        self.project("Suite", {"service one/rates.py": CODE.replace(">=", ">"), "service one/test_rates.py": TEST})
        commands = ['cd "service one"', *CMD]
        self.assertTrue(self.run_check("Inbox/Suite", commands=commands)["passed"])
        for _ in range(3):
            self.run_check("Inbox/Suite", commands=["python -V"])
        checks = self.ok("project_map", folder="Inbox/Suite")["suggested_checks"]
        self.assertEqual(checks[0], commands)
        self.assertTrue(self.run_check("Inbox/Suite", commands=checks[0])["passed"])

    def test_no_credit_for_all_skipped(self):
        self.project("Skips", {"rates.py": CODE, "test_rates.py": TEST.replace("class Order", "@unittest.skip('later')\nclass Order")})
        result = self.run_check("Inbox/Skips")
        self.assertEqual(result["tests"][0]["skipped"], 2)
        self.assertEqual(result["tests"][0]["passed"], 0)
        self.assertFalse(result["passed"])
        self.assertEqual(learning.known_checks("Skips"), [])

    def test_swallowed_failure_is_not_a_pass(self):
        self.project("Wrapped", {"rates.py": CODE, "test_rates.py": TEST,
                                 "check.py": "import unittest\nunittest.main(module='test_rates', exit=False)\n"})
        result = self.run_check("Inbox/Wrapped", commands=["python check.py"])
        self.assertEqual(result["commands"][0]["exit_code"], 0)
        self.assertEqual(result["tests"][0]["failed"], 1)
        self.assertFalse(result["passed"])
        self.assertEqual(learning.known_checks("Wrapped"), [])

    def test_colored_runner_output_agrees_with_mutation_result(self):
        script = ("from rates import charge\n"
                  "if charge(5) != 12:\n"
                  "    print('\\x1b[31m1 failed\\x1b[0m, 2 passed in 0.05s')\n"
                  "    raise SystemExit(1)\n"
                  "print('\\x1b[32m3 passed\\x1b[0m in 0.02s')\n")
        self.project("Colors", {"rates.py": CODE.replace(">=", ">"), "test_color.py": script})
        out = self.run_check("Inbox/Colors", commands=["python test_color.py"],
                             break_code=[dict(file="rates.py", old="> 5", new=">= 5")])
        self.assertTrue(out["passed"])
        self.assertTrue(out["break_code"]["tests_caught_it"])
        self.assertEqual(out["tests"][0]["passed"], 3)
        self.assertTrue(w.project_run.ran_no_tests(["pytest"], "\x1b[33mno tests ran\x1b[0m", self.src))

    def test_no_reusable_fix_after_unsuccessful_mutation_or_private_stdin(self):
        for kw in (dict(input_text="private value"),
                   dict(break_code=[dict(file="rates.py", old="> 5", new=">= 6")])):
            self.assertFalse(self.run_check()["passed"])
            out = self.run_check(edits=FIX, **kw)
            self.assertTrue(out["passed"])
            if "break_code" in kw:
                self.assertFalse(out["break_code"]["tests_caught_it"])
            self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.assertNotIn("private value", str(self.rows("SELECT * FROM runs")))

    def test_undo_retires_the_applied_repair(self):
        good = self.teach()
        self.assertIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.ok("apply_project", action="apply", folder=good["folder"])
        self.ok("apply_project", action="undo", project="Orders")
        self.assertEqual((self.src/"rates.py").read_text(), CODE)
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))
        self.assertFalse(learning.report()["repairs"][0]["active"])

    def test_undo_retires_only_recipe_for_applied_backup(self):
        self.ok("track_task", project="Orders", goal="Correct order rate threshold", steps=["Fix and check"])
        good = self.teach()
        receipt = self.ok("apply_project", action="apply", folder=good["folder"])["backup"]
        self.ok("track_task", project="Orders", done=[1], finish=True, lesson="Check the threshold.")
        self.ok("track_task", project="Orders", goal="Review freight invoices", steps=["Review"])
        self.ok("track_task", project="Orders", done=[1], finish=True, lesson="Check the totals.")
        self.ok("apply_project", action="undo", project="Orders", folder=receipt)
        recipes = {r["goal"]: r["active"] for r in learning.report()["recipes"]}
        self.assertEqual(recipes, {"Correct order rate threshold": False, "Review freight invoices": True})
        self.assertNotIn("Correct order rate threshold", str(learning.similar("Orders", "Correct order rate threshold")))
        self.assertIn("Review freight invoices", str(learning.similar("Orders", "Review freight invoices")))

    def test_undo_before_plan_finish_is_not_relearned(self):
        self.ok("track_task", project="Orders", goal="Correct order rate threshold", steps=["Fix and check"])
        good = self.teach()
        self.ok("apply_project", action="apply", folder=good["folder"])
        self.ok("apply_project", action="undo", project="Orders")
        self.ok("track_task", project="Orders", done=[1], finish=True, lesson="Check the threshold.")
        self.assertFalse(learning.report()["recipes"][0]["active"])

    def test_unlinked_recipe_is_not_guessed_on_undo(self):
        good = self.teach()
        self.ok("apply_project", action="apply", folder=good["folder"])
        learning.finished("Orders", "Review freight invoices", ["Review"], "Check the totals.")
        self.ok("apply_project", action="undo", project="Orders")
        self.assertTrue(learning.report()["recipes"][0]["active"])

    def test_competing_passing_changes_ask_for_judgment(self):
        self.teach()
        self.assertFalse(self.run_check()["passed"])
        self.assertTrue(self.run_check(edits=[dict(file="rates.py", old=">= 5", new=">= 6")])["passed"])
        self.assertEqual(len(learning.report()["repairs"]), 2)
        self.assertNotIn("repair_candidate", self.ok("project_map", folder=self.folder))


class Adaptation(Workspace):
    def test_restored_learning_file_is_migrated_in_same_process(self):
        self.ok("calculate", expression="1+2")
        path = learning.location()
        restored = path.with_name("restore.sqlite3")
        with sqlite3.connect(restored) as db:
            db.execute("CREATE TABLE runs(id INTEGER PRIMARY KEY, project TEXT, folder TEXT, sig TEXT, error TEXT, passed INTEGER, plan TEXT, ts REAL)")
            db.execute("INSERT INTO runs(project,passed) VALUES('restored',1)")
        db.close()
        restored.replace(path)
        self.ok("calculate", expression="6*7")
        self.assertEqual(self.rows("SELECT project,passed,evidence FROM runs"), [("restored", 1, "{}")])
        self.assertEqual(self.rows("SELECT ok FROM calls"), [(1,)])

    def test_schema_failure_rolls_back_and_retries(self):
        path = learning.location()
        path.parent.mkdir(exist_ok=True)
        # Keep an existing table and row through a failed migration.
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE local_data(value TEXT)")
            db.execute("INSERT INTO local_data VALUES('preserved')")
        db.close()
        with patch.object(learning, "SCHEMA", learning.SCHEMA + "INVALID SQL;"):
            with self.assertRaises(sqlite3.OperationalError), learning.database():
                self.fail("unexpected success")
        with sqlite3.connect(path) as db:
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            row = db.execute("SELECT value FROM local_data").fetchone()
        db.close()
        self.assertEqual(tables, [("local_data",)])
        self.assertEqual(row, ("preserved",))
        with learning.database() as db:
            self.assertFalse(db.in_transaction)
            self.assertGreaterEqual(db.execute("PRAGMA synchronous").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT COUNT(evidence) FROM repairs").fetchone(), (0,))
        self.ok("calculate", expression="4*7")
        self.assertEqual(self.rows("SELECT ok FROM calls"), [(1,)])

    def test_learns_only_after_two_unambiguous_corrections(self):
        for i in (3, 7):
            self.fails("calculate", calc_text=f"{i}*3")
            self.assertEqual(self.ok("calculate", expression=f"{i}*3")["result"], i*3)
        learning._recent.clear()
        learning._ready.clear()
        self.assertEqual(self.ok("calculate", calc_text="41+1")["result"], 42)
        self.assertEqual(self.ok("calculate", calc_text="9", expression="4")["result"], 4)
        alias = learning.report()["aliases"][0]
        self.assertEqual(alias["used"], 1)
        self.assertNotIn("41+1", str(alias))
        learning.SETTINGS.write_text('{"enabled":"off"}')
        self.fails("calculate", calc_text="4+1")
        learning.SETTINGS.write_text('{"enabled":"on"}')
        learning.forget(alias["id"])
        self.fails("calculate", calc_text="4+1")

    def test_different_values_and_writes_cannot_teach_aliases(self):
        for i in (1, 2, 3):
            self.fails("calculate", question_text=str(i))
            self.ok("calculate", expression=str(i+1))
            self.fails("stage_code", payload={"a.py": "x=1"})
            self.ok("stage_code", files={"a.py": "x=1"})
        self.assertEqual(learning.report()["aliases"], [])

    def test_recipe_finds_prior_steps_and_can_be_retired(self):
        learning.finished("Reports", "Prepare monthly return", ["Reconcile freight invoices", "Check ledger"], "Verify totals.")
        learning.finished("Reports", "Repair invoice template", ["Choose colors"], "Use the template.")
        found = learning.similar("Reports", "Reconcile freight invoices")
        self.assertEqual(found[0]["goal"], "Prepare monthly return")
        recipe = next(x for x in learning.report()["recipes"] if x["goal"] == found[0]["goal"])
        learning.forget(recipe["id"])
        self.assertNotIn("Prepare monthly return", str(learning.similar("Reports", "Reconcile freight invoices")))

    def test_retire_bad_alias_and_skip_conflicts(self):
        for i in (1, 2):
            self.fails("calculate", calc_text=str(i))
            self.ok("calculate", expression=str(i))
        for i in (1, 2):
            self.fails("calculate", calc_text="2/0")
        self.assertFalse(learning.report()["aliases"][0]["active"])
        self.fails("calculate", calc_text="2+2")
        with learning.database() as db:
            for key in ("file", "files"):
                db.execute("INSERT INTO aliases(tool,alias,target,examples) VALUES('read_file','ambiguous',?,2)", (key,))
        self.assertIsNone(learning.alias_for("read_file", {"ambiguous": "a"}, {"file": {}, "files": {}}))

    def test_additive_migration_preserves_old_rows_and_is_idempotent(self):
        path = learning.location()
        path.parent.mkdir()
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE runs(id INTEGER PRIMARY KEY, project TEXT, folder TEXT, sig TEXT, error TEXT, passed INTEGER, plan TEXT, ts REAL)")
            db.execute("INSERT INTO runs(project,passed,plan) VALUES('orders',1,'[]')")
            db.execute("CREATE TABLE repairs(id INTEGER PRIMARY KEY, project TEXT, sig TEXT, error TEXT, kind TEXT, change TEXT, seen INTEGER DEFAULT 1, helped INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, ts REAL, UNIQUE(project,sig,change))")
            db.execute("INSERT INTO repairs(project,kind,change) VALUES('orders','code','legacy')")
            db.execute("CREATE TABLE recipes(id INTEGER PRIMARY KEY, project TEXT, goal TEXT, steps TEXT, plan TEXT, lesson TEXT, verified INTEGER, undone INTEGER DEFAULT 0, ts REAL)")
            db.execute("INSERT INTO recipes(project,goal,steps,plan,lesson,verified) VALUES('orders','legacy recipe','[]','[]','',0)")
        db.close()
        for _ in range(2):
            learning._ready.clear()
            self.ok("calculate", expression="8*2")
            self.assertEqual(self.rows("SELECT project,passed,evidence FROM runs"), [("orders", 1, "{}")])
            self.assertFalse(learning.report()["repairs"][0]["tested"])
            self.assertIsNone(learning.candidate("Orders", files={}))
            self.assertEqual(self.rows("SELECT goal,backups,undone FROM recipes"), [("legacy recipe", "[]", 0)])

    def test_runner_summaries(self):
        report = test_results.summary
        self.assertIsNone(report("Finished 5 items in 1s"))
        row = report("Ran 4 tests in 0.01s\r\n\r\nOK (skipped=1, expected failures=2)\r\n")
        self.assertEqual((row["passed"], row["skipped"]), (1, 3))
        row = report("FAILED a.py::test_orders - assert False\n=== 1 failed, 12 passed, 2 skipped in 0.05s ===")
        self.assertEqual((row["failure"], row["total"], row["passed"]), ("a.py::test_orders", 15, 12))
        row = report("not ok 1 - billing\n# tests 3\n# pass 1\n# fail 1\n# skipped 1\n")
        self.assertEqual((row["failure"], row["passed"]), ("billing", 1))

    def test_outcomes_are_immediately_durable_and_failed_writes_roll_back(self):
        learning.succeeded("calculate", {})
        self.assertEqual(self.rows("SELECT tool FROM calls"), [("calculate",)])
        with self.assertRaises(RuntimeError):
            with learning.database() as db:
                self.assertGreaterEqual(db.execute("PRAGMA synchronous").fetchone()[0], 2)
                db.execute("DELETE FROM calls")
                raise RuntimeError("interrupted")
        self.assertEqual(self.rows("SELECT tool FROM calls"), [("calculate",)])
        learning.forget("all")
        self.assertFalse(list(learning.location().parent.glob("experience.sqlite3*")))


class VisionLifecycle(Workspace):
    def test_same_mcp_manager_reports_owned_worker_lifecycle(self):
        # Real loopback subprocess; deterministic fixture response, not a live VLM.
        from harness_vision import VisionWorkerTests, make_patterned_png
        import vision_worker
        fixture = VisionWorkerTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture._write_cfg(idle_ttl_seconds=2)
        self.project("Vision", {"sample.png": make_patterned_png((100, 100)),
                                "other.png": make_patterned_png((120, 100))})
        with patch.object(vision_worker, "MANAGER", fixture.mgr):
            self.ok("calculate", expression="2+2")
            self.assertIsNone(self.ok("inspect_image", action="status")["process_id"])
            first = self.ok("inspect_image", file="Inbox/Vision/sample.png", question="Check the pattern")
            self.assertEqual(first["status"], "inspected")
            self.assertTrue(first["cold_start"])
            status = self.ok("inspect_image", action="status")
            worker = fixture.mgr._proc
            self.assertEqual(status["process_id"], worker.pid)
            warm = self.ok("inspect_image", file="Inbox/Vision/other.png", question="Check the pattern")
            self.assertFalse(warm["cold_start"])
            self.assertTrue(self.ok("inspect_image", file="Inbox/Vision/other.png", question="Check the pattern")["cached"])
            receipt = self.ok("inspect_image", action="unload")
            self.assertTrue(receipt["exit_confirmed"])
            self.assertEqual(receipt["process_id"], worker.pid)
            self.assertIsNotNone(worker.poll())
            self.assertIsNone(self.ok("inspect_image", action="status")["process_id"])


class Trial(Workspace):
    def test_live_runner_records_malformed_reply_and_keeps_next_case(self):
        import runpy
        from unittest.mock import MagicMock

        script = str(Path(__file__).with_name("harness_live.py"))
        studio = SimpleNamespace(base="http://127.0.0.1:8888", key="private")
        with (patch.dict(sys.modules, local_studio=studio), patch.object(sys, "argv", [script]),
              patch.object(sys, "path", list(sys.path))):
            trial = runpy.run_path(script)["trial"]
        http = MagicMock()
        reply = http.post.return_value.__enter__.return_value
        reply.status_code = 200
        call = {"id": "a", "function": {"name": "inspect_cad", "arguments": '{"file":"tray_lid"}'}}
        reply.json.side_effect = [
            {"choices": [{"message": {"tool_calls": [call]}}]},
            {"choices": [{"message": {"tool_calls": [call, None]}, "finish_reason": "tool_calls"}]},
            {"choices": [{"message": {"content": "test response"}, "finish_reason": "stop"}]}]
        rows = [asyncio.run(trial("lid", None, http, "mock", [])) for _ in range(3)]
        self.assertEqual([r["stop"] for r in rows],
                         ["response error: ValueError", "incomplete or repeated tool call", "stop"])
        self.assertEqual(http.post.call_count, 3)
        self.assertTrue(all(c.kwargs["headers"]["Connection"] == "close" for c in http.post.call_args_list))
        self.assertTrue(all(not r["events"] and r["originals"] for r in rows))
        self.assertNotIn("private", json.dumps(rows))

    def test_transport_failure_is_counted_without_retry_or_disclosing_details(self):
        import requests
        studio = SimpleNamespace(base="http://127.0.0.1:8888", status=lambda: {"active_model": "mock"}, key="private")
        duplicate = {"id": "abc", "function": {"name": "calculate", "arguments": "{}"}}
        sequence = [requests.ConnectionError("private exception detail"), {},
                    {"choices": [{"finish_reason": "length", "message": {"tool_calls": [{"id": "partial"}]}}]},
                    {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [duplicate, duplicate]}}]},
                    {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [duplicate, {}]}}]},
                    {"choices": [{"finish_reason": "stop", "message": {"content": "2598960 and 2305843009213693951"}}]}]
        def post(url, **kwargs):
            self.assertEqual(kwargs["headers"]["Connection"], "close")
            item = sequence.pop(0)
            if isinstance(item, Exception):
                raise item
            return SimpleNamespace(status_code=200, json=lambda: item)
        dest = self.root/"interrupted.json"
        args = argparse.Namespace(cases=["exact_numbers"], rounds=3, seed=6, effort="medium", temperature=0.15)
        with (patch.dict(sys.modules, local_studio=studio), patch("requests.Session.post", side_effect=post),
              redirect_stdout(io.StringIO())):
            asyncio.run(paired_hard.run(args, dest))
        self.assertFalse(sequence)
        text = dest.read_text("utf8")
        self.assertNotIn("private", text)
        rows = json.loads(text)["rows"]
        self.assertEqual([row["stop"] for row in rows],
                         ["HTTP transport error", "HTTP incomplete response"]+["HTTP incomplete tool call"]*3+["stop"])
        self.assertEqual([row["passed"] for row in rows], [False]*5+[True])
        self.assertEqual(sum(row["calls"] for row in rows), 0)

    def test_real_hard_driver_with_simulated_studio_and_fresh_learning_control(self):
        # A scripted model repeats an argument mistake, correcting it only on a tool error.
        studio = SimpleNamespace(base="http://127.0.0.1:8888", status=lambda: {"active_model": "mock"}, key="private")
        def post(url, **kwargs):
            self.assertEqual(url, studio.base+"/v1/chat/completions")
            msgs = kwargs["json"]["messages"]
            if len(msgs) == 2 or (len(msgs) == 4 and "result" not in msgs[-1]["content"]):
                key = "calc_text" if len(msgs) == 2 else "expression"
                func = dict(name="calculate", arguments=json.dumps({key: "comb(52,5)"}))
                msg = dict(role="assistant", tool_calls=[dict(id="abc", function=func)])
            else:
                msg = dict(role="assistant", content="2598960 and 2305843009213693951")
            return SimpleNamespace(status_code=200, json=lambda: dict(choices=[dict(message=msg, finish_reason="stop")]))
        dest = self.root/"trial.json"
        args = argparse.Namespace(cases=["exact_numbers"], rounds=3, seed=6, effort="medium", temperature=0.15)
        with (patch.dict(sys.modules, local_studio=studio), patch("requests.Session.post", side_effect=post),
              redirect_stdout(io.StringIO())):
            asyncio.run(paired_hard.run(args, dest))
        trial = json.loads(dest.read_text("utf8"))
        self.assertNotIn("private", str(trial))
        self.assertNotIn("2598960", str(trial))
        self.assertFalse(learning.location().exists())
        rows = paired_hard.index_rows(trial)
        self.assertEqual([r["calls"] for r in rows["fresh"].values()], [2, 2, 2])
        self.assertEqual([r["calls"] for r in rows["retained"].values()], [2, 2, 1])
        other = deepcopy(trial)
        other["protocol"]["profile"]["active_model"] = "other"
        with self.assertRaises(ValueError):
            paired_hard.compare(trial, other)
        other = deepcopy(trial)
        other["rows"].pop()
        with self.assertRaises(ValueError):
            paired_hard.compare(trial, other)
        other = deepcopy(trial)
        other["rows"][1] = trial["rows"][0]
        with self.assertRaises(ValueError):
            paired_hard.index_rows(other)
        rows["fresh"][(0, "exact_numbers")]["passed"] = False
        rows["retained"][(1, "exact_numbers")]["passed"] = False
        with redirect_stdout(io.StringIO()):
            self.assertEqual(paired_hard.paired(rows["fresh"], rows["retained"], "A", "B"), (1, 1))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    unittest.main(verbosity=2)
