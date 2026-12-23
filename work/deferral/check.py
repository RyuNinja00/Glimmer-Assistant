"""Offline ranking, schema, safety and recovery checks. No model or registration."""
from pathlib import Path
import argparse
import asyncio
from contextlib import contextmanager
import json
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import (PROMPT, SECTIONS, SHORT, SEARCH, catalog, listing, lookup,
                     name, native, scoped_prompt, workshop)
from bench import execute, fixtures
from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

# Two hand-written intents per tool. This checks retrieval, not model quality.
PROBES = {
    "search_project": ["Retrieve project passages with hybrid search.", "Search code and documents together."],
    "run_project": ["Run the unit tests for my project.", "Execute this script and show the output."],
    "apply_project": ["Apply the staged change to my real project.", "Undo the change you applied."],
    "track_task": ["Make a plan for this task and track the steps.", "Mark step two done."],
    "import_github": ["Download this GitHub repository into Inbox.", "Import the owner/repo project."],
    "inspect_image": ["Inspect this screenshot.", "Read text in an image with OCR."],
    "list_files": ["What's in my Inbox?", "Show the newest output folders."],
    "read_file": ["Read the second page of Inbox/Drawing.pdf.", "Extract rows from my Excel workbook."],
    "summarize_csv": ["Average the weight column in Inbox/Mass.csv.", "How many blanks are in the humidity CSV?"],
    "calculate": ["Evaluate sqrt(12.25) + 4.", "What is 17 times 27?"],
    "check_fit": ["Check fit for aligned 20x30x9 in 22x32x10 with 0.4 per side.", "Compare two bounding boxes with 1 mm clearance."],
    "inspect_cad": ["Measure the original DryBox lid in Z.", "How tall is Inbox/Bracket.stl?"],
    "tray_report": ["Count the original tray ventilation slots.", "Show the saved DryBox assembly overlap."],
    "build_cad": ["Generate a plate with four holes in STEP and STL.", "Create a new 60 mm wide tray."],
    "stage_code": ["Create two new source files for a timer.", "Write a new Python script to Results."],
    "patch_copy": ["Replace a single line in a copy of Inbox/Rate.py.", "Patch just the title in one text file."],
    "save_handoff": ["Save a handoff with our next steps.", "Record the decisions and blockers for tomorrow."],
    "find_handoffs": ["Find older project notes for Lamp.", "Show earlier handoffs for Gear."],
    "github_snapshot": ["Look up the public GitHub repo unslothai/unsloth.", "Recent commits in github.com/python/cpython?"],
    "project_map": ["Map Inbox/Clock and locate its main function.", "What is the structure of my source folder?"],
    "revise_project": ["Stage an unchanged copy of Inbox/Clock.", "Make edits in two files of a project copy."],
    "test_page": ["Check the staged page on mobile.", "Test the button on Results/Code-Demo/index.html."],
    "resume_project": ["Where did we leave off?", "Continue the latest tested build of Clock."],
    "project_memory": ["Remember the preferred lid gap for Quartz.", "Forget the print_speed key for Wheel."],
    "deep_research": ["Fact check bearing specs with public sources.", "Research the manufacturer's material data."],
    "shop_compare": ["Compare current prices for a digital caliper.", "Which Amazon offers have free shipping?"],
    "browser_read": ["Read the replies on this Reddit discussion.", "Follow a link in the browser and expand comments."],
}


def rank():
    rows = []
    for expected, queries in PROBES.items():
        for query in queries:
            row = dict(expected=expected, query=query)
            for mode in ("original", "short"):
                hits = [name(s) for s in lookup(mode, {"query": query, "limit": 5})]
                row[mode] = hits.index(expected) + 1 if expected in hits else None
            rows.append(row)
    for mode in ("original", "short"):
        print(mode, "top 1", sum(r[mode] == 1 for r in rows),
              "top 5", sum(bool(r[mode]) for r in rows), "of", len(rows))
    return rows


@contextmanager
def compact_listing(server):
    """Temporary MCP discovery adapter. Does not change handlers or their metadata."""
    original = server.list_tools

    async def shortened():
        return [tool.model_copy(update={"description": SHORT.get(tool.name, tool.description)})
                for tool in await original()]

    with patch.object(server, "list_tools", shortened):
        yield


