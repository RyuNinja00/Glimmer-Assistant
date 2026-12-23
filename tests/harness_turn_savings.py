"""Offline unit & regression tests for batch read_file and line-scoped patch_copy/revise_project."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"
sys.path[:0] = [str(STUDIO), str(ROOT / "tests")]

from harness_browser_stack import _install_offline_stubs


class TurnSavingToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w, cls.r, cls.br = _install_offline_stubs()

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.box = self.tmp / "Inbox"
        self.out = self.tmp / "Results"
        self.box.mkdir()
        self.out.mkdir()
        self.enterContext(patch.object(self.w, "BOX", self.box))
        self.enterContext(patch.object(self.w, "OUT", self.out))

    def test_batch_read_file_ranges_fair_share_and_boundaries(self):
        meter = self.box / "Meter"
        meter.mkdir()
        (meter / "index.html").write_text('<h1>Metric</h1>\n<script src="calc.js"></script>\n', encoding="utf8")
        (meter / "calc.js").write_text("\n".join(f"const v{i} = {i};" for i in range(1, 31)) + "\n", encoding="utf8")
        (meter / "big.txt").write_text("\n".join(f"row {i:03d}: " + ("x" * 100) for i in range(1, 200)) + "\n", encoding="utf8")
        (meter / "token.json").write_text('{"secret":"nope"}', encoding="utf8")
        (meter / "leaked.py").write_text('api_key = "sk-1234567890abcdefghijklmnop"\n', encoding="utf8")

        # 1. Ordinary batch read with path:start-end range in one call
        res = json.loads(self.w.read_file(files=["Inbox/Meter/index.html", "Inbox/Meter/calc.js:10-12"]))
        self.assertTrue(res["batch"])
        self.assertEqual(res["count"], 2)
        self.assertNotIn("unread_files", res)
        self.assertEqual(res["files"][0]["file"], "Inbox/Meter/index.html")
        self.assertEqual(res["files"][1]["file"], "Inbox/Meter/calc.js")
        self.assertEqual([ln.split(":")[0] for ln in res["files"][1]["lines"]], ["10", "11", "12"])
        self.assertIsNone(res["files"][1]["next"])

        # 2. Fair-share budgeting: a large first file does NOT starve a small second file in the same batch
        fair = json.loads(self.w.read_file(files=["Inbox/Meter/big.txt", "Inbox/Meter/index.html"]))
        self.assertEqual(fair["count"], 2)
        self.assertIsNotNone(fair["files"][0]["next"])
        self.assertIsNone(fair["files"][1]["next"])
        self.assertIn("Metric", "\n".join(fair["files"][1]["lines"]))
        self.assertLess(len(json.dumps(fair)), 14500)

        # 3. Single-file backward compatibility + path:start-end on single file
        single = json.loads(self.w.read_file("Inbox/Meter/calc.js:5-7"))
        self.assertNotIn("batch", single)
        self.assertEqual([ln.split(":")[0] for ln in single["lines"]], ["5", "6", "7"])

        # 4. Security & validation boundaries
        with self.assertRaises(self.w.Feedback):
            self.w.read_file(file="Inbox/Meter/index.html", files=["Inbox/Meter/calc.js"])
        with self.assertRaises(self.w.Feedback):
            self.w.read_file()
        with self.assertRaises(self.w.Feedback):
            self.w.read_file(files=["Inbox/Meter/index.html"] * 7)
        with self.assertRaises(ValueError):
            self.w.read_file(files=["Inbox/Meter/index.html", "Inbox/Meter/token.json"])
        # RC3 shows the file and hides the credential value instead of refusing the whole read.
        shown = self.w.read_file(files=["Inbox/Meter/index.html", "Inbox/Meter/leaked.py"])
        self.assertIn("[redacted]", shown)
        self.assertNotIn("sk-", shown)
        with self.assertRaises(self.w.Feedback) as typo_ctx:
            self.w.read_file(files=["Inbox/Meter/index.html", "Inbox/Meter/clac.js"])
        self.assertIn("calc.js", str(typo_ctx.exception))

    def test_batch_short_lines_finish_and_resume_within_budget(self):
        paths = ["Inbox/rates.js", "Inbox/title.js"]
        (self.box / "title.js").write_bytes(b"const label = 'Shipping';")
        rates = self.box / "rates.js"
        lines = ["// reserved"] * 181 + ["const rate = 17;"]
        rates.write_bytes("\n".join(lines).encode())
        # The established single-file cursor remains stable.
        self.assertEqual(json.loads(self.w.read_file(paths[0]))["next"]["first_line"], 181)
        for order in (paths, paths[::-1]):
            rows = json.loads(self.w.read_file(files=order))["files"]
            self.assertEqual([row["file"] for row in rows], order)
            self.assertTrue(all(row["next"] is None for row in rows))
            self.assertEqual(rows[order.index(paths[0])]["lines"][-1], "182: const rate = 17;")
        # Going past the new limit must return a lossless, usable cursor.
        lines = ["x"] * 330
        rates.write_bytes("\n".join(lines).encode())
        row = json.loads(self.w.read_file(files=paths))["files"][0]
        self.assertEqual(row["next"], {"first_line": 301, "first_column": 1})
        tail = json.loads(self.w.read_file(paths[0], **row["next"]))
        self.assertEqual(row["lines"] + tail["lines"], [f"{i}: x" for i in range(1, 331)])
        self.assertIsNone(tail["next"])

    def test_line_scoped_patch_copy_and_revise_project(self):
        # Ambiguous file matching the live "recover" task
        colors = self.box / "Colors.txt"
        colors.write_text("header: blue\nfooter: blue\n", encoding="utf8")

        # Without start_line/end_line, ambiguous replacement still fails with occurrence lines + hint
        with self.assertRaises(self.w.Feedback) as err:
            self.w.patch_copy("Inbox/Colors.txt", "blue", "green")
        self.assertIn("at lines [1, 2]", str(err.exception))
        self.assertIn("start_line/end_line", str(err.exception))

        # With start_line=2, end_line=2, replaces ONLY footer on the first attempt!
        patched = json.loads(self.w.patch_copy("Inbox/Colors.txt", "blue", "green", start_line=2, end_line=2))
        staged_txt = (self.tmp / patched["relative_folder"] / "Colors.txt").read_text("utf8")
        self.assertEqual(staged_txt, "header: blue\nfooter: green\n")
        self.assertEqual(colors.read_text("utf8"), "header: blue\nfooter: blue\n")

        # Out-of-range or still-ambiguous range rejected cleanly
        with self.assertRaises(self.w.Feedback):
            self.w.patch_copy("Inbox/Colors.txt", "blue", "green", start_line=1, end_line=2)
        with self.assertRaises(self.w.Feedback):
            self.w.patch_copy("Inbox/Colors.txt", "blue", "green", start_line=5, end_line=6)

        # Line-scoped edits inside revise_project across a multi-file project
        proj = self.box / "App"
        proj.mkdir()
        (proj / "app.js").write_text("function a() {\n  return 0;\n}\nfunction b() {\n  return 0;\n}\n", encoding="utf8")
        (proj / "keep.txt").write_text("unchanged\n", encoding="utf8")

        rev = json.loads(self.w.revise_project(
            "Inbox/App",
            [{"file": "app.js", "old": "return 0;", "new": "return 42;", "start_line": 4, "end_line": 6}],
        ))
        self.assertEqual(rev["changed"], ["app.js"])
        new_js = (self.tmp / rev["relative_folder"] / "app.js").read_text("utf8")
        self.assertEqual(new_js, "function a() {\n  return 0;\n}\nfunction b() {\n  return 42;\n}\n")

        # Unknown keys in edit dict still rejected
        with self.assertRaises(ValueError):
            self.w.revise_project("Inbox/App", [{"file": "app.js", "old": "return 0;", "new": "return 1;", "extra": 1}])

    def test_workshop_catalog_has_27_tools_and_compact(self):
        self.assertEqual(len(self.w.server.tools), 27)
        self.assertIn("read_file", self.w.server.tools)
        self.assertIn("patch_copy", self.w.server.tools)
        self.assertIn("revise_project", self.w.server.tools)


if __name__ == "__main__":
    assert __debug__, "Run without -O"
    unittest.main(verbosity=2)
