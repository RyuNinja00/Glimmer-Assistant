"""Exercise the public registration CLI with temporary state and a fake Studio API."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import contextlib, io, json, runpy, shutil, sys, tempfile

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise SystemExit("Run without -O")


def exercise(root):
    work = root / "work"
    work.mkdir()
    command = work / "studio_admin.py"
    shutil.copyfile(ROOT / "work" / command.name, command)
    release = Path("outputs/Glimmer-Studio")
    d = root / release
    d.mkdir(parents=True)
    for name in ("defaults.json", "Instructions.txt"):
        shutil.copyfile(ROOT / release / name, d / name)
    cfg = json.loads((d / "defaults.json").read_bytes())
    assert cfg["mcpServers"] == [] and len(cfg["starters"]) == 8
    servers, cards = [], []
    profile = dict(active_model="fixture", context_length=49152)
    bridge = SimpleNamespace(URL="http://127.0.0.1:18871", key=lambda create: None,
                             launch=lambda: None, probe=lambda: True, headers=lambda: {})
    def reply(data):
        return SimpleNamespace(ok=True, content=True, json=lambda: deepcopy(data))
    def api(method, path, **kwargs):
        payload = kwargs.get("json", {})
        if method == "GET":
            if path == "/openapi.json": return reply({"paths": {}})
            if path == "/api/mcp/servers/": return reply(servers)
            if path == "/api/mcp/servers/s1/tools": return reply([dict(name="fixture")])
            if path == "/api/characters": return reply({"characters": cards})
            if path == "/api/characters/c1": return reply(cards[0])
            if path == "/api/characters/c1/export?format=json":
                return reply({"spec":"fixture", "data": cards[0]})
        if method == "POST":
            if path in ("/api/mcp/servers/test", "/api/mcp/servers/s1/refresh"):
                return reply({"ok": True})
            if path == "/api/mcp/servers/":
                assert payload["url"] == bridge.URL + "/mcp"
                servers.append(dict(payload, id="s1"))
                return reply(servers[-1])
            if path == "/api/characters":
                cards.append(dict(payload, id="c1"))
                return reply(cards[-1])
        raise AssertionError((method, path))

    fake = SimpleNamespace(api=api, status=lambda: dict(profile))
    def invoke(op, failure=None):
        with patch.object(sys, "argv", [str(command), op]), patch.object(sys, "path", sys.path.copy()), contextlib.redirect_stdout(io.StringIO()):
            try:
                runpy.run_path(str(command), run_name="__main__")
            except (RuntimeError, OSError) as exc:
                if failure is None or failure not in str(exc): raise
            else:
                assert failure is None, "Expected failure for " + op

    def unauthorized(self, url, **kwargs):
        assert url == bridge.URL + "/mcp"
        return SimpleNamespace(status_code=401)

    state = work / "studio-install"
    with patch.dict(sys.modules, {"native_inventory":fake, "bridge":bridge}), \
         patch("requests.Session.get", unauthorized), \
         patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")):
        invoke("inventory")
        first = (state / "baseline.json").read_bytes()
        profile["context_length"] = 65536
        invoke("inventory")
        assert first == (state / "baseline.json").read_bytes()
        invoke("connect", "Create Inbox")
        for name in ("Inbox", "Results"): (d / name).mkdir()
        with patch.object(bridge, "launch", side_effect=OSError("occupied")):
            invoke("connect", "occupied")
        assert not servers and not (state / "server.json").exists()
        invoke("connect")
        invoke("connect")
        assert len(servers) == 1 and servers[0]["is_enabled"]
        invoke("setup")
        assert cards[0]["assistant"] == dict(cfg, mcpServers=["s1"])
        assert cards[0]["description"] == (d / "Instructions.txt").read_text("utf8").strip()
        assert cards[0]["favorite"] and cards[0]["name"] == "Glimmer Workshop"
        export = (d / "Workshop assistant.json").read_bytes()
        cards[0]["description"] = "owner edit"
        invoke("setup", "Preserving")
        (state / "character.json").unlink()
        invoke("setup", "already exists")
        assert len(cards) == 1 and cards[0]["description"] == "owner edit"
        assert export == (d / "Workshop assistant.json").read_bytes()
        assert cfg == json.loads((d / "defaults.json").read_bytes())
    print("PASS simulated inventory, missing folders, bind failure, connect, duplicate handling, setup, defaults, export and owner edits")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(folder))