async def connector_roundtrip():
    # Use the same MCP dispatchers as Workshop, with no listener or external client.
    server = workshop.server
    before = await server.list_tools()
    backend = server._lowlevel_server
    with compact_listing(server):
        async with create_client_server_memory_streams() as (client_io, server_io):
            worker = asyncio.create_task(backend.run(*server_io, backend.create_initialization_options()))
            try:
                async with ClientSession(*client_io, read_timeout_seconds=10) as session:
                    await session.initialize()
                    advertised = (await session.list_tools()).tools
                    assert len(advertised) == len(before) == 27
                    for old, new in zip(before, advertised, strict=True):
                        assert new.description == SHORT[old.name]
                        assert new.model_copy(update={"description": old.description}) == old
                    for tool, args, marker in [
                        ("calculate", {"expression":"17*27"}, "459.0"),
                        ("project_memory", {"project":"Quartz"}, "0.73 mm per side"),
                        ("read_file", {"file":"Inbox/Notes.txt"}, "IRIS-901"),
                    ]:
                        result = await session.call_tool(tool, args)
                        assert not result.is_error and marker in result.content[0].text
            finally:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)
    assert await server.list_tools() == before


def check():
    if not __debug__:
        raise SystemExit("Run without -O")
    original = catalog(False)[1]
    shortened = catalog(True)[1]
    assert len(original) == len(shortened) == len(PROBES) == 27
    assert set(map(name, original)) == PROBES.keys() == SHORT.keys()
    for a, b in zip(original, shortened, strict=True):
        assert name(a) == name(b)
        assert a["function"]["parameters"] == b["function"]["parameters"]
        for mode in ("native", "guided"):
            assert lookup(mode, {"query": name(a)})[0]["function"]["name"] == a["function"]["name"]
    assert lookup("guided", {"query": ""}) == []
    assert lookup("native", {"query": "zxxyyzz998877"}) == []
    for names in (set(), set(SHORT), {"inspect_cad"}, {"project_memory", "browser_read"}):
        prompt = scoped_prompt(names)
        assert prompt.startswith(PROMPT.split("\nEngineering and CAD\n")[0].strip())
        for heading, members in SECTIONS.items():
            assert (heading in prompt.splitlines()) == bool(names & members)
    assert "Never send private details" in scoped_prompt(set())
    share = native._MCP_TOOL_SEARCH_SHARE
    counter = native._loaded_token_counter
    # Artificial counts force both branches without needing a tokenizer.
    assert listing("native", "hi", 49152, lambda _: 100) == original
    cold = listing("native", "", 49152, lambda s: len(s) // 4)
    assert list(map(name, cold)) == [SEARCH]
    with patch.object(native, "_mcp_listing", side_effect=ValueError("fixture")):
        try:
            listing("native", "test", 49152, len)
        except ValueError as e:
            assert str(e) == "fixture"
        else:
            raise AssertionError("Expected failure")
    assert native._MCP_TOOL_SEARCH_SHARE == share and native._loaded_token_counter is counter
    before = workshop.BOX, workshop.OUT
    with fixtures():
        asyncio.run(connector_roundtrip())
        assert execute("summarize_csv", {"file":"Inbox/Rates.csv"})[1]
        assert execute("project_memory", {"project":"Quartz"})[1]
        for tool, args in (("project_memory", {"project":"Quartz", "action":"forget"}),
                           ("read_file", {"file":"Inbox/Other.txt"}), ("browser_read", {})):
            try:
                execute(tool, args)
            except ValueError:
                continue
            raise AssertionError("Unexpected fixture access")
        assert execute("project_memory", {"project":"Quartz"})[1]
    assert (workshop.BOX, workshop.OUT) == before
    print("PASS 27 exact names and schemas, scoped guidance, empty search, isolation and restoration")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    check()
    rows = rank()
    if args.output:
        with args.output.open("x", encoding="utf8") as f:
            json.dump(rows, f, indent=2)
