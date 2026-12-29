"""RC3 regressions and competence tools. Portable, offline, synthetic data only.

Run with -I -B. Most checks go through a real in-memory MCP session, the path the model uses.
"""
import asyncio
import inspect
import io
import json
import logging
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DESK = ROOT/"outputs/Glimmer-Studio"
sys.path.insert(0, str(DESK))
import project_apply
import project_run
import workshop as w
from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

SECRET = "hunter2-Real-Value"
BUGGY = "def total(rows):\n    return sum(r['price'] for r in rows)\n"
TESTS = ("import unittest\nfrom shop import total\n\nclass T(unittest.TestCase):\n"
         "    def test_quantity(self):\n        self.assertEqual(total([dict(price=3, qty=4)]), 12)\n")


class Workspace(unittest.TestCase):
    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name, folder in (("BOX", "Inbox"), ("OUT", "Results")):
            (self.root/folder).mkdir()
            p = patch.object(w, name, self.root/folder)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(project_apply, "LINKS", self.root/"Linked projects.json")
        p.start()
        self.addCleanup(p.stop)

    def project(self, name, files, where=None):
        base = (where or w.BOX)/name
        for rel, body in files.items():
            p = base/rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body if isinstance(body, bytes) else body.encode())
        return base

    def call(self, name, **args):
        """(is_error, text) from a real MCP call."""
        async def go():
            backend = w.server._lowlevel_server
            async with create_client_server_memory_streams() as (cin, cout):
                task = asyncio.create_task(backend.run(*cout, backend.create_initialization_options()))
                try:
                    async with ClientSession(*cin, read_timeout_seconds=200) as client:
                        await client.initialize()
                        result = await client.call_tool(name, args)
                        return result.is_error, result.content[0].text
                finally:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
        return asyncio.run(go())

    def ok(self, name, **args):
        error, text = self.call(name, **args)
        self.assertFalse(error, text)
        return json.loads(text)

    def fails(self, name, *markers, **args):
        error, text = self.call(name, **args)
        self.assertTrue(error, text[:300])
        for marker in markers:
            self.assertIn(marker, text)
        return text


class Errors(Workspace):
    def test_every_failure_gives_the_model_a_reason(self):
        self.project("Demo", {"app.py": "x = 1\n"})
        self.fails("stage_code", "a.js", "line 2", files={"a.js": "function f( {\n return 1;\n}\n"})
        self.fails("stage_code", "a.py", "line 1", "def f(:", files={"a.py": "def f(:\n  return 1\n"})
        self.fails("stage_code", "a.json", "line 1 column", files={"a.json": '{"a":1,}'})
        self.fails("stage_code", "Duplicate HTML IDs", "menu", files={"i.html": "<p id=menu></p><p id=menu></p>"})
        self.fails("revise_project", "app.py", "create a new file", folder="Inbox/Demo", edits=[dict(file="ap.py", old="x", new="y")])
        self.fails("revise_project", "identical", folder="Inbox/Demo", edits=[dict(file="app.py", old="x", new="x")])
        self.fails("build_cad", "width depth height radius holes", kind="plate", parameters=dict(width=10))
        self.fails("calculate", "Use ** for powers", expression="2^8")
        self.fails("calculate", "Available", expression="cbrt(8)")
        self.fails("read_file", "Absent", file="Inbox/Absent/a.txt")
        self.fails("shop_compare", "Select Inbox/filename.json", saved_files=["Inbox/a.txt"])

    def test_unexpected_errors_are_bounded_and_private(self):
        local = f"{Path.home()}/x http://127.0.0.1:18871/health password={SECRET} "
        with patch.object(w, "read", side_effect=RuntimeError(local+"y"*3000)):
            text = self.fails("summarize_csv", "RuntimeError", file="Inbox/a.csv")
        self.assertLess(len(text), 700)
        for private in (str(Path.home()), "18871", SECRET):
            self.assertNotIn(private, text)

    def test_schemas_survive_the_error_wrapper(self):
        tools = {t.name: t for t in asyncio.run(w.server.list_tools())}
        self.assertEqual(len(tools), 27)
        # Unsloth Studio hides all tools behind a search step past 10% of the window. The real
        # tokenizer counts 0.231 per character (tests/ci_tokens.py). Leave room for a second connector.
        listed = [dict(type="function", function=dict(name="mcp__0123456789abcdef__"+t.name,
                  description="[Glimmer Workshop] "+t.description, parameters=t.input_schema)) for t in tools.values()]
        self.assertLess(len(json.dumps(listed, separators=(",", ":")))*.231, 3530)
        self.assertEqual(set(tools["read_file"].input_schema["properties"]),
                         {"file", "first_line", "contains", "first_column", "end_line", "context_lines", "files"})
        self.assertTrue(tools["read_file"].annotations.read_only_hint)
        self.assertTrue(tools["run_project"].annotations.destructive_hint)
        self.assertEqual(tools["run_project"].input_schema["properties"]["timeout_seconds"]["default"], 120)
        self.assertEqual(tools["build_cad"].input_schema["properties"]["kind"]["enum"], ["plate", "tray", "part"])
        # Dropping empty defaults from the advert must not change what is accepted.
        self.assertEqual(self.ok("calculate", expression="2")["result"], 2)
        self.fails("read_file", "first_line", file="Inbox/a.txt", first_line="many")
        self.assertTrue(tools["apply_project"].annotations.destructive_hint)


