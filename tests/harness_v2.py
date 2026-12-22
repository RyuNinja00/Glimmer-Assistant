"""Offline unit tests for Harness v2 bug fixes and agent-harness upgrades.

Runs with standard Python 3.11+ (no Windows or mcp runtime required by stubbing MCPServer).
"""
from pathlib import Path
from types import ModuleType, SimpleNamespace
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"


def load_workshop_with_stub():
    """Import workshop.py even in environments without the mcp package installed."""
    if "mcp" not in sys.modules:
        mcp_mod = ModuleType("mcp")
        server_mod = ModuleType("mcp.server")
        mcpserver_mod = ModuleType("mcp.server.mcpserver")
        types_mod = ModuleType("mcp.types")

        class StubServer:
            def __init__(self, name, **kw):
                self.name = name
                self.tools = {}

            def tool(self, **kw):
                def dec(fn):
                    self.tools[kw.get("name") or fn.__name__] = fn
                    return fn
                return dec

        class StubAnnotations:
            def __init__(self, **kw):
                self.__dict__.update(kw)

        mcpserver_mod.MCPServer = StubServer
        exceptions = ModuleType("mcp.server.mcpserver.exceptions")
        exceptions.ToolError = type("ToolError", (Exception,), {})
        sys.modules[exceptions.__name__] = exceptions
        types_mod.ToolAnnotations = StubAnnotations
        sys.modules["mcp"] = mcp_mod
        sys.modules["mcp.server"] = server_mod
        sys.modules["mcp.server.mcpserver"] = mcpserver_mod
        sys.modules["mcp.types"] = types_mod

    sys.path.insert(0, str(STUDIO))
    import workshop as w
    import research_tools as r

    # Cross-platform shims when running offline tests on Linux / Python < 3.13
    import os, shutil
    if not hasattr(Path, "is_junction"):
        Path.is_junction = lambda self: False
    if not hasattr(os.path, "isreserved"):
        os.path.isreserved = lambda name: False
    if not w.NODE.is_file() and shutil.which("node"):
        w.NODE = Path(shutil.which("node"))
        os.environ.setdefault("SystemRoot", "")
    return w, r


