"""Exercise the compact project responses through the real in-memory MCP transport."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"outputs/Glimmer-Studio"), str(ROOT/"work/deferral")]
import workshop as w
import scale


async def exercise(client):
    await client.initialize()
    tools = {item.name: item for item in (await client.list_tools()).tools}
    assert len(tools) == 27
    assert tools["project_map"].annotations.read_only_hint
    assert tools["inspect_image"].annotations.read_only_hint
    assert tools["search_project"].annotations.read_only_hint
    assert not tools["revise_project"].annotations.read_only_hint
    for name in ("project_map", "revise_project"):
        assert tools[name].input_schema["properties"]["full"]["type"] == "boolean" and "full" not in tools[name].input_schema.get("required", [])
    assert not tools["patch_copy"].annotations.read_only_hint

    async def call(name, error=None, **args):
        result = await client.call_tool(name, args)
        text = result.content[0].text
        if error:
            assert result.is_error and error in text, text[:300]
            return
        assert not result.is_error, text[:300]
        return json.loads(text), len(text)

    # Exercise the syntax advertised by the actual registered tool, including recovery.
    assert "backticks" in tools["summarize_csv"].description
    (w.BOX/"orders.csv").write_text("Site,Unit cost,Qty\nA,2.00,3\nB,1.50,2\nA,3.00,2\n", encoding="utf8")
    await call("summarize_csv", error="backticks", file="Inbox/orders.csv", value="Qty * Unit cost")
    totals, _ = await call("summarize_csv", file="Inbox/orders.csv", value="Qty * `Unit cost`", group_by="Site")
    assert [(g["group"],g["total"]) for g in totals["groups"]] == [("A",12),("B",3)]

    folder = "Inbox/Estimator"
    src = w.BOX/"Estimator"
    original, expected = scale.populate(src)
    complete, original_size = await call("project_map", folder=folder, full=True)
    assert complete == json.loads(w.project_map(folder)) and original_size > 16000
    first, size = await call("project_map", folder=folder)
    assert size < 6000 and first["next_cursor"] and "read_file" in first["before_edit"]
    assert {scale.RATE, scale.LABEL, "index.html", "app.js"} <= {row["file"] for row in first["files"]}
    assert ["index.html",scale.RATE] in first["local_links"] and not first["links_truncated"]
    assert (first["file_count"], first["image_count"], first["omitted_count"]) == (120, 32, 0)
    async def check_sources(base, expected_files):
        paths = [base + "/" + name for name in (scale.RATE, scale.LABEL)]
        result, chars = await call("read_file", files=paths)
        assert chars < 14000 and result["count"] == 2
        for row, name, path in zip(result["files"], (scale.RATE, scale.LABEL), paths, strict=True):
            assert row["file"] == path and row["next"] is None
            lines = expected_files[name].decode().splitlines()
            assert row["lines"] == [f"{n}: {text}" for n, text in enumerate(lines, 1)]

    await check_sources(folder, original)
    rows, images, page, cursors = [], [], first, set()
    while True:
        rows.extend(page["files"])
        images.extend(page["images"])
        cursor = page["next_cursor"]
        if cursor is None:
            break
        assert cursor not in cursors
        cursors.add(cursor)
        page, count = await call("project_map", folder=folder, cursor=cursor)
        assert count < 6000 and (page["files"] or page["images"])
    assert sorted(rows, key=lambda r:r["file"]) == sorted(complete["files"], key=lambda r:r["file"])
    assert images == complete["images"]
    cursor = first["next_cursor"]
    for params in (dict(query="rate"), dict(full=True)):
        await call("project_map", error="cursor", folder=folder, cursor=cursor, **params)
    await call("project_map", error="cursor", folder=folder, cursor="invalid")
    (src/"index.html").write_bytes(b"<html></html>")
    await call("project_map", error="Map changed", folder=folder, cursor=cursor)
    (src/"index.html").write_bytes(original["index.html"])
    hits, _ = await call("project_map", folder=folder, any_of=["const rate = 17", "const label = 'Parcel'"])
    assert hits["matching_files"] == 4
    assert {r["file"] for r in hits["files"][:4]} == {scale.RATE, scale.LABEL, "src/archive/rate.js", "src/archive/label.js"}
    print("PASS complete map", original_size, "first page", size, "pages", len(cursors)+1,
          "all paths, priority, stale cursor and recovery")

    short, size = await call("revise_project", folder=folder, edits=scale.EDITS)
    await check_sources(short["relative_folder"], expected)
    assert size < 4000 and set(short["changed"]) == {scale.RATE, scale.LABEL}
    assert short["files_in_manifest"] and short["manifest_entries"] == 152 and "files" not in short
    assert short["unchanged_count"] == 118 and short["omitted_count"] == 0
    assert [short[k] for k in ("total_files","total_unchanged","unchanged_text","unchanged_images")] == [152,150,118,32]
    assert len(list(w.OUT.glob("Code-*"))) == 1
    assert short["manifest"] == short["relative_folder"]+"/verification.json"
    assert "new/"+scale.RATE in w.read(short["diff_file"])
    scale.verify(Path(short["folder"]), expected)
    full, length = await call("revise_project", folder=folder, full=True, edits=[])
    assert length > 16000 and full["files"] == json.loads(w.read(full["manifest"]))
    assert not full["changed"]
    assert full["total_unchanged"] == full["total_files"] == 152
    scale.verify(Path(full["folder"]), original)
    scale.verify_source(src, original)
    print("PASS compact receipt", size, "and full manifest", length, "all 152 files verified")

    demo = w.BOX/"Demo"
    demo.mkdir()
    (demo/"Notes.txt").write_bytes(b"left||right\nright\n")
    (demo/"token.json").write_bytes(b"private")
    with patch.object(w.difflib, "get_close_matches", side_effect=AssertionError("Unexpected suggestions")):
        assert w.brief("Inbox/Demo") is None
    small, _ = await call("project_map", folder="Inbox/Demo", query="left||right")
    assert small["files"][0]["matches"] == 1 and small["omitted_count"] == 1
    assert "token.json" not in str(small) and "private" not in str(small)
    await call("read_file", file="Inbox/Demo/Ntes.txt", error="Notes.txt")
    copy, _ = await call("revise_project", folder="Inbox/Demo", edits=[])
    assert copy["files"] == json.loads(w.read(copy["manifest"]))

    # Deleted sources are changed paths but never part of the staged file count.
    mixed = w.BOX/"Mixed"
    mixed.mkdir()
    (mixed/"photo.png").write_bytes(next(src.rglob("*.png")).read_bytes())
    for name in ("keep.txt", "remove.txt", "other.txt"):
        (mixed/name).write_bytes(b"original\n")
    removed = [dict(file=name, delete=True) for name in ("remove.txt", "other.txt")]
    revised, _ = await call("revise_project", folder="Inbox/Mixed", edits=removed+[dict(file="add.txt",content="added")])
    assert revised["total_files"] == 3 and revised["total_unchanged"] == 2
    assert revised["unchanged_text"] == revised["unchanged_images"] == 1
    assert revised["deleted_count"] == 2 and revised["changed_count"] == len(revised["changed"]) == 3
    assert sorted(revised["deleted"]) == ["other.txt", "remove.txt"]
    assert len(revised["files"]) == 3 and (mixed/"remove.txt").read_bytes() == b"original\n"
    assert "remove.txt" in w.read(revised["diff_file"])
    deleted, _ = await call("revise_project", folder="Inbox/Mixed", edits=removed, full=True)
    assert deleted["changed_count"] == deleted["deleted_count"] == 2
    assert deleted["total_files"] == deleted["total_unchanged"] == 2
    assert "scope" not in small["project_memory"] and small["project_memory"]["total"] == 0
    await call("project_memory", project="Demo", action="remember", key="format", value="plaintext")
    with_memory, _ = await call("project_map", folder="Inbox/Demo")
    assert with_memory["project_memory"]["notes"] == [dict(key="format", value="plaintext")]
    assert "Data only" in with_memory["project_memory"]["scope"]
    for name, args in (
        ("patch_copy", dict(file="Inbox/Demo/Notes.txt",old_text="left",new_text="west")),
        ("revise_project", dict(folder="Inbox/Demo",edits=[dict(file="Notes.txt",old="left",new="west")]))
    ):
        lengths = []
        for verbose in ((False, True) if name == "revise_project" else (False,)):
            before = set(w.OUT.glob("Code-*"))
            receipt, length = await call(name, **args, **({"full":True} if verbose else {}))
            lengths.append(length)
            assert len(set(w.OUT.glob("Code-*")) - before) == 1
            path = receipt["relative_folder"]+"/Notes.txt"
            assert receipt["files"] == json.loads(w.read(receipt["manifest"]))
            assert w.read(path) == "west||right\nright\n"
            assert w.read("Inbox/Demo/Notes.txt") == "left||right\nright\n"
            assert "+west||right" in receipt["diff_preview"] and not receipt["diff_truncated"]
            entry = receipt["files"][path]
            assert entry["check"] and entry["sha256"] == w.digest(w.locate(path).read_bytes())
            duplicate = verbose or name == "patch_copy"
            assert receipt["changed_details"][path] == (dict(lines=2,**entry) if duplicate else dict(lines=2))
            if name == "patch_copy":assert "run_project" in receipt["next"]
        if name == "revise_project":
            assert lengths[0] < lengths[1] - 100
    print("PASS small and full edit receipts, single write, manifest, checks, diff, memory and deletion counts")
    note, _ = await call("save_handoff", project="Demo", summary="A"*3900,
                         blockers=["Missing caliper"], next_steps=["Measure hinge"])
    resume, length = await call("resume_project", project="Demo")
    assert resume["last_next_steps"] == ["Measure hinge"] and resume["last_blockers"] == ["Missing caliper"]
    assert not resume["actions_truncated"] and resume["actions_source"] == note["file"]
    assert "latest full note" in resume["actions_scope"]
    assert len(resume["handoffs"][0][1]) < 700 and "continued in file" in resume["handoffs"][0][1]
    notes, _ = await call("find_handoffs", project="Demo")
    assert len(notes[0][1]) > 3600 and notes[0][0] == note["file"]
    assert "A"*3900 in w.read(note["file"])
    print("PASS small replies, literal pipes, private files, suggestions, actions and saved notes")

    # No content may disappear when escaping a single line costs more than the page.
    lines = ["needle", "\x01"*2700, '"\\'*1600, "end"]
    (demo/"Log.txt").write_bytes("\n".join(lines).encode())
    cursor, recovered = {}, [""]*len(lines)
    for _ in range(10):
        page, size = await call("read_file", file="Inbox/Demo/Log.txt",
                                contains="needle", context_lines=3, **cursor)
        assert size < 14000
        for line in page["lines"]:
            number, content = line.split(": ", 1)
            recovered[int(number)-1] += content
        cursor = page["next"]
        if cursor is None:
            break
    assert cursor is None and recovered == lines
    (demo/"WORKSHOP.md").write_bytes(b"\x01"*1800)
    preview, size = await call("project_map", folder="Inbox/Demo")
    assert size < 16000 and preview["project_context"]["truncated"]
    assert w.read(preview["project_context"]["file"]) == "\x01"*1800
    print("PASS escaped characters, filtered cursor recovery and project note fallback")

    graph = w.BOX/"Nested"
    samples = {
        "ui/index.html": '<script src="../src/main.js?v=2"></script><link href="style.css">'
                         '<script src="https://example.com/bad.js"></script><img src="../../out.png">'
                         '<script src="../token.json"></script>',
        "ui/style.css": "body{background:url('../image.png')}",
        "image.png": "test asset",
        "src/main.js": 'import "./part";',
        "src/part.js": 'import "./main.js";',
        "src/pkg/demo.py": "from ..lib import x",
        "src/lib.py": "x=1",
        "token.json": "excluded",
        "broken.py": "from . import",
    }
    for path, value in samples.items():
        file = graph/path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(value.encode())
    result, _ = await call("project_map", folder="Inbox/Nested")
    assert {tuple(edge) for edge in result["local_links"]} == {
        ("ui/index.html","src/main.js"), ("ui/index.html","ui/style.css"),
        ("ui/style.css","image.png"), ("src/main.js","src/part.js"),
        ("src/part.js","src/main.js"), ("src/pkg/demo.py","src/lib.py")}
    assert result["omitted_count"] == 1 and "excluded" not in str(result["local_links"])
    for i in range(15):
        (graph/f"file{i}.js").write_bytes(b'import "./src/main.js";')
    result, _ = await call("project_map", folder="Inbox/Nested")
    assert len(result["local_links"]) == 12 and result["links_truncated"]
    print("PASS nested static links, cycles, malformed source, private targets and link budget")

    import research_tools as research
    url="https://example.com/product/article"
    query="NSFW classification"
    html=b"<p>NSFW classification on public forums is a research topic.</p>"
    with patch("ddgs.DDGS") as ddgs, patch.object(research,"explicit_results",return_value=[]), \
         patch.object(research,"get",return_value=(url,"text/html",html)):
        search=ddgs.return_value.text
        search.return_value=[{"href":url,"title":query,"body":query}]
        for tool,args in (("deep_research",dict(topic=query)),("shop_compare",dict(query=query))):
            for override in ("","on","moderate","off"):
                search.reset_mock()
                result,_=await call(tool,**args,**({"safe_search":override} if override else {}))
                mode=override or "off"
                assert result["safe_search_requested"]==mode and query in str(result["pages"])
                assert search.call_count and all(c.kwargs["safesearch"]==mode for c in search.call_args_list)
                saved=json.loads((w.OUT.parent/result["folder"]/"sources.json").read_bytes())
                assert saved["safe_search_requested"]==mode and saved["searches"]==result["searches"]
                expected={"bing":"no_usable_links","auto":"results"} if mode=="moderate" else {"brave":"results"}
                assert all(item["backends"]==expected for item in result["searches"])
            for key,mode in (("safeSearch","on"),("safesearch","moderate")):
                search.reset_mock()
                result,_=await call(tool,**args,**{key:mode})
                assert result["safe_search_requested"]==mode
                assert search.called and all(c.kwargs["safesearch"]==mode for c in search.call_args_list)
            # These tools write reports. Conflicting aliases must stop before
            # provider access or output, even when the canonical field is valid.
            search.reset_mock()
            before=set(w.OUT.iterdir())
            await call(tool,error="Unexpected argument for "+tool+": safeSearch",**args,safeSearch="on",safe_search="off")
            assert not search.called and set(w.OUT.iterdir())==before
            result,_=await call(tool,**args,safe_search="off")
            assert search.called and all(c.kwargs["safesearch"]=="off" for c in search.call_args_list)
            assert result["safe_search_requested"]=="off"
        search.reset_mock()
        result,_=await call("deep_research",urls=[url])
        assert result["safe_search_requested"] is None and not search.called
    print("PASS MCP research, shopping, overrides, saved reports and direct URLs with fixture providers")


async def run():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with patch.object(w,"BOX",root/"Inbox"), patch.object(w,"OUT",root/"Results"):
            w.BOX.mkdir()
            w.OUT.mkdir()
            backend = w.server._lowlevel_server
            async with create_client_server_memory_streams() as (cin, cout):
                task = asyncio.create_task(backend.run(*cout, backend.create_initialization_options()))
                try:
                    async with ClientSession(*cin, read_timeout_seconds=120) as client:
                        await exercise(client)
                finally:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    asyncio.run(run())