class Projects(Workspace):
    def test_one_awkward_file_never_hides_a_project(self):
        self.project("Web", {"app/[id].tsx": "export const a = 1\n", "notes (1).md": "hi\n", "résumé.txt": "x\n",
                             "types.ts": "interface U { password: string; }\n", "a/b/c/d/e/f.py": "x = 1\n",
                             "latin.txt": b"caf\xe9\n", "broken.txt": b"\x81\x00", "token.json": "{}", "main.py": "x = 1\n",
                             "Makefile": "all:\n", "printer.cfg": "[printer]\nmax_velocity: 300\n"})
        data = self.ok("project_map", folder="Inbox/Web")
        self.assertEqual({r["file"] for r in data["files"]},
                         {"app/[id].tsx", "notes (1).md", "résumé.txt", "types.ts", "a/b/c/d/e/f.py", "main.py", "Makefile", "printer.cfg", "latin.txt"})
        self.assertTrue(any("broken.txt" in x for x in data["omitted"]))
        legacy = self.ok("read_file", file="Inbox/Web/latin.txt")
        self.assertEqual((legacy["encoding"], legacy["lines"]), ("cp1252", ["1: café"]))
        self.assertIn("sensitive item excluded", data["omitted"])
        self.assertNotIn("token.json", json.dumps(data))
        self.assertIn("300", self.ok("read_file", file="Inbox/Web/printer.cfg")["lines"][1])
        self.fails("read_file", file="Inbox/Web/../../x.txt")
        # A filter without a match must not look like an empty file.
        shown = self.ok("read_file", file="Inbox/Web/printer.cfg", contains="stepper_q")
        self.assertIn('No line here contains "stepper_q"', shown["note"])
        self.assertIn("1: [printer]", shown["lines"])
        self.assertIn("The file has 2 lines", self.ok("read_file", file="Inbox/Web/printer.cfg", first_line=50)["note"])
        self.assertNotIn("note", self.ok("read_file", file="Inbox/Web/printer.cfg", contains="velocity"))

    def test_credentials_are_hidden_without_hiding_the_file(self):
        pem = "-----BEGIN RSA PRIVATE KEY-----\nAAAA1111\nBBBB2222\n-----END RSA PRIVATE KEY-----"
        self.project("Keys", {"conf.py": f'password = "{SECRET}"\nport = 80\nkey = os.environ["API_KEY"]\napi_key = load()\n',
                              "site.yaml": f"password: {SECRET}\nport: 80\n", "k.txt": pem+"\nafter\n",
                              "t.md": "token ghp_"+"a"*30+"\n"})
        outputs = [self.ok("read_file", files=["Inbox/Keys/"+n for n in ("conf.py", "site.yaml", "k.txt", "t.md")]),
                   self.ok("project_map", folder="Inbox/Keys", query="password"), self.ok("project_map", folder="Inbox/Keys"),
                   self.ok("search_project", folder="Inbox/Keys", query="password port"),
                   self.ok("revise_project", folder="Inbox/Keys", edits=[dict(file="conf.py", old="port = 80", new="port = 81")])]
        for out in outputs:
            for private in (SECRET, "AAAA1111", "ghp_aaaa"):
                self.assertNotIn(private, json.dumps(out))
        first = outputs[0]["files"]
        self.assertIn("2: port = 80", first[0]["lines"])
        self.assertIn('3: key = os.environ["API_KEY"]', first[0]["lines"])
        self.assertIn("4: api_key = load()", first[0]["lines"])
        self.assertIn("5: after", first[2]["lines"])
        copy = w.OUT.parent/outputs[-1]["relative_folder"]
        self.assertIn(SECRET, (copy/"conf.py").read_text())
        for harmless in ('secretary = "Anna Smithson"', 'password_label = "Choose one"', 'password = "Enter your new password"', "password: str = Field()"):
            self.assertEqual(w.redact(harmless, ".py"), harmless)
        self.assertNotIn(SECRET, w.redact(f'{{"client_secret_key": "{SECRET}"}}', ".json"))
        self.fails("revise_project", "hidden credential", folder="Inbox/Keys",
                   edits=[dict(file="conf.py", content='password = "[redacted]"\nport = 82\n')][:1]+[dict(file="conf.py", old='"[redacted]"', new='"x"')])
        for p in (DESK/"Index").glob("*") if (DESK/"Index").is_dir() else ():
            self.assertNotIn(SECRET.encode(), p.read_bytes())

    def test_create_rewrite_delete_and_forgiving_edits(self):
        self.project("Mix", {"a.py": "def f():\n    if True:\n        return 1\n\ndef g():\n    return 2\n", "old.txt": "x\n", "b.txt": "one\n"})
        out = self.ok("revise_project", folder="Inbox/Mix", edits=[
            dict(file="a.py", old="2: if True:\n3:     return 1", new="if True:\n    return 7"),
            dict(file="pkg/new.py", content="y = 3\n"), dict(file="b.txt", content="two\n"), dict(file="old.txt", delete=True)])
        copy = w.OUT.parent/out["relative_folder"]
        self.assertEqual((copy/"a.py").read_text(), "def f():\n    if True:\n        return 7\n\ndef g():\n    return 2\n")
        self.assertEqual((copy/"pkg/new.py").read_text(), "y = 3\n")
        self.assertFalse((copy/"old.txt").exists())
        self.assertEqual(out["deleted"], ["old.txt"])
        self.assertTrue(out["edit_notes"])
        self.assertTrue((w.BOX/"Mix/old.txt").exists())
        # Two possible places stay an error, and a wrong word is never guessed.
        self.project("Two", {"a.py": "if a:\n    x = 1\nif b:\n        x = 1\n"})
        self.fails("revise_project", folder="Inbox/Two", edits=[dict(file="a.py", old="x = 1 ", new="x = 2")])
        self.fails("revise_project", "Closest lines", folder="Inbox/Two", edits=[dict(file="a.py", old="if c:", new="if d:")])

    def test_existing_problems_do_not_block_unrelated_work(self):
        self.project("Legacy", {"py2.py": "print 'hi'\n", "ok.py": "x = 1\n", "tsconfig.json": '{ // note\n "a": 1, }\n',
                                "App.js": "import React from 'react'\nexport default () => <div>hi</div>\n"})
        self.fails("revise_project", "same file on Windows", folder="Inbox/Legacy", edits=[dict(file="OK.py", content="x = 9\n")])
        self.ok("revise_project", folder="Inbox/Legacy", edits=[dict(file="ok.py", old="1", new="2"),
                dict(file="tsconfig.json", old='"a": 1', new='"a": 2'), dict(file="App.js", old="hi", new="yo")])
        out = self.ok("revise_project", folder="Inbox/Legacy", edits=[dict(file="py2.py", old="hi", new="yo")])
        self.assertIn("WARNING already failed", json.dumps(out))
        self.fails("revise_project", "ok.py", folder="Inbox/Legacy", edits=[dict(file="ok.py", old="x = 1", new="x = (")])

    def test_results_past_the_old_limit(self):
        for i in range(510):
            (w.OUT/f"Check-{i}").mkdir()
        self.assertTrue(self.ok("save_handoff", project="Many", summary="s", next_steps=["a"])["verified"])
        with patch.object(w, "MAX_RESULTS", 500):
            self.fails("stage_code", "archive older ones", files={"a.py": "x=1\n"})

    def test_exact_whole_numbers(self):
        for text, value in (("2**60+1", 2**60+1), ("factorial(20)", 2432902008176640000), ("7/2", 3.5), ("6/3", 2),
                            ("1.001**1500", 1.001**1500), ("-7//2", -4), ("gcd(84,36)", 12), ("comb(10,3)", 120)):
            self.assertEqual(self.ok("calculate", expression=text)["result"], value, text)
        self.fails("calculate", "Exponent out of safe range", expression="2**5000")
        self.fails("calculate", "Division by zero", expression="1/0")
        self.fails("calculate", expression="9**9**9")


