"""Exercise the real Workshop MCP server with Windows Chromium and cad-env.

No installed assistant, network connection, model or permanent project required.
"""
import asyncio
import hashlib
import json
import logging
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams
from PIL import Image, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outputs/Glimmer-Studio"))
import workshop as w


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_image(path, size):
    with Image.open(path) as image:
        image.load()
        assert image.format == "PNG" and image.size == size
        assert max(ImageStat.Stat(image.convert("RGB")).stddev) > 10, "Blank or low contrast image"


async def exercise(client, root):
    await client.initialize()
    assert len((await client.list_tools()).tools) == 23

    async def call(name, **kwargs):
        result = await client.call_tool(name, kwargs)
        assert not result.is_error, result.content[0].text
        return json.loads(result.content[0].text)

    html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Relay test</title>
    <style>body{font:22px sans-serif;color:#124064;background:#f3f6fa;padding:20px}
    main{padding:20px;background:white;border-top:6px solid #317687}
    button{display:block;margin-top:16px;padding:10px}</style></head>
    <body><main><h1>Relay</h1>Juniper 408<br><output id="status">Waiting</output>
    <button id="run">Run check</button></main>
    <script>document.getElementById("run").onclick=()=>{
    document.getElementById("status").textContent="Connected"}</script></body></html>"""
    stage = await call("stage_code", files={"index.html": html}, project="Signal")
    folder = root / stage["relative_folder"]
    file = stage["relative_folder"] + "/index.html"
    original = digest(root / file)
    plain = await call("test_page", file=file)
    assert plain["passed"] and not plain.get("screenshots")
    page = await call("test_page", file=file, interactive=True, screenshots=True,
                      steps=[["click", "run"], ["expect", "status", "Connected"]])
    assert page["passed"] and [s["width"] for s in page["screens"]] == [360, 390, 1280]
    assert all(s["observed"][0]["actual"] == "Connected" and not s["overflow_px"] for s in page["screens"])
    assert len(page["screenshots"]) == 2 and page["visually_verified_count"] == 0
    for name, width in zip(page["screenshots"], (390, 1280)):
        check_image(root / name, (width, 850))
    report = (root / page["report"]).read_bytes()
    assert len(report) < 220000 and b"_screenshot_b64" not in report
    assert digest(root / file) == original
    assert w.saved_tests(folder, json.loads(report)["manifest"])[0]["passed"]
    print("PASS interactive Chromium at three widths, two viewport PNGs and linked browser report")

    plate = dict(width=80, depth=44, height=4, radius=6, holes=[[-30, -14, 4.5]])
    rejected = await client.call_tool("build_cad", dict(kind="plate", parameters=plate, preview=True))
    assert rejected.is_error and "Edge too close" in rejected.content[0].text
    plate["holes"] = [[x, y, 4.5] for x in (-28, 28) for y in (-11, 11)]
    result = await call("build_cad", kind="plate", parameters=plate, project="MountPlate", preview=True)
    assert len(result["preview_images"]) == 1
    preview = root / result["preview_images"][0]
    check_image(preview, (800, 800))
    parts = preview.parent / "parts"
    hashes = {p.name: digest(p) for p in parts.iterdir()}
    manifest = json.loads((parts / "checks.json").read_bytes())
    assert {k: v for k, v in hashes.items() if k != "checks.json"} == manifest["sha256"]
    for extension, flag in ((".step", "valid"), (".stl", "watertight")):
        path, = parts.glob("*" + extension)
        measured = (await call("inspect_cad", file=w.rel(path)))["measurements"]
        assert measured[flag] and len(measured["extents"]) == 3
        assert all(abs(x - y) < .03 for x, y in zip(measured["extents"], (80, 44, 4)))
    assert hashes == {p.name: digest(p) for p in parts.iterdir()}
    print("PASS invalid hole rejected, valid plate built, STEP/STL dimensions, hashes and four-view preview")


async def main(root):
    server = w.server._lowlevel_server
    async with create_client_server_memory_streams() as (cin, cout):
        task = asyncio.create_task(server.run(*cout, server.create_initialization_options()))
        try:
            async with ClientSession(*cin, read_timeout_seconds=140) as client:
                await exercise(client, root)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    logging.disable(logging.CRITICAL)
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with patch.object(w, "BOX", root / "Inbox"), patch.object(w, "OUT", root / "Results"):
            w.BOX.mkdir()
            w.OUT.mkdir()
            asyncio.run(main(root))
