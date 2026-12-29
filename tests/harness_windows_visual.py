"""Exercise the real Workshop MCP server with Windows Chromium and cad-env.

No installed assistant, network connection, model or permanent project required.
"""
import argparse
import asyncio
import hashlib
import json
import logging
import re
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


async def exercise(client, root, live_vision):
    await client.initialize()
    assert len((await client.list_tools()).tools) == 27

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
    ui = dict(vision_question="Read the channel and connection status.", vision_detail="balanced") if live_vision else {}
    page = await call("test_page", file=file, interactive=True, screenshots=True, **ui,
                      steps=[["click", "run"], ["expect", "status", "Connected"]])
    assert page["passed"] and [s["width"] for s in page["screens"]] == [360, 390, 1280]
    assert all(s["observed"][0]["actual"] == "Connected" and not s["overflow_px"] for s in page["screens"])
    assert len(page["screenshots"]) == 2, page["screens"]
    assert page["screenshots_complete"]
    if live_vision:
        # The original page has no field labels. A heading is not a channel.
        # Repeat with explicit field labels to test positive attribution too.
        labelled = html.replace("Juniper 408<br>", "Channel: Juniper 408<br>Connection status: ")
        second = await call("stage_code", files={"index.html": labelled}, project="LabelledSignal")
        labelled_page = await call("test_page", file=second["relative_folder"] + "/index.html",
                                   interactive=True, screenshots=True, **ui,
                                   steps=[["click", "run"], ["expect", "status", "Connected"]])
        assert labelled_page["passed"] and labelled_page["visually_verified_count"] == 2
        assert page["visually_verified_count"] == 2
        for group in (page, labelled_page):
            for screen in group["screens"][1:]:
                print("OCR", screen["width"], screen["vision"]["observation"], flush=True)
                assert "<text>" not in screen["vision"]["observation"]
        for row in page["screens"][1:]:
            observation = row["vision"]["observation"]
            assert re.search(r"\bjuniper\s+408\b", observation, re.I)
            assert re.search(r"\bconnected\b", observation, re.I)
            assert not re.search(r"channel[ *:=_-]+(?:relay|connected)\b", observation, re.I)
            assert re.search(r"unlabel|uncertain|not (?:explicitly )?(?:label|shown|visible|specified)", observation, re.I)
        for row in labelled_page["screens"][1:]:
            assert row["vision"]["mode"] == "ocr"
            observation = row["vision"]["observation"]
            # Seeing both words is insufficient if the answer assigns
            # the heading or status to the channel field.
            plain = re.sub(r"[*_\x60]", "", observation)
            assert re.search(r"\bchannel\b(?:\s+is)?[\s:=-]+Juniper\s+408\b", plain, re.I)
            assert re.search(r"\bstatus\b(?:\s+is)?[\s:=-]+connected\b", plain, re.I)
            assert not re.search(r"\b(?:disconnected|not\s+connected)\b", plain, re.I)
            assert not re.search(r"\bunlabel(?:l)?ed\b", plain, re.I), observation
    else:
        assert page["visually_verified_count"] == 0
    for name, width in zip(page["screenshots"], (390, 1280)):
        check_image(root / name, (width, 850))
    report = (root / page["report"]).read_bytes()
    assert len(report) < 220000 and b"_screenshot_b64" not in report
    assert digest(root / file) == original
    assert w.saved_tests(folder, json.loads(report)["manifest"])[0]["passed"]
    print("PASS interactive Chromium at three widths, two viewport PNGs and linked browser report")

    # Same page, one field label only visible at the wide breakpoint. Hidden
    # and off-screen nodes must not suppress the missing-label reminder.
    markup = """<meta name="viewport" content="width=device-width,initial-scale=1">
    <style>@media(max-width:600px){b{display:none}}</style>
    <p>Station: Maple 715</p><b>Signal: Offline</b><span style="opacity:0">Signal: Test</span>
    <p style="position:absolute;top:3000px">Signal: Old</p>"""
    demo = await call("stage_code", files={"index.html": markup}, project="Responsive")
    query = "Read the station and signal."
    with patch.object(w.vision_worker, "prewarm_async", return_value=False), \
         patch.object(w.vision_worker, "inspect_bytes", return_value={"status":"vision_unavailable"}) as probe:
        answer = await call("test_page", file=demo["relative_folder"]+"/index.html", vision_question=query)
        assert [c.kwargs["question"] for c in probe.call_args_list] == [query+w._OCR_NOTE,query]
        assert "_fields_labelled" not in str(answer)
    print("PASS responsive labels, hidden text and original question preservation")

    plate = dict(width=80, depth=44, height=4, radius=6, holes=[[-38, -14, 4.5]])
    rejected = await client.call_tool("build_cad", dict(kind="plate", parameters=plate, preview=True))
    assert rejected.is_error and "Edge too close" in rejected.content[0].text
    plate["holes"] = [[x, y, 4.5] for x in (-28, 28) for y in (-11, 11)]
    cad = dict(vision_question="Does the bottom left top view show four mounting holes?",
               vision_detail="balanced") if live_vision else {}
    result = await call("build_cad", kind="plate", parameters=plate, project="MountPlate", preview=True, **cad)
    if live_vision:
        row = result["visual_checks"][0]
        print("Build", row["vision"], flush=True)
        assert row["projection"]["round_openings"] == row["vision"]["model_count"] == 4
        assert row["projection"]["model_agrees"] is True
        assert result["vision_matches"] == 1 and row["view_layout"]["lower left"] == "TOP (X-Y)"
        assert not re.search(r"(?:bottom|lower)[ -]left[^.\n]{0,32}\bisometric\b", row["vision"]["observation"], re.I)
    assert len(result["preview_images"]) == 1
    preview = root / result["preview_images"][0]
    check_image(preview, (800, 800))
    parts = preview.parent / "parts"
    hashes = {p.name: digest(p) for p in parts.iterdir()}
    manifest = json.loads((parts / "checks.json").read_bytes())
    assert {k: v for k, v in hashes.items() if k != "checks.json"} == manifest["sha256"]
    for extension, flag in ((".step", "valid"), (".stl", "watertight")):
        path, = parts.glob("*" + extension)
        inspected = await call("inspect_cad", file=w.rel(path))
        measured = inspected["measurements"]
        if live_vision and extension == ".stl":
            observations = []
            for claim, expected in (("Does the bottom left top view show exactly three mounting holes?", "mismatch"),
                                    ("Is the lower-left panel the isometric view?", "mismatch"),
                                    ("Is the lower-right panel the isometric view?", "match")):
                checked = await call("inspect_cad", file=w.rel(path), vision_question=claim, vision_detail="balanced")
                visual = checked["visual_check"]
                print(claim, visual.get("panel_identity"), visual["vision"], flush=True)
                observations.append((claim, expected, visual))
            for claim, expected, visual in observations:
                if "panel" in claim:
                    assert visual["panel_identity"]["verdict"] == expected
                    assert visual["panel_identity"].get("model_agrees") is True, visual
                    assert visual["vision"]["panel_read"] == ("top" if "left" in claim else "isometric")
                else:
                    assert "panel_identity" not in visual
                    assert visual["projection"]["claimed"] == 3
                    assert visual["projection"]["round_openings"] == visual["vision"]["model_count"] == 4
                assert visual["visually_verified"] and visual["vision"]["verdict"] == expected
            for view, claim, expected in (("top", "wider than tall", "match"),
                                          ("front", "taller than wide", "mismatch"),
                                          ("right", "wider than tall", "match")):
                question = f"Is the {view} view {claim}?"
                check = await call("inspect_cad", file=w.rel(path), vision_question=question, vision_detail="balanced")
                row = check["visual_check"]
                print(question, row["outline"], row["vision"], flush=True)
                assert row["outline"]["verdict"] == expected
                assert row["outline"]["model_agrees"] is True
                assert row["visually_verified"] and row["vision"]["verdict"] == expected
        assert measured[flag] and len(measured["extents"]) == 3
        assert all(abs(x - y) < .03 for x, y in zip(measured["extents"], (80, 44, 4)))
    assert hashes == {p.name: digest(p) for p in parts.iterdir()}
    print("PASS invalid hole rejected, valid plate built, STEP/STL dimensions, hashes and four-view preview")


async def main(root, live_vision):
    server = w.server._lowlevel_server
    async with create_client_server_memory_streams() as (cin, cout):
        task = asyncio.create_task(server.run(*cout, server.create_initialization_options()))
        try:
            async with ClientSession(*cin, read_timeout_seconds=140) as client:
                await exercise(client, root, live_vision)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vision", type=Path, nargs=2, metavar=("MODEL", "PROJECTOR"),
                        help="Also validate actual image recognition through the CPU worker.")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with patch.object(w, "BOX", root / "Inbox"), patch.object(w, "OUT", root / "Results"):
            w.BOX.mkdir()
            w.OUT.mkdir()
            if args.vision:
                import vision_worker as vision
                model, projector = (path.resolve(strict=True) for path in args.vision)
                cfg = root / "vision.json"
                vision.save_settings(dict(vision.DEFAULT_SETTINGS, model_path=str(model), mmproj_path=str(projector)), cfg)
                with patch.object(vision, "MANAGER", vision.VisionManager(settings_path=cfg, models_dir=root)):
                    try:
                        asyncio.run(main(root, True))
                    finally:
                        vision.MANAGER.unload()
            else:
                asyncio.run(main(root, False))
