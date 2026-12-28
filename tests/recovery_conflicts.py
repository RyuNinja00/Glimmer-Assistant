"""A failed multi-file operation must never undo someone's newer edit."""
from pathlib import Path
from contextlib import contextmanager
import hashlib
import json
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch, call, Mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"work"), str(ROOT/"outputs/Glimmer-Studio")]
import project_apply as project
import source_update as source


class Recovery(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.files = ["a.txt", "b.txt", "c.txt"]
        for name in self.files:
            (self.root/name).write_bytes(b"original")

    def interfere(self, name):
        if name == "c.txt":
            (self.root/"b.txt").write_bytes(b"a later edit")
            raise OSError("last write failed")

    def check_files(self):
        self.assertEqual((self.root/"a.txt").read_bytes(), b"original")
        self.assertEqual((self.root/"b.txt").read_bytes(), b"a later edit")
        self.assertEqual((self.root/"c.txt").read_bytes(), b"original")

    def test_project_conflict(self):
        write = project.write_atomic
        def interrupt(path, data):
            self.interfere(path.name)
            write(path, data)
        changes = [dict(path=self.root/n, name=n, before=b"original", after=b"new") for n in self.files]
        with patch.object(project, "write_atomic", interrupt), self.assertRaisesRegex((ValueError, OSError), "backup"):
            project.commit(changes)
        self.check_files()

    def test_source_conflict(self):
        put = source.put
        def interrupt(root, name, data):
            self.interfere(name)
            put(root, name, data)
        with patch.object(source, "put", interrupt), self.assertRaisesRegex((ValueError, OSError), "backup"):
            source.write_all(self.root, dict.fromkeys(self.files, b"new"), dict.fromkeys(self.files, b"original"))
        self.check_files()

    def test_failed_apply_and_undo_leave_previous_recovery_available(self):
        out, inbox = self.root/"Results", self.root/"Inbox"
        out.mkdir()
        inbox.mkdir()
        path = inbox/"app.txt"
        path.write_bytes(b"first")
        @contextmanager
        def pending(kind):
            p = out/(kind+"-"+str(len(list(out.iterdir()))))
            p.mkdir()
            yield p, p
        def check(valid, message):
            if not valid:
                raise ValueError(message)
        w = SimpleNamespace(BOX=inbox, OUT=out, pending=pending, owned=lambda p:p,
                            rel=lambda p:p.name, digest=lambda b:hashlib.sha256(b).hexdigest(),
                            check=check, learning=SimpleNamespace(undone=lambda *args:None))
        def apply(data):
            changes = [dict(name="app.txt", path=path, place="Inbox", before=path.read_bytes(), after=data)]
            return project.commit_with_backup(w,"Project","fixture",changes,"apply")
        saved = apply(b"second")
        write = project.write_atomic
        def fail_record(p, data):
            if p.name == "backup.json":
                raise OSError("disk full")
            write(p, data)
        with patch.object(project,"links",return_value={}):
            with patch.object(project,"write_atomic",fail_record):
                with self.assertRaises(OSError):
                    apply(b"third")
                self.assertEqual(path.read_bytes(), b"second")
                with self.assertRaises(OSError):
                    project.undo(w, "", "Project")
                self.assertEqual(path.read_bytes(), b"second")
            record = saved/"backup.json"
            original = record.read_bytes()
            damaged = json.loads(original)
            damaged["files"][0]["before"] = None
            record.write_text(json.dumps(damaged))
            with self.assertRaisesRegex(ValueError, "damaged"):
                project.undo(w, "", "Project")
            self.assertEqual(path.read_bytes(), b"second")
            record.write_bytes(original)
            self.assertEqual(project.undo(w, "", "Project")[1], saved.name)
            self.assertEqual(path.read_bytes(), b"first")

    def source_copy(self):
        state = self.root/"work/studio-install"
        state.mkdir(parents=True)
        (state/"character.json").write_bytes(b"{}")
        scratch = tempfile.TemporaryDirectory(dir=self.root.parent)
        self.addCleanup(scratch.cleanup)
        download = Path(scratch.name).resolve()
        self.save(download,b"one")
        return download

    @staticmethod
    def save(folder, data):
        (folder/"a.txt").write_bytes(data)
        (folder/"SHA256SUMS").write_text(source.digest(data)+"  a.txt\n", encoding="utf8")

    def test_two_updates_in_one_second(self):
        other = self.source_copy()
        with patch.object(source.time, "strftime", return_value="20261228-000001"):
            first = source.update(self.root, other)[0]
            self.save(other,b"two")
            second = source.update(self.root, other)[0]
            self.assertNotEqual(first, second)
            source.restore(self.root)
            self.assertEqual((self.root/"a.txt").read_bytes(), b"one")
            source.restore(self.root)
            self.assertEqual((self.root/"a.txt").read_bytes(), b"original")

    def test_disabled_connector_and_exception(self):
        for enabled in (False, True):
            with patch.object(source,"connection_enabled",return_value=enabled), patch.object(source,"helper") as helper:
                with self.assertRaisesRegex(ValueError, "interrupted"):
                    with source.pause_connector(self.root, False):
                        raise ValueError("interrupted")
                actions = ["disable", "enable"] if enabled else ["disable"]
                self.assertEqual(helper.call_args_list, [call(self.root,a) for a in actions])
        with patch.object(source,"connection_enabled") as connected, patch.object(source,"helper") as helper:
            with source.pause_connector(self.root, True):
                pass
            connected.assert_not_called()
            helper.assert_not_called()

    def test_live_status_before_any_change(self):
        base = "http://127.0.0.1:8888"
        bridge = Mock(WORK=self.root/"work/studio-install", URL="http://127.0.0.1:18871")
        bridge.probe.return_value = True
        bridge.activity.return_value = {"active":[]}
        saved = dict(id="local",display_name="Glimmer Workshop")
        controls = Mock(base=base, bridge=bridge)
        controls.read.return_value = saved
        client = Mock()
        client.get.return_value.status_code = 200
        studio = Mock()
        studio._agent_api_key.return_value = "fixture"
        with patch.dict(sys.modules, {"controls": controls, "unsloth_cli.commands": SimpleNamespace(start=studio)}), \
             patch("requests.Session") as ctor, patch.object(sys, "path", sys.path.copy()):
            ctor.return_value.__enter__.return_value = client
            client.headers = {}
            for enabled in (True, False):
                client.get.return_value.json.return_value = [dict(saved, url=bridge.URL+"/mcp", is_enabled=enabled)]
                self.assertIs(source.connection_enabled(self.root), enabled)
            bridge.activity.return_value = {"active":[{"task":"run"}]}
            with self.assertRaisesRegex(ValueError, "active"):
                source.connection_enabled(self.root)
            bridge.probe.return_value = False
            client.get.return_value.json.return_value = []
            with self.assertRaisesRegex(ValueError, "saved"):
                source.connection_enabled(self.root)
            studio.verify_studio_identity.return_value = False
            with self.assertRaisesRegex(ValueError, "Unsloth Studio"):
                source.connection_enabled(self.root)

    def test_invalid_manifest_is_not_a_legacy_install(self):
        other = self.source_copy()
        (self.root/"SHA256SUMS").write_bytes(b"broken")
        with self.assertRaises(ValueError):
            source.update(self.root, other)
        self.assertEqual((self.root/"a.txt").read_bytes(), b"original")

    def test_favorite_edited_while_the_prompt_is_open(self):
        self.source_copy()
        desk = self.root/source.DESK
        desk.mkdir(parents=True)
        (desk/"Instructions.txt").write_text("new", encoding="utf8")
        controls = Mock(base="http://127.0.0.1:8888")
        controls.read.return_value = {"id":"synthetic"}
        studio = Mock()
        studio._agent_api_key.return_value = "fixture"
        client = Mock()
        client.headers = {}
        client.get.return_value.json.side_effect = [
            {"name":"Glimmer Workshop","description":text} for text in ("old","later edit")]
        with patch.dict(sys.modules, {"controls": controls, "unsloth_cli.commands": SimpleNamespace(start=studio)}), \
             patch("requests.Session",return_value=client), patch.object(sys, "path", sys.path.copy()):
            with self.assertRaisesRegex(ValueError,"newer instructions"):
                source.sync_prompt(self.root, "old", lambda question: True)
            client.patch.assert_not_called()
        self.assertEqual(sorted(f.read_text() for f in (self.root/"work/studio-install").glob("prompt-*.txt")), ["new","old"])

    def test_incomplete_backup_keeps_new_version(self):
        other = self.source_copy()
        path = source.update(self.root, other)[0]
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("not-the-record", b"{}")
        with self.assertRaisesRegex(ValueError, "backup"):
            source.restore(self.root)
        self.assertEqual((self.root/"a.txt").read_bytes(), b"one")


if __name__ == "__main__":
    unittest.main(verbosity=2)
