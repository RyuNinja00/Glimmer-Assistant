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

CODE = "def charge(count):\n    return 8 if count >= 5 else 12\n"
TEST = ("import unittest\nfrom rates import charge\n"
        "class Order(unittest.TestCase):\n"
        "    def test_contract(self): self.assertEqual(charge(5), 12)\n"
        "    def test_bulk(self): self.assertEqual(charge(6), 8)\n")
FIX = [dict(file="rates.py", old=">= 5", new="> 5")]
CMD = ["python -m unittest"]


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
