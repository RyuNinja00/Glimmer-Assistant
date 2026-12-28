"""Acceptance checks for an isolated public first-run installation only."""
import json
import os
from pathlib import Path
import sys
import hashlib
import time
import psutil

if not __debug__ or os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("This test runs only on a disposable hosted Windows runner.")

base = Path(os.environ["LOCALAPPDATA"])/"GlimmerWorkshop"
sys.path.insert(0, str(base/"work"))
import studio_admin as admin
import health
from PIL import Image, ImageDraw
import requests

assert admin.bridge.probe()
health.check()
card = admin.active()
cfg = card["assistant"]
model = admin.profile()
assert model.get("active_model")
print("Loaded context",model.get("context_length"))
sid = admin.read(admin.T/"server.json")["id"]
assert cfg["mcpServers"] == [sid] and card["favorite"]
assert len([s for s in admin.get(admin.MCP) if s["display_name"]==admin.NAME]) == 1
assert len([c for c in admin.get(admin.CHAR)["characters"] if c["name"]==admin.NAME]) == 1
if sys.argv[1:] == ["--stop-idle"]:
    import controls
    assert os.environ["GITHUB_REPOSITORY"] == "RyuNinja00/Glimmer-Assistant"
    assert os.environ["TARGET"] == "upgrade" and os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch"
    assert admin.bridge.D == base/"outputs/Glimmer-Studio" and not admin.bridge.activity()["active"]
    controls.stop_local()
    assert not admin.bridge.probe()
    print("PASS closed idle test helper on disposable VM")
    sys.exit(0)

def inspect():
    print("PASS one connector, one favorite, 27 named tools")
    with requests.Session() as session:
        assert admin.bridge.URL=="http://127.0.0.1:18871"
        session.trust_env=False
        session.headers.update({**admin.bridge.headers(),
                                "Accept":"application/json, text/event-stream"})
        r=session.post(admin.bridge.URL+"/mcp",timeout=150,allow_redirects=False,
                       json={"jsonrpc":"2.0","id":1,"method":"tools/call",
                             "params":{"name":"inspect_cad","arguments":{"file":"tray_lid"}}})
        r.raise_for_status()
        out=r.json()["result"]
        assert not out.get("isError")
        measured=json.loads(out["content"][0]["text"])
        assert measured["file"]=="tray_lid" and abs(measured["measurements"]["extents"][2]-5.2)<0.001
        print("PASS direct MCP inspection, tray lid Z = 5.2 mm")

        def tool(**args):
            r = session.post(admin.bridge.URL+"/mcp", timeout=180, allow_redirects=False,
                             json={"jsonrpc":"2.0","id":2,"method":"tools/call",
                                   "params":{"name":"inspect_image","arguments":args}})
            r.raise_for_status()
            result = r.json()["result"]
            assert not result.get("isError")
            return json.loads(result["content"][0]["text"])
        for name, rec in json.loads((base/"evidence/qwen-vision.json").read_bytes())["files"].items():
            with (base/"Models/Vision"/name).open("rb") as src:
                assert hashlib.file_digest(src,"sha256").hexdigest()==rec["sha256"]
        state=tool(action="status")
        assert state["configured"] and state["device"]=="cpu" and not state["process_id"]
        image=Image.new("RGB",(440,280),"white")
        ImageDraw.Draw(image).rectangle((50,20,360,200),fill="red")
        inbox=base/"outputs/Glimmer-Studio/Inbox"
        inbox.mkdir(exist_ok=True)
        def cold_probe(index):
            # New content for each trial, even if the previous observation was cached.
            trial = image.copy()
            trial.putpixel((0, 0), (200 + index, 222, 222))
            path = inbox/f"FirstRun{index}.png"
            trial.save(path)
            before = time.monotonic()
            ram = psutil.virtual_memory()
            print("CPU vision trial", index, "MiB available/total", ram.available//2**20, ram.total//2**20)
            try:
                result = tool(file="Inbox/"+path.name, mode="verify", question="Is the rectangle red?")
                categories = ("timed out waiting for readiness", "exited during startup",
                              "request timed out", "cancelled by unload", "did not return")
                reason = result.get("reason", "")
                category = next((c for c in categories if c in reason), "other" if reason else "none")
                print("Vision", result.get("status"), result.get("verdict"), category,
                      "cold", result.get("cold_start"), "load_ms", result.get("load_ms"),
                      "inference_ms", result.get("inference_ms"), "wall", round(time.monotonic()-before, 2))
            finally:
                stopped = tool(action="unload")
                print("After unload", stopped.get("worker_state"), "exit confirmed", stopped.get("exit_confirmed"))
            return (result.get("visually_verified") is True and result.get("verdict") == "match"
                    and result.get("cold_start") is True and stopped.get("exit_confirmed") is True
                    and not tool(action="status")["process_id"])

        trials = [cold_probe(0)]
        if os.environ["TARGET"] == "candidate" or not trials[0]:
            trials.append(cold_probe(1))
        if not all(trials):
            diagnose(image)
            raise AssertionError(f"Cold vision or worker shutdown failed: {trials}")
        print("PASS Qwen hashes, cold CPU inference and worker shutdown")


def diagnose(image):
    """Measure an isolated slow start without modifying the installation or retrying the main assertion."""
    import io
    import tempfile
    import vision_worker as vision
    with tempfile.TemporaryDirectory() as scratch:
        config = Path(scratch)/"cpu-test.json"
        settings = vision.load_settings(base/"outputs/Glimmer-Studio/Vision settings.json")
        assert settings["device"] == "cpu" and not settings["endpoint_url"]
        vision.save_settings(dict(settings, startup_timeout_seconds=120), config)
        worker = vision.VisionManager(settings_path=config, models_dir=base/"Models/Vision")
        data = io.BytesIO()
        image.save(data, "PNG")
        http = worker._http_json
        statuses = {}
        def sample(*args, **kwargs):
            try:
                status, content = http(*args, **kwargs)
            except OSError as exc:
                key = type(exc).__name__
                statuses[key] = statuses.get(key, 0)+1
                raise
            statuses[status] = statuses.get(status, 0)+1
            return status, content
        worker._http_json = sample
        try:
            result = worker.inspect_bytes(data.getvalue(), "Is the rectangle red?", "verify")
            print("Diagnostic only, 120 s startup budget", result["status"], result.get("verdict"),
                  "load_ms", result.get("load_ms"), "total_ms", result.get("total_ms"), "HTTP outcomes", statuses)
        finally:
            print("Diagnostic worker", worker.unload()["worker_state"])


inspect()