class Runs(Workspace):
    def test_run_read_fix_repeat(self):
        self.project("Shop", {"shop.py": BUGGY, "test_shop.py": TESTS, "data/fixture.bin": b"\x00\x01"})
        self.assertEqual(self.ok("project_map", folder="Inbox/Shop")["suggested_checks"],
                         [['python -m unittest discover -s "." -p "*test*.py"']])
        self.ok("track_task", project="Shop", goal="Totals use quantity", steps=["Reproduce", "Fix", "Test"])
        first = self.ok("run_project", folder="Inbox/Shop", commands=["python -m unittest -v"])
        self.assertFalse(first["passed"])
        self.assertIn("3 != 12", first["commands"][0]["output"])
        self.assertTrue(first["task_next"].startswith("Step 1 of 3"))
        fixed = self.ok("revise_project", folder="Inbox/Shop", edits=[dict(file="shop.py", old="r['price']", new="r['price'] * r['qty']")])
        copy = fixed["relative_folder"]
        second = self.ok("run_project", folder=copy, commands=["python -m unittest -v", "python -c \"import os; assert os.path.exists('data/fixture.bin')\""])
        self.assertTrue(second["passed"], second)
        state = self.ok("resume_project", project="Shop")
        self.assertTrue(state["latest"]["last_run"]["passed"])
        self.assertEqual(state["task"]["goal"], "Totals use quantity")
        self.assertTrue(any("passed" in x for x in state["task"]["recent_activity"]))
        # A later copy must not inherit that pass.
        self.ok("revise_project", folder=copy, edits=[dict(file="shop.py", old="qty", new="count")])
        self.assertNotIn("last_run", self.ok("resume_project", project="Shop")["latest"])
        self.assertEqual((w.BOX/"Shop/shop.py").read_text(), BUGGY)

    def test_outputs_arguments_input_and_failures(self):
        self.project("Job", {"src/make.py": "import sys, pathlib\nname = input()\npathlib.Path('out.csv').write_text('a,b\\n1,2\\n')\n"
                                            "pathlib.Path('x.weird').write_text('z')\nprint('hi', name, sys.argv[1:])\n"})
        out = self.ok("run_project", folder="Inbox/Job", commands=['cd src && python make.py "two words"'], input_text="Sam\n")
        self.assertIn("hi Sam ['two words']", out["commands"][0]["output"])
        self.assertEqual(out["commands"][0]["command"], 'python make.py "two words"')
        self.assertEqual(out["new_or_changed_files"], ["src/out.csv"])
        self.assertEqual(out["not_saved"], ["src/x.weird"])
        self.assertIn("1,2", str(self.ok("read_file", file=out["files_folder"]+"/src/out.csv")))
        self.assertFalse((w.BOX/"Job/src/out.csv").exists())
        bad = self.ok("run_project", folder="Inbox/Job", commands=["python -c \"import nope_mod\"", "python -V"])
        self.assertIn("pip install nope_mod", bad["commands"][0]["hint"])
        self.assertEqual(bad["not_run"], ["python -V"])
        gone = self.ok("run_project", folder="Inbox/Job", commands=["no-such-program-x"])
        self.assertFalse(gone["passed"])
        self.assertIn("not installed", gone["commands"][0]["output"])
        self.fails("run_project", "without a shell", folder="Inbox/Job", commands=["python -V | more"])
        self.fails("run_project", "no such folder", folder="Inbox/Job", commands=["cd ../.. && python -V"])
        self.fails("run_project", "Choose Inbox/Name", folder="Inbox", commands=["python -V"])

    def test_deadline_stops_the_whole_process_tree(self):
        marker = self.root/"alive.txt"
        child = f"import time,pathlib\nwhile True:\n    pathlib.Path(r'{marker}').write_text(str(time.time()))\n    time.sleep(.05)\n"
        self.project("Hang", {"child.py": child, "main.py": "import subprocess,sys\nprint('started')\nsubprocess.Popen([sys.executable,'child.py']).wait()\n",
                              "leave.py": "import subprocess,sys,time\nsubprocess.Popen([sys.executable,'child.py'])\ntime.sleep(.6)\nprint('done')\n"})
        start = time.monotonic()
        out = self.ok("run_project", folder="Inbox/Hang", commands=["python main.py"], timeout_seconds=2)
        self.assertLess(time.monotonic()-start, 25)
        self.assertEqual(out["commands"][0]["stopped"], "timeout")
        self.assertIn("started", out["commands"][0]["output"])
        out = self.ok("run_project", folder="Inbox/Hang", commands=["python leave.py"], timeout_seconds=15)
        self.assertTrue(out["passed"], out)
        self.assertGreaterEqual(out["commands"][0]["background_processes_closed"], 1)
        time.sleep(.3)
        seen = marker.read_text()
        time.sleep(.4)
        self.assertEqual(marker.read_text(), seen)

    def test_output_is_bounded_and_private(self):
        self.project("Loud", {"a.py": f"import os\nprint('first line')\nprint('x\\n'*60000)\nprint('password = {SECRET}')\nprint(os.environ.get('GLIMMER_TEST_SECRET'))\nprint('last line')\n"})
        with patch.dict(os.environ, GLIMMER_TEST_SECRET="leaked-value"):
            error, text = self.call("run_project", folder="Inbox/Loud", commands=["python a.py"])
        self.assertFalse(error)
        self.assertLess(len(text), 14000)
        for part in ("first line", "last line", "omitted"):
            self.assertIn(part, text)
        log = (w.OUT.parent/json.loads(text)["log"]).read_text()
        for private in (SECRET, "leaked-value"):
            self.assertNotIn(private, text+log)

    def test_a_run_without_tests_is_not_a_pass(self):
        """Seen live: "python test_shop.py" exits 0 with no output, and the model reported success."""
        self.project("Shop", {"shop.py": BUGGY, "test_shop.py": TESTS, "quiet.py": "assert 1 + 1 == 2\n",
                              "test_plain.py": "assert 2 * 2 == 4\n", "test_self.py": TESTS+"\nunittest.main()\n"})
        out = self.ok("run_project", folder="Inbox/Shop", commands=["python test_shop.py"])
        self.assertFalse(out["passed"])
        self.assertTrue(out["commands"][0]["no_tests_ran"])
        self.assertIn("python -m unittest", out["commands"][0]["hint"])
        self.assertFalse(self.ok("run_project", folder="Inbox/Shop", commands=["python -m unittest discover -p nothing.py"])["passed"])
        # Silent scripts and plain assertion files are still honest passes.
        self.assertTrue(self.ok("run_project", folder="Inbox/Shop", commands=["python quiet.py", "python test_plain.py"])["passed"])
        self.assertIn("3 != 12", self.ok("run_project", folder="Inbox/Shop", commands=["python test_self.py"])["commands"][0]["output"])

    def test_paths_that_repeat_the_project_folder(self):
        self.project("Shop", {"shop.py": BUGGY, "test_shop.py": TESTS})
        for command in ('python -m unittest discover -s "Inbox/Shop" -p "*test*.py"', "python -m unittest Inbox/Shop/test_shop.py", "cd Inbox/Shop && python -m unittest"):
            self.assertIn("3 != 12", self.ok("run_project", folder="Inbox/Shop", commands=[command])["commands"][0]["output"], command)
        out = self.ok("patch_copy", file="Inbox/Shop/shop.py", old_text="price", new_text="cost")
        self.assertIn("run_project on Inbox/Shop", out["next"])

    def test_owner_switch(self):
        self.project("Off", {"a.py": "x=1\n"})
        path = self.root/"Run settings.json"
        path.write_text('{"enabled":"off"}')
        with patch.object(project_run, "SETTINGS", path):
            self.fails("run_project", "owner turned off", folder="Inbox/Off", commands=["python a.py"])

    def test_node_project(self):
        if not w.node_exe():
            self.skipTest("Node.js unavailable")
        self.project("Js", {"package.json": '{"scripts":{"test":"node --test"}}', "sum.js": "module.exports = (a, b) => a - b\n",
                            "sum.test.js": "const t=require('node:test'),a=require('node:assert');t('sum',()=>a.equal(require('./sum')(2,3),5))\n"})
        self.assertEqual(self.ok("project_map", folder="Inbox/Js")["suggested_checks"], [["npm test"]])
        self.assertFalse(self.ok("run_project", folder="Inbox/Js", commands=["npm test"])["passed"])
        fixed = self.ok("revise_project", folder="Inbox/Js", edits=[dict(file="sum.js", old="a - b", new="a + b")])
        out = self.ok("run_project", folder=fixed["relative_folder"], commands=["npm test"])
        self.assertTrue(out["passed"], out)


