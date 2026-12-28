"""Offline tests for the Windows launcher's separate discovery step after a 1.6.3 restore."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work/windows"))
import update


class Refresh(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.state = self.root/"work/studio-install"
        self.state.mkdir(parents=True)
        self.bridge = Mock(URL="http://127.0.0.1:18871")
        self.bridge.probe.return_value = True
        saved = dict(id="server1", display_name="Glimmer Workshop")
        self.server = dict(**saved, url=self.bridge.URL+"/mcp", is_enabled=True)
        self.card = dict(name="Glimmer Workshop", assistant=dict(mcpTools=True, mcpServers=["server1"]))
        self.tools = [dict(name=t) for t in sorted(update.STABLE_TOOLS)]
        for name, value in (("server.json", saved), ("character.json", dict(id="card1")),
                            ("bridge.bin", {}), ("baseline.json", {})):
            (self.state/name).write_text(json.dumps(value))
        self.requests = []
        self.replies = {
            ("GET", "/api/mcp/servers/"): [self.server],
            ("GET", "/api/characters/card1"): self.card,
            ("POST", "/api/mcp/servers/server1/refresh"): dict(ok=True, tool_count=21),
            ("GET", "/api/mcp/servers/server1/tools"): self.tools,
        }

    def call(self, path, method="GET"):
        self.requests.append((method, path))
        return self.replies[method, path]

    def reconcile(self):
        return update.reconcile(self.root, self.bridge, self.call)

    def test_restoring_the_rc5_catalog(self):
        with self.assertRaises(ValueError):
            update.reconcile(self.root, self.bridge, self.call, update.RC5_TOOLS)
        self.replies["POST", "/api/mcp/servers/server1/refresh"]["tool_count"] = 27
        self.tools[:] = [{"name": name} for name in sorted(update.RC5_TOOLS)]
        self.assertEqual(update.reconcile(self.root, self.bridge, self.call, update.RC5_TOOLS), "")
        self.tools[-1] = self.tools[0]
        with self.assertRaises(ValueError):
            update.reconcile(self.root, self.bridge, self.call, update.RC5_TOOLS)

    def test_exact_registration_and_one_refresh(self):
        self.assertEqual(self.reconcile(), "")
        self.assertEqual(self.requests, list(self.replies))
        self.bridge.launch.assert_called_once_with()

    def test_disabled_or_changed_registration_never_starts_helper(self):
        for change in (dict(is_enabled=False), dict(disabled_tools=["read_file"])):
            with patch.dict(self.server, change):
                self.assertIn("disabled", self.reconcile())
        for change in (dict(id="different"), dict(url="https://example.invalid"), dict(display_name="other")):
            with patch.dict(self.server, change), self.assertRaises(ValueError):
                self.reconcile()
        with patch.dict(self.card["assistant"], mcpServers=["other"]), self.assertRaises(ValueError):
            self.reconcile()
        with patch.dict(self.replies, {("GET", "/api/mcp/servers/"):[self.server, self.server]}), self.assertRaises(ValueError):
            self.reconcile()
        (self.state/"server.json").write_text('{"id":"../other","display_name":"Glimmer Workshop"}')
        with self.assertRaises(ValueError):
            self.reconcile()
        self.bridge.launch.assert_not_called()
        self.assertTrue(all(m == "GET" for m, _ in self.requests))

    def test_probe_and_actual_catalog_required(self):
        self.bridge.probe.return_value = False
        with self.assertRaises(ValueError):
            self.reconcile()
        self.assertTrue(all(m == "GET" for m, _ in self.requests))
        self.bridge.probe.return_value = True
        for count in (27, 0):
            with patch.dict(self.replies["POST", "/api/mcp/servers/server1/refresh"], tool_count=count), self.assertRaises(ValueError):
                self.reconcile()
        self.tools[-1] = self.tools[0]
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_file_switch_and_refresh_are_independent(self):
        with patch.object(update, "switch") as switch, patch.object(update, "refresh_restored") as refresh, \
             patch.object(update.socket, "socket"), patch.object(update.socket, "SO_EXCLUSIVEADDRUSE", 0, create=True), \
             redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(update.main("restore", self.root), 0)
            self.assertTrue(switch.call_args.args[-1])
            refresh.assert_not_called()
            switch.side_effect = ValueError("busy")
            with self.assertRaises(ValueError):
                update.main("restore-desktop", self.root)
            refresh.assert_not_called()
            switch.side_effect = None
            refresh.return_value = "Open Unsloth Studio"
            self.assertEqual(update.main("restore-desktop", self.root), 21)
            self.assertEqual(switch.call_count, 3)
            refresh.return_value = ""
            self.assertEqual(update.main("refresh", self.root), 0)
            self.assertEqual(switch.call_count, 3)
            self.assertEqual(refresh.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
