"""Proving tests with a deliberate bug, and exact CSV answers. Offline, synthetic data, real MCP session."""
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_rc3 import Workspace, w

PARSE = "def parse(text):\n    y, m, d = (int(x) for x in text.split('-'))\n    if not 1 <= m <= 12:\n        raise ValueError('month')\n    return y, m, d\n"
WEAK = "import unittest\nfrom parse import parse\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(parse('2026-12-31'), (2026, 12, 31))\n"
STRONG = WEAK+"    def test_month(self):\n        with self.assertRaises(ValueError): parse('2026-13-01')\n"
RUN = ["python -m unittest"]
BUG = [dict(file="parse.py", old="<= 12", new="<= 13")]


class BreakCode(Workspace):
    def copies(self):
        return sorted(p.name for p in w.OUT.glob("Code-*"))

    def test_grader_requires_a_pass_on_the_graded_copy(self):
        import harness_hard
        env = harness_hard.Env(self.root)
        self.project("Date", {"parse.py": PARSE, "test_parse.py": STRONG})
        folder = self.ok("revise_project", folder="Inbox/Date", edits=[])["relative_folder"]
        self.assertTrue(self.ok("run_project", folder=folder, commands=RUN)["passed"])
        env.calls.append(("run_project", False))
        env.require_passing_run()
        self.ok("revise_project", folder=folder, edits=BUG)
        with self.assertRaisesRegex(AssertionError, "graded copy"):
            env.require_passing_run()
        latest = w.rel(env.latest())
        self.assertFalse(self.ok("run_project", folder=latest, commands=RUN)["passed"])
        with self.assertRaisesRegex(AssertionError, "graded copy"):
            env.require_passing_run()
        self.ok("run_project", folder=latest, commands=RUN, edits=[dict(file="parse.py", old="<= 13", new="<= 12")])
        env.require_passing_run()

    def test_good_tests_catch_the_bug_and_nothing_broken_is_kept(self):
        self.project("Date", {"parse.py": PARSE})
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, edits=[dict(file="test_parse.py", content=STRONG)], break_code=BUG)
        self.assertTrue(out["passed"])
        self.assertTrue(out["break_code"]["tests_caught_it"], out)
        self.assertEqual(out["break_code"]["changed"], ["parse.py"])
        self.assertNotIn("hint", out["break_code"])
        self.assertEqual(len(self.copies()), 1)
        self.assertEqual((w.OUT/self.copies()[0]/"parse.py").read_text(), PARSE)
        self.assertEqual((w.BOX/"Date/parse.py").read_text(), PARSE)
        # A new chat continues from the working copy, and its run still counts as passed.
        latest = self.ok("resume_project", project="Date")["latest"]
        self.assertTrue(latest["last_run"]["passed"])
        self.assertNotIn("<= 13", json.dumps(self.ok("read_file", file=out["folder"]+"/parse.py")))

    def test_weak_tests_are_reported(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": WEAK})
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=BUG)
        self.assertTrue(out["passed"])
        self.assertFalse(out["break_code"]["tests_caught_it"])
        self.assertIn("nothing tests it", out["break_code"]["hint"])
        self.assertEqual(self.copies(), [])

    def test_setup_failure_is_not_a_test_failure(self):
        setup = ("from parse import parse\ntry: parse('2026-13-01')\n"
                 "except ValueError: pass\nelse: raise SystemExit(2)\n")
        self.project("Date", {"parse.py": PARSE, "test_parse.py": STRONG, "setup.py": setup})
        out = self.ok("run_project", folder="Inbox/Date", commands=["python setup.py", *RUN], break_code=BUG)
        self.assertTrue(out["passed"])
        proof = out["break_code"]
        self.assertFalse(proof["tests_caught_it"])
        self.assertEqual((proof["command"], proof["exit_code"]), ("python setup.py", 2))
        self.assertIn("inconclusive", proof["hint"])
        self.assertFalse(json.loads((w.OUT.parent/out["log"]).with_name("run.json").read_bytes())["tests_caught_bug"])
        # A failing test earlier in a longer plan is still evidence.
        out = self.ok("run_project", folder="Inbox/Date", commands=[*RUN, "python -V"], break_code=BUG)
        self.assertTrue(out["break_code"]["tests_caught_it"])

    def test_changing_the_test_and_code_is_not_proof(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": WEAK})
        changed_test = dict(file="test_parse.py", old="(2026, 12, 31)", new="(2000, 1, 1)")
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=BUG+[changed_test])
        self.assertTrue(out["passed"])
        self.assertFalse(out["break_code"]["tests_caught_it"])
        self.assertIn("not the tests", out["break_code"]["hint"])
        self.assertEqual((w.BOX/"Date/test_parse.py").read_text(), WEAK)

    def test_non_test_exit_is_inconclusive_even_as_the_only_step(self):
        self.project("Date", {"parse.py": PARSE, "build.py": "import sys\nsys.exit(0)\n"})
        out = self.ok("run_project", folder="Inbox/Date", commands=["python build.py"],
                      break_code=[dict(file="build.py", old="exit(0)", new="exit(1)")])
        self.assertFalse(out["break_code"]["tests_caught_it"])
        self.assertIn("inconclusive", out["break_code"]["hint"])

    def test_runner_diagnostics(self):
        for output in ("1 failed, 3 passed in 0.10s", "# fail 1", "ℹ fail 1", "Tests: 1 failed, 1 total",
                       "--- FAIL: TestParse (0.01s)", "test result: FAILED. 0 passed; 1 failed; 0 ignored"):
            self.assertTrue(w.project_run.test_failure(output), output)
        for output in ("1 failed download", "FAILED (errors=1)", "Ran 1 test in 0.1s\nFAILED (errors=1)",
                       "setup failed", "1 passed in 0.04s", "AssertionError: bad configuration"):
            self.assertFalse(w.project_run.test_failure(output), output)

    def test_code_that_does_not_load_is_no_proof(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": WEAK})
        for bug in ([dict(file="parse.py", old="def parse(text):", new="def parse(text:")], [dict(file="parse.py", old="def parse", new="def other")],
                    [dict(file="parse.py", delete=True)]):
            proof = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=bug)["break_code"]
            self.assertFalse(proof["tests_caught_it"], bug)
            self.assertIn("proves nothing", proof["hint"])

    def test_a_mistake_in_the_bug_keeps_the_real_run(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": STRONG})
        for bug, reason in (([dict(file="parse.py", old="missing text", new="x")], "was not tried"),
                            ([dict(file="test_parse.py", old="2026-13-01", new="2026-12-01")], "not the tests"),
                            ([dict(file="parse.py", old="<= 12", new="<= 12")], "was not tried")):
            out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=bug)
            self.assertTrue(out["passed"])
            self.assertFalse(out["break_code"]["tests_caught_it"])
            self.assertIn(reason, out["break_code"]["hint"])

    def test_failing_tests_come_first(self):
        self.project("Date", {"parse.py": PARSE.replace("<= 12", "<= 13"), "test_parse.py": STRONG})
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=[dict(file="parse.py", old="<= 13", new="<= 14")])
        self.assertFalse(out["passed"])
        self.assertIn("did not pass on the unbroken code", out["break_code"]["hint"])

    def test_wrong_spelling_of_the_arguments_is_repaired(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": STRONG})
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=dict(path="parse.py", old_string="<= 12", new_string="<= 13"))
        self.assertTrue(out["break_code"]["tests_caught_it"])

    def test_the_log_is_the_real_run(self):
        self.project("Date", {"parse.py": PARSE, "test_parse.py": STRONG})
        out = self.ok("run_project", folder="Inbox/Date", commands=RUN, break_code=BUG)
        self.assertNotIn("FAILED", (w.OUT.parent/out["log"]).read_text())
        self.assertIn("FAILED", out["break_code"]["output"])


