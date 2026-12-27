"""Exercise the public registration CLI with temporary state and a fake Unsloth Studio API."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import contextlib, io, json, runpy, shutil, sys, tempfile

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise SystemExit("Run without -O")


def exercise(root, guided=False):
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
    discovery = []
    tools = [dict(name="fixture")]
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
            if path == "/api/mcp/servers/s1/tools": return reply(tools)
            if path == "/api/characters": return reply({"characters": cards})
            if path == "/api/characters/c1": return reply(cards[0])
            if path == "/api/characters/c1/export?format=json":
                return reply({"spec":"fixture", "data": cards[0]})
        if method == "POST":
            if path == "/api/mcp/servers/test" and discovery:
                return reply({"ok": discovery.pop(0)})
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
    if guided:
        # Windows asyncio uses a local socketpair to wake the event loop.
        import asyncio
        sys.path.insert(0, str(ROOT / "outputs/Glimmer-Studio"))
        import workshop
        inventory = [dict(name=t.name, description=t.description, inputSchema=t.input_schema)
                     for t in asyncio.run(workshop.server.list_tools())]
    with patch.dict(sys.modules, {"native_inventory":fake, "bridge":bridge}), \
         patch("requests.Session.get", unauthorized), \
         patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")):
        if guided:
            check_installer(work, d, state, profile, servers, cards, tools, bridge, inventory)
            return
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
        with patch("time.sleep") as delay:
            with patch.object(bridge, "probe", return_value=False):
                invoke("connect", "still starting")
            with patch("requests.Session.get",return_value=SimpleNamespace(status_code=200)):
                invoke("connect","access check")
            delay.assert_not_called()
            discovery[:] = [False, False, False, True]
            invoke("connect", "could not find")
            assert discovery == [True] and delay.call_count == 2
            assert not servers and not (state / "server.json").exists()
            discovery[:] = [False, True]
            with patch.object(bridge, "probe", side_effect=[True, False]):
                invoke("connect", "disconnected")
            assert discovery == [True] and not servers
            discovery[:] = [False, True]
            invoke("connect")
            assert not discovery and len(servers) == 1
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


def check_installer(work, d, state, profile, servers, cards, tools, bridge, inventory):
    from unittest.mock import Mock
    sys.path[:0] = [str(work), str(ROOT / "work"), str(ROOT / "outputs/Glimmer-Studio")]
    import install, studio_admin as admin, health
    assert admin.T == state and admin.D == d
    with patch.object(install, "NODE") as node, patch.object(install, "python312") as find, \
         patch.object(install.shutil, "which", return_value="winget.exe"), \
         patch.object(install, "run") as package, patch("builtins.input", return_value="") as answer:
        node.is_file.return_value = False
        find.side_effect = [None, None, ["python312.exe"]]
        try:
            install.prerequisites()
        except install.SetupError as exc:
            assert "Python 3.12" in str(exc)
        else:
            raise AssertionError("Expected manual instructions")
        package.assert_not_called()
        node.is_file.side_effect = [False, True]
        answer.return_value = "Y"
        with contextlib.redirect_stdout(io.StringIO()):
            assert install.prerequisites() == ["python312.exe"]
        assert [c.args[0][4] for c in package.call_args_list] == ["OpenJS.NodeJS.LTS", "Python.Python.3.12"]
    bridge.key = lambda create: (state / "bridge.bin").touch()
    assert len(inventory) == 27
    health.check_tools(inventory)
    original = dict(id="other", display_name="Workshop notes", url="http://example.invalid", is_enabled=False)
    servers.append(dict(original))
    snapshot = profile.copy()
    run = Mock()
    deps = Mock()

    def attempt(error=None):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                install.main()
        except (install.SetupError, RuntimeError) as exc:
            if not error or error not in str(exc):
                raise
        else:
            assert not error, error

    with patch.object(install, "WORK", work), patch.object(install, "run", run), \
         patch.object(install, "dependencies", deps), patch.object(install, "studio", return_value=admin), \
         patch.object(health, "check") as check, patch("builtins.input", return_value=""), \
         patch("socket.socket.bind") as bind:
        bind.side_effect = OSError("busy")
        attempt("18871")
        bind.side_effect = None
        servers.append(dict(original, url=bridge.URL + "/mcp"))
        attempt("already exists")
        servers.pop()
        deps.assert_not_called()
        deps.side_effect = install.SetupError("download failed")
        attempt("download failed")
        deps.side_effect = None
        profile["active_model"] = None
        attempt("Load a local model")
        profile.update(snapshot)
        assert not cards and servers == [original] and not (state / "bridge.bin").exists()
        tools[:] = inventory[:-1] + inventory[:1]
        attempt("tool list mismatch")
        assert len(servers) == 2 and not cards
        first = (state / "baseline.json").read_bytes()
        tools[:] = inventory
        attempt()
        assert cards[0]["favorite"] and cards[0]["assistant"]["mcpServers"] == ["s1"]
        assert (d / "Inbox").is_dir() and (d / "Results").is_dir()
        cards[0]["description"] = "owner changes"
        saved = (d / "Workshop assistant.json").read_bytes()
        deps.reset_mock()
        attempt()
        assert check.call_count == 2 and len(cards) == 1 and cards[0]["description"] == "owner changes"
        with patch.object(install, "ROOT", work.parent):
            (work.parent/"Backup-1.6.3.zip").touch()
            current = deepcopy(tools)
            listing = next(t for t in tools if t["name"] == "project_map")
            listing.pop("inputSchema")
            listing.pop("description")
            attempt("older tools")
            listing["description"] = "literal or any_of"
            listing["inputSchema"] = {"properties": {"any_of": {"type": "array"}}}
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "revise_project")["inputSchema"]["properties"].pop("full")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "browser_read")["inputSchema"]["properties"].pop("image_count")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "browser_read")["inputSchema"]["properties"].pop("vision_question")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "inspect_image")["inputSchema"]["properties"].pop("detail")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "read_file")["inputSchema"]["properties"].pop("files")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "patch_copy")["inputSchema"]["properties"].pop("start_line")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "test_page")["inputSchema"]["properties"].pop("screenshots")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "inspect_cad")["inputSchema"]["properties"].pop("vision_question")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "build_cad")["inputSchema"]["properties"].pop("preview")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "search_project")["inputSchema"]["properties"].pop("mode")
            attempt("older tools")
            tools[:] = deepcopy(current)
            next(t for t in tools if t["name"] == "run_project")["inputSchema"]["properties"].pop("commands")
            attempt("older tools")
            tools[:] = current
            attempt()
            assert check.call_count == 3 and cards[0]["description"] == "owner changes"
        # A stale 200 response can also follow a source update without an app backup.
        legacy = deepcopy(current)
        next(t for t in legacy if t["name"] == "run_project")["inputSchema"]["properties"].pop("commands")
        for listing in (legacy, current[:-1], current[:-1]+current[:1]):
            with patch.object(admin, "get", side_effect=[listing, current]), patch.object(admin, "req", return_value={"ok": True}) as req:
                install.installed_tools(admin, health)
                req.assert_called_once_with("POST", "/api/mcp/servers/s1/refresh")
        with patch.object(admin, "get", return_value=current), patch.object(admin, "req") as req:
            install.installed_tools(admin, health)
            req.assert_not_called()
        # Of HTTP errors, only the specific stale listing merits one retry.
        from requests import HTTPError
        stale = HTTPError(response=SimpleNamespace(status_code=409, text="Please refresh tools"))
        with patch.object(admin, "get", side_effect=[stale, current]), patch.object(admin, "req", return_value={"ok": True}) as req:
            install.installed_tools(admin, health)
            req.assert_called_once_with("POST", "/api/mcp/servers/s1/refresh")
        with patch.object(admin, "get", side_effect=stale), patch.object(admin, "req", return_value={"ok": True}) as req:
            try:
                install.installed_tools(admin, health)
            except install.SetupError as exc:
                assert "still unavailable" in str(exc)
            else:
                raise AssertionError("Repeated staleness must not be called a success")
            req.assert_called_once()
        for status, text in ((401, "refresh"), (409, "Other conflict"), (403, "Permission denied")):
            with patch.object(admin, "get", side_effect=HTTPError(response=SimpleNamespace(status_code=status, text=text))), patch.object(admin, "req") as req:
                try:
                    install.installed_tools(admin, health)
                except HTTPError:
                    pass
                else:
                    raise AssertionError("Unexpected retry")
                req.assert_not_called()
        servers[-1]["is_enabled"] = False
        attempt("disabled")
        servers[-1]["is_enabled"] = True
        servers[-1]["id"] = "other-id"
        attempt("records differ")
        deps.assert_not_called()
        assert (state / "baseline.json").read_bytes() == first and profile == snapshot
        assert servers[0] == original and len(servers) == 2
        assert (d / "Workshop assistant.json").read_bytes() == saved
    print("PASS guided setup, conflicts, missing model, failed download, tool mismatch, resume and repeat")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(folder))
    with tempfile.TemporaryDirectory() as folder:
        exercise(Path(folder).resolve(), guided=True)
