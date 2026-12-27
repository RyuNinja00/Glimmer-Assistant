"""Windows loopback cancellation test. Only an isolated helper and synthetic projects."""
from concurrent.futures import ThreadPoolExecutor
import json
import logging
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
from unittest.mock import patch

import requests
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"outputs/Glimmer-Studio"))
import bridge
import workshop as w


def exercise(root):
    box, out = root/"Inbox", root/"Results"
    source = box/"BuildStop"
    source.mkdir(parents=True)
    out.mkdir()
    (source/"job.py").write_text("import time\nprint('started', flush=True)\ntime.sleep(15)\nprint('ended')\n")
    (source/"ready.py").write_text("print('ready')\n")
    (source/"next.py").write_text("print('next command')\n")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    assert port not in (8888, 18871)
    bridge.PORT, bridge.URL, bridge.WORK = port, "http://127.0.0.1:"+str(port), root/"registration"
    bridge.key(True)
    w.BOX, w.OUT = box, out
    w.project_run.WORK = root/"work"
    w.learning.SETTINGS = root/"learning.json"
    # Capture the real gated app and run it in this test process.
    with patch.object(uvicorn, "run") as startup:
        bridge.serve()
    server = uvicorn.Server(uvicorn.Config(*startup.call_args.args, **startup.call_args.kwargs))
    runner = threading.Thread(target=server.run, daemon=True)
    runner.start()

    def call(folder, commands, **kwargs):
        with requests.Session() as http:
            http.trust_env = False
            headers = {**bridge.headers(), "Accept":"application/json, text/event-stream"}
            payload = dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name="run_project",
                           arguments=dict(folder=folder, commands=commands, **kwargs)))
            response = http.post(bridge.URL+"/mcp", headers=headers, json=payload, timeout=90, allow_redirects=False)
            assert response.status_code == 200, response.status_code
            data = response.json()["result"]
            assert not data.get("isError"), data["content"][0]["text"][:250]
            return json.loads(data["content"][0]["text"])

    try:
        for _ in range(100):
            if server.started and bridge.probe():
                break
            time.sleep(.1)
        assert bridge.probe()
        folder = "Inbox/BuildStop"
        assert call(folder, ["python ready.py"])["passed"]
        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(call, folder, ["python job.py", "python next.py"],
                              edits=[dict(file="ready.py", old="ready", new="tested")])
            for _ in range(100):
                active = bridge.activity()["active"]
                if active and active[0].get("run_id"):
                    break
                if job.done():
                    job.result()
                    raise AssertionError("Run finished before cancellation")
                time.sleep(.05)
            assert len(active) == 1 and active[0]["tool"] == "run_project"
            assert "job.py" not in repr(active) and "BuildStop" not in repr(active)
            ident = active[0]["run_id"]
            with requests.Session() as http:
                http.trust_env = False
                for headers in ({}, {**bridge.headers(), "Origin":"https://example.org"}):
                    denied = http.post(bridge.URL+"/activity/stop", headers={**headers, "X-Workshop-Run":ident},
                                       timeout=5, allow_redirects=False)
                    assert denied.status_code == 401
            assert not bridge.stop_run("0"*32)
            time.sleep(.7)
            assert not job.done()
            start = time.monotonic()
            assert bridge.stop_run(ident)
            result = job.result(timeout=10)
            assert not bridge.stop_run(ident)
            assert not result["passed"] and result["outcome"] == "interrupted" and result["cancelled"]
            assert result["commands"][0]["stopped"] == "cancelled"
            assert "started" in result["commands"][0]["output"] and "ended" not in result["commands"][0]["output"]
            assert result["not_run"] == ["python next.py"]
            assert bridge.activity()["last"]["status"] == "interrupted"
            assert bridge.activity()["active"] == []
            assert (source/"ready.py").read_text() == "print('ready')\n"
            assert "tested" in (root/result["folder"]/"ready.py").read_text()
            history = json.loads((root/result["log"]).with_name("run.json").read_bytes())
            assert not history["passed"] and history["outcome"] == "interrupted"
            assert history["cancelled"] and "Verification interrupted" in (root/result["log"]).read_text("utf8")
            print("PASS authenticated stop, interrupted log, untouched source and skipped later command",
                  round(time.monotonic()-start, 2), "seconds")
        retry = call(result["folder"], ["python ready.py"])
        assert retry["passed"] and retry["commands"][0]["output"].strip() == "tested"
        report = bridge.activity()
        assert report["last"]["status"] == "command_passed"
        assert report["last_stop"]["interrupted"] and report["last_stop"]["run_id"] == ident
        assert len(list(out.glob("Code-*"))) == 1
        print("PASS stale request rejected, subsequent run unaffected on the same stage")
    finally:
        server.should_exit = True
        runner.join(10)
        assert not runner.is_alive()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    logging.disable(logging.CRITICAL)
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp).resolve())