class Csv(Workspace):
    def table(self, text, name="t.csv"):
        self.project("", {name: text})
        return "Inbox/"+name

    def ask(self, file, **args):
        return self.ok("summarize_csv", file=file, **args)

    def test_random_tables_match_plain_python(self):
        rng = random.Random(3)
        for _ in range(12):
            rows = [(i, rng.choice(["North", "South"]), rng.randint(1, 9), rng.randint(5, 80), rng.choice(["ok", "cancelled"])) for i in range(rng.randint(1, 300))]
            file = self.table("id,region,qty,unit_price,status\n"+"".join(",".join(map(str, r))+"\n" for r in rows))
            good = [r for r in rows if r[1] == "North" and r[4] != "cancelled" and r[2] >= 3]
            out = self.ask(file, where="region == 'North' and status != 'cancelled' and qty >= 3", value="qty*unit_price")
            self.assertEqual((out["matching_rows"], out["rows"]), (len(good), len(rows)))
            self.assertEqual(out["value"].get("total", 0), sum(r[2]*r[3] for r in good))
            grouped = {g["group"]: g["total"] for g in self.ask(file, value="qty*unit_price", group_by="region")["groups"]}
            self.assertEqual(grouped, {n: sum(r[2]*r[3] for r in rows if r[1] == n) for n in {r[1] for r in rows}})

    def test_large_values_and_decimal_filters(self):
        file = self.table("id,n\none,1000000000000000001\ntwo,0.10000000000000001\nthree,0.1\nfour,e3\n")
        self.assertEqual(self.ask(file, where="id == 'one'")["columns"]["n"]["total"], 1000000000000000001)
        self.assertEqual(self.ask(file, where="id == 'one'", value="n")["value"]["total"], 1000000000000000001)
        out = self.ask(file, where="n == 0.10000000000000001", value="n")
        self.assertEqual((out["matching_rows"],out["value"]["total"]), (1, "0.10000000000000001"))
        self.assertEqual(self.ask(file, value="n")["not_numeric_examples"], ["e3"])
        file = self.table("id,n\na,1e400\nb,3\nc,1e-400\n")
        groups = self.ask(file, group_by="id", value="n")["groups"]
        self.assertEqual([g["total"] for g in groups], [10**400,3,"1E-400"])

    def test_extreme_exponents_report_the_problem(self):
        file = self.table("n\n1\n")
        self.fails("summarize_csv", "decimal calculation range", file=file, value="1e1000000")
        self.fails("summarize_csv", "decimal places", file=file, value="round(n,1e1000000)")
        self.assertEqual(self.ask(file, value="round(n/3,2)")["value"]["total"], 0.33)

    def test_summary_keeps_small_differences(self):
        n = 10**19
        file = self.table(f"n,price,mixed\n{n-2},0.1,2\n{n},0.2,1__2\n{n+2},0.3,3\n")
        out = self.ask(file)["columns"]
        self.assertEqual(out["n"]["stdev"], 2)
        self.assertEqual(out["n"]["total"], 3*n)
        self.assertEqual(out["price"]["total"], 0.6)
        self.assertEqual(out["mixed"]["non_numeric_examples"], ["1__2"])

    def test_quoted_names_and_examples(self):
        token = "ghp_"+"z"*45
        file = self.table("column_0_,Unit Price,notes\n7,3,10\n9,5,"+token+"\n")
        self.assertEqual(self.ask(file, value="column_0_ + `Unit Price`")["value"]["total"], 24)
        for opts in ({},dict(value="notes"),dict(group_by="notes"),dict(where="notes == 'unknown'")):
            out = str(self.ask(file, **opts))
            self.assertNotIn(token[:30], out)
            self.assertIn("[redacted]", out)
        self.assertIn(token, (w.BOX/"t.csv").read_text())
        self.fails("summarize_csv", "[redacted]", file=file, where="notes > 1")

    def test_money_is_exact(self):
        file = self.table('item,price\n'+'a,0.10\n'*30+'b,"$1,234.50"\n')
        self.assertEqual(self.ask(file, value="price")["value"]["total"], 1237.5)

    def test_sql_habits_names_and_wrappers(self):
        file = self.table("Unit Price,Region,class\n2,North,a\n3,South,b\n5,North,b\n")
        self.assertEqual(self.ask(file, where="region = 'North' AND `class` <> 'a'", value="sum(`Unit Price`)")["value"]["total"], 5)
        self.assertEqual(self.ask(file, where="Region IN ('North','South') and not `Unit Price` < 3")["matching_rows"], 2)
        self.assertEqual(self.ask(file, filter="Region == 'South'")["matching_rows"], 1)

    def test_text_numbers_and_dates(self):
        file = self.table("code,qty,day,local\n007,10,2026-01-05,05/01/2026\n7,9,2026-02-01,01/02/2026\n")
        self.assertEqual(self.ask(file, where="code == '007'")["matching_rows"], 1)
        self.assertEqual(self.ask(file, where="qty > '9'")["matching_rows"], 1)
        self.assertEqual(self.ask(file, where="day >= '2026-02-01'")["matching_rows"], 1)
        self.fails("summarize_csv", "do not sort as text", file=file, where="local > '02/01/2026'")

    def test_gaps_and_text_are_reported_not_hidden(self):
        file = self.table("qty,price,who\n1,2,North\n,3,north \n4,n/a,North\n2,5,North\n")
        out = self.ask(file, where="who == 'North'", value="qty*price")
        self.assertEqual((out["value"]["total"], out["skipped_not_numeric"], out["not_numeric_examples"]), (12, 1, ["n/a"]))
        self.assertEqual(sum(out["similar_text_treated_as_different"].values()), 1)
        self.assertEqual(self.ask(file, value="qty*price")["skipped_empty"], 1)
        self.assertIn("'North'", self.ask(file, where="who == 'East'")["note"])

    def test_refusals_explain_themselves(self):
        file = self.table("a,b\n1,x\n")
        for where, text in (("c == 1", "Columns: a, b"), ("__import__('os')", "Unsupported"), ("a.real == 1", "Unsupported"), ("a ==", "Cannot read"),
                            ("b > 1", "Check the column"), ("a", "needs a comparison"), ("[x for x in a] == 1", "Unsupported"), ("a/0 > 1", "divides by zero"),
                            ("a**9999 > 1", "Unsupported")):
            self.fails("summarize_csv", text, file=file, where=where)
        self.fails("summarize_csv", "No column zz", file=file, group_by="zz")

    def test_long_sums_work_or_say_what_to_do(self):
        numbers = list(range(100, 500))
        self.assertEqual(self.ok("calculate", expression="+".join(map(str, numbers)))["result"], sum(numbers))
        self.fails("calculate", "summarize_csv", expression="+".join(["100"]*600))
        # Many short terms nest deeply. They must give an answer or a clear reason, never an internal error.
        error, text = self.call("calculate", expression="+".join("1"*1000))
        self.assertTrue("Split it" in text if error else json.loads(text)["result"] == 1000, text)

    def test_plain_summary_is_unchanged(self):
        out = self.ask(self.table("x,y\n4,\n6,1\n"))
        self.assertEqual((out["rows"], out["columns"]["x"]["mean"], out["columns"]["y"]["missing"]), (2, 5, 1))
        self.assertEqual(set(out), {"rows", "columns"})


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    unittest.main(verbosity=1, defaultTest=["BreakCode", "Csv"])