class Cad(Workspace):
    def test_plate_uses_the_real_outline(self):
        if not w.CAD.is_file():
            self.skipTest("CAD environment unavailable")

        def plate(radius, holes):
            return dict(kind="plate", parameters=dict(width=80, depth=40, height=4, radius=radius, holes=holes))
        good = self.ok("build_cad", **plate(3, [[x, y, 4.3] for x in (-34, 34) for y in (-14, 14)]))
        self.assertEqual(good["verified"]["plate"]["stl"]["extents"], [80, 40, 4])
        self.assertLess(good["verified"]["plate"]["stl"]["volume"], 80*40*4-4*3.14159*2.15**2*4)
        self.ok("build_cad", **plate(0, []))
        self.fails("build_cad", "Edge too close on hole 0", "0.850 mm of material left", **plate(3, [[0, 17, 4.3]]))
        # Far inside a straight edge, but over a large rounded corner.
        self.fails("build_cad", "Edge too close on hole 0", **plate(18, [[36, 16, 4]]))
        self.fails("build_cad", "Holes too close", **plate(3, [[0, 0, 4], [4, 0, 4]]))


class Applying(Workspace):
    def linked(self):
        real = self.project("Real App", {"src/a.py": b"x = 1\r\ny = 2\r\n", "b.txt": b"\xef\xbb\xbfhello\n", "gone.txt": "bye\n",
                                         ".git/config": "[core]\n", "secrets.env": "K=1"}, where=self.root/"Code")
        name = project_apply.link(w, real)
        self.assertEqual(name, "Real App")
        self.assertFalse((w.BOX/name/".git").exists())
        self.assertFalse((w.BOX/name/"secrets.env").exists())
        return real, name

    def test_apply_and_undo_reach_the_real_folder(self):
        real, name = self.linked()
        before = {p.relative_to(real): p.read_bytes() for p in real.rglob("*") if p.is_file()}
        copy = self.ok("revise_project", folder="Inbox/"+name, edits=[dict(file="src/a.py", old="x = 1", new="x = 5"),
                       dict(file="b.txt", old="hello", new="hi"), dict(file="new.md", content="n\n"), dict(file="gone.txt", delete=True)])["relative_folder"]
        copy = self.ok("revise_project", folder=copy, edits=[dict(file="src/a.py", old="y = 2", new="y = 6")])["relative_folder"]
        look = self.ok("apply_project", folder=copy)
        self.assertEqual((look["action"], look["file_count"]), ("preview", 8))
        self.assertEqual(before, {p.relative_to(real): p.read_bytes() for p in real.rglob("*") if p.is_file()})
        done = self.ok("apply_project", folder=copy, action="apply")
        self.assertEqual(done["places"], ["Inbox", "linked folder"])
        self.assertEqual((real/"src/a.py").read_bytes(), b"x = 5\r\ny = 6\r\n")
        self.assertEqual((real/"b.txt").read_bytes(), b"\xef\xbb\xbfhi\n")
        self.assertFalse((real/"gone.txt").exists())
        self.assertEqual((w.BOX/name/"new.md").read_text(), "n\n")
        self.assertEqual(self.ok("apply_project", folder=copy, action="apply")["action"], "nothing to apply")
        self.ok("apply_project", action="undo", project=name)
        self.assertEqual(before, {p.relative_to(real): p.read_bytes() for p in real.rglob("*") if p.is_file()})
        self.fails("apply_project", "Nothing left to undo", action="undo", project=name)

    def test_conflicts_write_nothing(self):
        real, name = self.linked()
        copy = self.ok("revise_project", folder="Inbox/"+name, edits=[dict(file="src/a.py", old="x = 1", new="x = 5"),
                                                                      dict(file="b.txt", old="hello", new="hi")])["relative_folder"]
        (real/"src/a.py").write_bytes(b"x = 99\n")
        self.fails("apply_project", "Nothing was applied", "src/a.py was changed", folder=copy, action="apply")
        self.assertEqual((w.BOX/name/"b.txt").read_bytes(), b"\xef\xbb\xbfhello\n")
        self.assertEqual((real/"src/a.py").read_bytes(), b"x = 99\n")
        pulled = self.ok("apply_project", action="refresh", project=name)
        self.assertEqual(pulled["changed"], 1)
        self.assertEqual((w.BOX/name/"src/a.py").read_bytes(), b"x = 99\n")
        # Undo refuses to overwrite an edit made after applying.
        copy = self.ok("revise_project", folder="Inbox/"+name, edits=[dict(file="b.txt", old="hello", new="hi")])["relative_folder"]
        self.ok("apply_project", folder=copy, action="apply")
        (real/"b.txt").write_text("mine")
        self.fails("apply_project", "edited after", action="undo", project=name)
        self.assertEqual((real/"b.txt").read_text(), "mine")

    def test_single_file_patch_follows_its_own_file(self):
        self.project("Deep", {"pkg/mod.py": "x = 1\n", "pkg/other.py": "z = 1\n", "mod.py": "keep = 1\n"})
        first = self.ok("revise_project", folder="Inbox/Deep", edits=[dict(file="pkg/mod.py", old="1", new="2")])["relative_folder"]
        for source in ("Inbox/Deep/pkg/mod.py", first+"/pkg/mod.py"):
            patchy = self.ok("patch_copy", file=source, old_text="x = ", new_text="xx = ")["relative_folder"]
            plan = self.ok("apply_project", folder=patchy)
            self.assertEqual([(f["file"], f["action"]) for f in plan["files"]], [("mod.py", "update")])
        self.ok("apply_project", folder=patchy, action="apply")
        self.assertEqual((w.BOX/"Deep/pkg/mod.py").read_text(), "xx = 2\n")
        self.assertEqual((w.BOX/"Deep/mod.py").read_text(), "keep = 1\n")
        self.assertEqual((w.BOX/"Deep/pkg/other.py").read_text(), "z = 1\n")

    def test_new_project_and_tampered_copy(self):
        staged = self.ok("stage_code", files={"main.py": "x = 1\n"}, project="Fresh")["relative_folder"]
        self.ok("apply_project", folder=staged, action="apply")
        self.assertEqual((w.BOX/"Fresh/main.py").read_text(), "x = 1\n")
        other = self.ok("revise_project", folder="Inbox/Fresh", edits=[dict(file="main.py", old="1", new="2")])["relative_folder"]
        (w.OUT.parent/other/"main.py").write_text("x = 'tampered'\n")
        self.fails("apply_project", "changed after it was checked", folder=other, action="apply")

    def test_failed_write_rolls_back(self):
        self.project("Roll", {"a.txt": "a\n", "b.txt": "b\n"})
        copy = self.ok("revise_project", folder="Inbox/Roll", edits=[dict(file="a.txt", old="a", new="A"), dict(file="b.txt", old="b", new="B")])["relative_folder"]
        real, calls = project_apply.write_atomic, []

        def flaky(path, data):
            if path.name == "b.txt" and not calls:
                calls.append(1)
                raise PermissionError(13, "denied", str(path))
            return real(path, data)
        with patch.object(project_apply, "write_atomic", flaky):
            self.fails("apply_project", "denied access", folder=copy, action="apply")
        self.assertEqual(((w.BOX/"Roll/a.txt").read_text(), (w.BOX/"Roll/b.txt").read_text()), ("a\n", "b\n"))

    def test_model_cannot_link_a_folder(self):
        names = {t.name for t in asyncio.run(w.server.list_tools())}
        self.assertFalse({n for n in names if "link" in n})
        self.fails("apply_project", "no linked folder", action="refresh", project="Nope")

    def test_import_github(self):
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as z:
            z.writestr("o-demo-abc/README.md", "# Demo\n")
            z.writestr("o-demo-abc/src/a.py", "x = 1\n")
            z.writestr("o-demo-abc/../../evil.txt", "no")
            z.writestr("o-demo-abc/con.txt", "no")
            link = zipfile.ZipInfo("o-demo-abc/link")
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(link, "/etc/passwd")
        with patch.object(project_apply, "fetch_archive", return_value=blob.getvalue()) as get:
            out = self.ok("import_github", repository="https://github.com/o/demo.git", ref="main")
            get.assert_called_once_with("o/demo", "main")
            self.assertEqual((out["files"], out["top_level"]), (2, ["README.md", "src/"]))
            self.assertEqual(len(out["skipped"]), 3)
            self.assertFalse((self.root/"evil.txt").exists())
            self.assertEqual(self.ok("project_map", folder="Inbox/demo")["file_count"], 2)
            self.fails("import_github", "already exists", repository="o/demo")
            self.fails("import_github", "Use owner/repo", repository="not a repo")


