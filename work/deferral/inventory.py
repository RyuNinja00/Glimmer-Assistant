"""Exercise all 27 handlers over MCP, with synthetic files and offline network fixtures."""
import asyncio
import json
import logging
from pathlib import Path
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import (ClientSession, SHORT, create_client_server_memory_streams,
                   fixtures, workshop as w)
from registered import descriptions
from candidate import REVISED
import requests
import research_tools


async def exercise(session, mode):
    await session.initialize()
    tools = (await session.list_tools()).tools
    assert {t.name for t in tools} == SHORT.keys() and len(tools) == 27
    if mode != "full":
        expected = REVISED if mode == "revised" else SHORT
        assert all(t.description == expected[t.name] for t in tools)
    done = set()

    async def call(name, **args):
        result = await session.call_tool(name, args)
        assert not result.is_error, (name, result.content[0].text[:400])
        done.add(name)
        return json.loads(result.content[0].text)

    assert "Rates.csv" in str(await call("list_files"))
    with patch.object(logging.getLogger("mcp.server.mcpserver.server"), "disabled", True):
        for missing in ("Inbox/Absent.txt", "../Notes.txt"):
            assert (await session.call_tool("read_file", dict(file=missing))).is_error
    assert "IRIS-901" in str(await call("read_file", file="Inbox/Notes.txt"))
    if mode == "full":
        (w.BOX/"Colors.txt").write_bytes(b"top blue\nbottom blue")
        (w.BOX/"token.json").write_bytes(b"private")
        for name, arguments, marker in [
            ("read_file", dict(file="Inbox/Colrs.txt"), "Colors.txt"),
            ("read_file", dict(file="Inbox/toke.json"), "File unavailable"),
            ("patch_copy", dict(file="Inbox/Colors.txt", old_text="blue", new_text="green"), "lines [1, 2]"),
            ("calculate", dict(expression="2**5000"), "Exponent out of safe range"),
            ("build_cad", dict(kind="plate", parameters=dict(width=47,depth=33,height=4,radius=3,
                          holes=[[0,0,4],[2,0,4]])), "minimum is 5.000 mm"),
        ]:
            result = await session.call_tool(name, arguments)
            assert result.is_error and marker in result.content[0].text, (name, result.content[0].text)
            assert "token.json" not in result.content[0].text
    assert (await call("summarize_csv", file="Inbox/Rates.csv"))["columns"]["grams"]["mean"] == 27
    assert (await call("calculate", expression="17*27"))["result"] == 459
    assert (await call("check_fit", part_mm=[20,30,9], space_mm=[22,32,10],
                       clearance_per_side_mm=.4))["fits"]
    assert (await call("tray_report"))["assembled"]["open_slots"] == 17
    lid = await call("inspect_cad", file="tray_lid")
    assert abs(lid["measurements"]["extents"][2]-5.2) < .001
    plate = await call("build_cad", kind="plate", project="PlateMemory",
                       parameters=dict(width=47,depth=33,height=4,radius=3,holes=[]))
    assert {".step", ".stl"} <= {Path(f).suffix.lower() for f in plate["files"]}
    assert "0.73 mm per side" in str(await call("project_memory", project="Quartz"))
    assert (await call("save_handoff", project="Quartz", summary="Lid fit checked",
                       next_steps=["Measure again"]))["verified"]
    assert "Measure again" in str(await call("find_handoffs", project="Quartz"))
    assert "Measure again" in str(await call("resume_project", project="Quartz"))
    code = await call("stage_code", files={"rate.py":"grams = 17\n"})
    src = code["relative_folder"]+"/rate.py"
    assert "grams = 17" in str(await call("read_file", file=src))
    revised = await call("patch_copy", file=src, old_text="17", new_text="19")
    assert "grams = 19" in str(await call("read_file", file=revised["relative_folder"]+"/rate.py"))
    assert "grams = 17" in str(await call("read_file", file=src))
    folder = w.BOX/"RateDemo"
    folder.mkdir()
    page = '<meta name="viewport" content="width=device-width"><p id="rate">17</p>'
    (folder/"index.html").write_text(page, encoding="utf8")
    assert (await call("project_map", folder="Inbox/RateDemo", query="rate"))["files"][0]["matches"] == 1
    copy = await call("revise_project", folder="Inbox/RateDemo",
                      edits=[dict(file="index.html", old="17", new="19")])
    assert (folder/"index.html").read_text("utf8") == page
    assert (await call("test_page", file=copy["relative_folder"]+"/index.html",
                       interactive=True, steps=[["expect","rate","19"]]))["passed"]
    assert (await call("resume_project", project="RateDemo"))["latest"]["browser_tests"][0]["passed"]
    (w.BOX/"Thread.html").write_text(
        "<title>Fixture discussion</title><main><p>A public project discussion about a lid.</p>"
        "<article class='comment' id='reply'>Choose the smaller frame.</article></main>", encoding="utf8")
    assert "smaller frame" in str(await call("browser_read", saved_file="Inbox/Thread.html"))
    (w.BOX/"Offer.json").write_text(json.dumps(dict(title="Demo plate", url="https://example.com/plate",
                                                   price=19, currency="USD")), encoding="utf8")
    assert (await call("shop_compare", saved_files=["Inbox/Offer.json"]))["offers_count"] == 1
    url = "https://example.com/spec"
    with patch.object(research_tools, "get", return_value=(
            url, "text/plain", b"The plate thickness for the standard fixture is exactly 4 millimeters.")) as fetch:
        research = await call("deep_research", urls=[url], questions=["plate thickness"])
        assert "4 millimeters" in str(research["pages"][0]["evidence"]) and fetch.call_count == 1
    def reply(data):
        return Mock(status_code=200, json=Mock(return_value=data))
    with patch.object(requests.Session, "get", side_effect=[
            reply({"default_branch":"main"}), reply([dict(html_url=url,commit=dict(message="Fixture"))]),
            reply([])]) as get:
        snap = await call("github_snapshot", repository="example/demo")
        assert snap["commits"] == [[url,"Fixture"]] and snap["open"] == [] and get.call_count == 3
    found = await call("search_project", folder="Inbox/RateDemo", query="rate", mode="lexical")
    assert found["results"][0]["file"] == "Inbox/RateDemo/index.html"
    ran = await call("run_project", folder=revised["relative_folder"], commands=["python -c \"import rate; print(rate.grams)\""])
    assert ran["passed"] and "19" in ran["commands"][0]["output"]
    applied = await call("apply_project", folder=copy["relative_folder"], action="apply")
    assert applied["file_count"] == 1 and ">19<" in (folder/"index.html").read_text("utf8")
    assert (await call("apply_project", project="RateDemo", action="undo"))["action"] == "undone"
    assert (folder/"index.html").read_text("utf8") == page
    assert (await call("track_task", project="RateDemo", goal="Ship", steps=["Check"]))["next"].startswith("Step 1")
    import io, zipfile, project_apply
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, "w") as archive:
        archive.writestr("example-demo-1/README.md", "# Demo")
    with patch.object(project_apply, "fetch_archive", return_value=blob.getvalue()):
        assert (await call("import_github", repository="example/demo"))["files"] == 1
    from PIL import Image
    Image.new("RGBA", (1, 1), (0, 0, 0, 0)).save(w.BOX/"Blank.png")
    blank = await call("inspect_image", file="Inbox/Blank.png")
    assert blank["status"] == "blank_placeholder" and blank["pixel_stats"]["is_fully_transparent"]
    assert done == SHORT.keys()
    print("PASS", mode, len(done), "tools and failed reads followed by recovery")
    return tools


async def run(mode):
    backend = w.server._lowlevel_server
    with fixtures(), descriptions(mode), \
         patch.object(research_tools, "raw", side_effect=AssertionError("Unexpected outbound request")), \
         patch.object(requests.Session, "request", side_effect=AssertionError("Unexpected HTTP")):
        async with create_client_server_memory_streams() as (client_io, server_io):
            worker = asyncio.create_task(backend.run(*server_io, backend.create_initialization_options()))
            try:
                async with ClientSession(*client_io, read_timeout_seconds=120) as session:
                    return await exercise(session, mode)
            finally:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    before = w.BOX, w.OUT
    full = asyncio.run(run("full"))
    for variant in ("short", "revised"):
        for a, b in zip(full, asyncio.run(run(variant)), strict=True):
            assert b.model_copy(update={"description":a.description}) == a
    assert full == asyncio.run(w.server.list_tools()) and before == (w.BOX, w.OUT)