def run_tests():
    w, r = load_workshop_with_stub()

    # 1. Sensitive filename regex fix
    for bad in ("token.json", "tokens.txt", "app.env", "passwords.txt", "credentials.json", "private-key.pem", "id_rsa"):
        try:
            w.clean(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected sensitive filename to be rejected: {bad}")
    for ok in ("Secret Santa.txt", "tokenizer.py", "secretary.py", "NSFW.md", "env_config.py"):
        assert w.clean(ok) == ok

    # 2. RFC 9309 robots.txt wildcard matching
    r.ROBOTS.clear()
    from unittest.mock import patch
    import time

    def fake_robots(url, deadline, limit=r.LIMIT, asset_types=()):
        return (200, "text/plain", b"User-agent: *\nDisallow: /search?q=*\nDisallow: /item[1]$\n", "")

    with patch.object(r, "raw", side_effect=fake_robots), patch.object(r, "pace"):
        # Should block exact ?q= match
        try:
            r.allowed("https://example.com/search?q=foo", time.monotonic() + 5)
        except r.AccessError as e:
            assert e.status == "robots_denied"
        else:
            raise AssertionError("Expected /search?q=foo to be disallowed")
        # Should NOT block /searchXq=foo (? is literal, not fnmatch wildcard)
        r.allowed("https://example.com/searchXq=foo", time.monotonic() + 5)
        # Should block literal /item[1]
        try:
            r.allowed("https://example.com/item[1]", time.monotonic() + 5)
        except r.AccessError as e:
            assert e.status == "robots_denied"
        else:
            raise AssertionError("Expected /item[1] to be disallowed")
        # Should NOT block /item[1]/extra ($ anchored)
        r.allowed("https://example.com/item[1]/extra", time.monotonic() + 5)

    # 3. Workshop filesystem tests: self-healing errors, targeted reads, multi-term map, cross-file checks, resume
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        w.BOX = root / "Inbox"
        w.OUT = root / "Results"
        w.BOX.mkdir()
        w.OUT.mkdir()

        demo = w.BOX / "DemoApp"
        demo.mkdir()
        (demo / "index.html").write_text(
            '<!doctype html><title>Demo</title><link rel="stylesheet" href="missing.css">'
            '<p id="total">0</p><script src="app.js"></script>',
            encoding="utf8",
        )
        (demo / "app.js").write_text(
            "const rate = 17;\n"
            "const label = 'Parcel';\n"
            "function render() {\n"
            "  document.getElementById('total').textContent = rate;\n"
            "  document.getElementById('ghost_id').textContent = label;\n"
            "}\n",
            encoding="utf8",
        )
        (demo / "calc.py").write_text(
            "\n".join(f"line_{i} = {i}" for i in range(1, 41)) + "\nfrom .missing_mod import x\n",
            encoding="utf8",
        )

        # 3a. locate() closest-filename suggestion
        try:
            w.read_file("Inbox/DemoApp/indxe.html")
        except ValueError as e:
            assert "Did you mean: index.html" in str(e), str(e)
        else:
            raise AssertionError("Expected missing file error with suggestion")

        # 3b. Targeted end_line and context_lines in read_file()
        sliced = json.loads(w.read_file("Inbox/DemoApp/calc.py", first_line=10, end_line=15))
        assert len(sliced["lines"]) == 6 and sliced["lines"][0].startswith("10: ") and sliced["next"] is None, sliced

        ctx = json.loads(w.read_file("Inbox/DemoApp/calc.py", contains="line_20", context_lines=2))
        assert [ln.split(":")[0] for ln in ctx["lines"]] == ["18", "19", "20", "21", "22"], ctx

        # 3c. Multi-term OR query in project_map()
        mapped = json.loads(w.project_map("Inbox/DemoApp", any_of=["rate","missing_mod"]))
        hit_files = {row["file"] for row in mapped["files"] if row["matches"] > 0}
        assert hit_files == {"app.js", "calc.py"}, hit_files

        # 3d. Self-healing edit_hint on 0 matches and >1 matches
        try:
            w.revise_project("Inbox/DemoApp", [{"file": "app.js", "old": "const rate = 99;", "new": "const rate = 19;"}])
        except ValueError as e:
            assert "Closest lines:" in str(e) and "const rate = 17;" in str(e), str(e)
        else:
            raise AssertionError("Expected closest-line hint")

        try:
            w.revise_project("Inbox/DemoApp", [{"file": "calc.py", "old": "line_", "new": "row_"}])
        except ValueError as e:
            assert "occurrences" in str(e) and "at lines" in str(e), str(e)
        else:
            raise AssertionError("Expected duplicate-occurrence line numbers hint")

        # 3e. Backslash folder prefix + cross-file static warnings + compact diff_preview ahead of files
        revised = json.loads(
            w.revise_project(
                "Inbox\\DemoApp",
                [{"file": "Inbox/DemoApp/app.js", "old": "const rate = 17;", "new": "const rate = 19;"}],
            )
        )
        assert revised["changed"] == ["app.js"]
        assert revised["unchanged_count"] == 2
        assert "-const rate = 17;" in revised["diff_preview"] and "+const rate = 19;" in revised["diff_preview"]
        warns = " | ".join(revised.get("warnings", []))
        assert "missing.css" in warns, warns
        assert "#ghost_id" in warns, warns
        assert ".missing_mod" in warns, warns
        # Key ordering: changed_details and diff_preview must appear before full files manifest
        keys = list(revised.keys())
        assert keys.index("changed_details") < keys.index("files")
        assert keys.index("diff_preview") < keys.index("files")

        # 3f. resume_project() surfaces last_next_steps and last_blockers
        w.save_handoff(
            "DemoApp",
            "Updated rate to 19.",
            next_steps=["Run browser checks", "Deploy copy"],
            decisions=["Use rate 19"],
            blockers=["Missing CSS asset"],
        )
        resumed = json.loads(w.resume_project("DemoApp"))
        assert resumed["last_next_steps"] == ["Run browser checks", "Deploy copy"], resumed
        assert resumed["last_blockers"] == ["Missing CSS asset"], resumed

        # 3g. shop_compare comparison_summary sorting and missing_costs flags
        sample_offers = {
            "checked_utc": "2026-12-21T00:00:00+00:00",
            "searches": [],
            "leads": [],
            "pages": [
                {
                    "status": "listing",
                    "offers": [
                        r.offer("Item B", "https://example.com/b", "25.00", "USD", shipping="5.00"),
                        r.offer("Item A", "https://example.com/a", "19.00", "USD"),
                    ],
                }
            ],
        }
        published = json.loads(r.publish(w, sample_offers, shopping=True))
        summary = published["comparison_summary"]
        assert len(summary) == 2
        assert summary[1]["title"] == "Item A" and "shipping" in summary[1]["missing_costs"]
        assert summary[0]["title"] == "Item B" and summary[0]["before_tax"] == "30.00"

        # 4. Pass 2 upgrades: calculate(), summarize_csv(), resume_project('') inbox_projects, project_memory recall
        assert abs(json.loads(w.calculate("hypot(3, 4) + round(1.234, 2)"))["result"] - 6.23) < 1e-9
        assert json.loads(w.calculate("17 // 5 + 17 % 5"))["result"] == 5
        assert abs(json.loads(w.calculate("degrees(radians(45))"))["result"] - 45) < 1e-9
        assert json.loads(w.calculate("min(9, 3, 7) + max(1, 4, 2)"))["result"] == 7
        try:
            w.calculate("2 ** 5000")
        except ValueError:
            pass
        else:
            raise AssertionError("Expected safe_pow to reject huge exponent")

        (w.BOX / "metrics.csv").write_text(
            "temp,status,notes\n10,ok,10\n20,ok,20\n30,warn,N/A\n",
            encoding="utf8",
        )
        csv_rep = json.loads(w.summarize_csv("Inbox/metrics.csv"))
        assert csv_rep["columns"]["temp"]["total"] == 60.0 and csv_rep["columns"]["temp"]["stdev"] == 10.0
        assert csv_rep["columns"]["status"]["unique"] == 2 and csv_rep["columns"]["status"]["top_values"][0] == ["ok", 2]
        assert csv_rep["columns"]["notes"]["non_numeric_examples"] == ["N/A"]

        listed = json.loads(w.resume_project(""))
        assert "DemoApp" in listed["inbox_projects"], listed

        w.project_memory("DemoApp", "remember", "lid_gap", "0.35 mm")
        # Normalized key lookup (space vs underscore)
        recalled = json.loads(w.project_memory("DemoApp", "recall", key="lid gap"))
        assert recalled["notes"][0]["value"] == "0.35 mm", recalled
        # Stem/prefix query matching ('gaps' -> 'lid_gap')
        stem_hit = json.loads(w.project_memory("DemoApp", "recall", query="what are the lid gaps?"))
        assert stem_hit["notes"][0]["key"] == "lid_gap", stem_hit
        # Missing key surfaces available_keys
        miss = json.loads(w.project_memory("DemoApp", "recall", key="nonexistent"))
        assert miss["notes"] == [] and "lid_gap" in miss["available_keys"], miss

    print("PASS all Harness v2 bug fixes and agent-harness upgrade tests")


if __name__ == "__main__":
    run_tests()