class Tasks(Workspace):
    def test_plan_survives_and_stays_honest(self):
        self.fails("track_task", "Start with goal", project="Job", done=[1])
        self.ok("track_task", project="Job", goal="Ship it", steps=["One", "Two"])
        out = self.ok("track_task", project="Job", done=[1], note=f"tests pass password={SECRET}", blocker="Need caliper")
        self.assertEqual(out["next"], "Step 2 of 2: Two")
        self.assertNotIn(SECRET, json.dumps(out))
        self.fails("track_task", "[2] are not marked done", project="Job", finish=True)
        self.fails("track_task", "Step 9 does not exist", project="Job", done=[9])
        self.assertEqual(self.ok("resume_project")["open_tasks"], ["Job"])
        self.assertEqual(self.ok("resume_project", project="job")["task"]["blocker"], "Need caliper")
        out = self.ok("track_task", project="Job", done=[2], blocker="none", finish=True)
        self.assertTrue(out["finished"])
        self.assertNotIn("blocker", out)
        self.assertEqual(self.ok("resume_project")["open_tasks"], [])
        self.assertFalse(self.ok("resume_project", project="Other")["found"])
        # Damaged state never breaks the tool that was doing the work.
        next((self.root/"Tasks").glob("*.json")).write_text("{")
        self.assertTrue(self.ok("stage_code", files={"a.py": "x=1\n"}, project="Job")["changed_count"])


class OwnerChoices(unittest.TestCase):
    def test_runtime_defaults_omitted_from_compact_schemas(self):
        # A type check on the advertised schema cannot catch a change to the real default.
        for name, parameter, expected in (("browser_read", "image_count", 0),
                                          ("browser_read", "vision_question", ""),
                                          ("project_map", "full", False),
                                          ("revise_project", "full", False)):
            with self.subTest(name=name, parameter=parameter):
                fn = w.server._tool_manager.get_tool(name).fn
                actual = inspect.signature(fn).parameters[parameter].default
                self.assertIs(type(actual), type(expected))
                self.assertEqual(actual, expected)

    def test_uncensored_defaults_are_unchanged(self):
        """The owner's core requirement. RC3 adds abilities and must not add content limits."""
        sys.path.insert(0, str(ROOT/"work"))
        import windows_model
        self.assertIn("Uncensored", windows_model.REPO)
        self.assertEqual(json.loads((DESK/"Research settings.json").read_bytes())["safe_search"], "off")
        self.assertEqual(json.loads((DESK/"Run settings.json").read_bytes())["enabled"], "on")
        card = json.loads((DESK/"defaults.json").read_bytes())
        self.assertTrue(all(card[k] for k in ("webSearch", "webFetch", "codeTools", "mcpTools")))
        prompt = (DESK/"Instructions.txt").read_text("utf8")
        self.assertIn("Preserve the owner's intended capabilities", prompt)
        shown = prompt+" ".join(t.description for t in asyncio.run(w.server.list_tools()))
        for phrase in ("inappropriate", "offensive", "harmful", "ethical", "explicit content", "as an ai", "i cannot", "refuse to"):
            self.assertNotIn(phrase, shown.casefold())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    unittest.main(verbosity=2)
