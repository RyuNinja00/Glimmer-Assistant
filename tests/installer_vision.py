"""Offline Windows installer checks with tiny synthetic model downloads."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"work"))
import qwen_setup as setup

MODEL, PROJECTOR = setup.FILES
DATA = {MODEL: b"GGUF tiny model fixture", PROJECTOR: b"GGUF tiny projector fixture"}


def response(name, offset=0, *, body=None, full=False):
    payload = DATA[name]
    obj = Mock(is_redirect=False, status_code=200 if full else 206)
    obj.headers = {"Content-Range": f"bytes {offset}-{len(payload)-1}/{len(payload)}"}
    obj.iter_content.return_value = [payload[offset:] if body is None else body]
    obj.__enter__ = lambda self: self
    obj.__exit__ = lambda *args: None
    return obj


class InstallerVision(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()/"Test user"
        self.config = self.root/"outputs/Glimmer-Studio/Vision settings.json"
        self.config.parent.mkdir(parents=True)
        self.stock = (ROOT/"outputs/Glimmer-Studio/Vision settings.json").read_bytes()
        self.config.write_bytes(self.stock)
        self.dest = self.root/"Models/Vision"
        self.session = Mock()
        self.messages = []
        self.enterContext(patch.object(setup.vision_worker, "find_llama_server", return_value=Path(sys.executable)))
        self.enterContext(patch.object(setup, "FILES", {
            name: (len(data), hashlib.sha256(data).hexdigest()) for name, data in DATA.items()}))

    def run_setup(self):
        return setup.install(self.root, self.session, self.messages.append)

    def test_pinned_pair_matches_published_evidence(self):
        evidence = json.loads((ROOT/"evidence/qwen-vision.json").read_bytes())
        self.assertEqual(setup.REVISION, evidence["model_revision"])
        self.assertEqual(setup.REPO, evidence["model_repository"])
        self.assertEqual(PINNED, {key: (value["size_bytes"], value["sha256"])
                                  for key, value in evidence["files"].items()})

    def test_fresh_repeat_and_manual_reuse(self):
        self.session.get.side_effect = [response(MODEL), response(PROJECTOR)]
        self.assertIn("ready on demand", self.run_setup())
        self.assertTrue(any("100%" in msg for msg in self.messages))
        for (name, expected), call in zip(DATA.items(), self.session.get.call_args_list, strict=True):
            self.assertEqual((self.dest/name).read_bytes(), expected)
            self.assertEqual(call.args[0], f"{setup.REPO}/resolve/{setup.REVISION}/{name}?download=true")
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertNotIn("Authorization", call.kwargs["headers"])
        self.run_setup()
        self.assertEqual(self.session.get.call_count, 2)
        self.assertEqual(self.config.read_bytes(), self.stock)
        self.assertEqual(setup.vision_worker.discover_model_pair(json.loads(self.stock), self.dest),
                         (self.dest/MODEL, self.dest/PROJECTOR))

    def test_second_download_interrupted_and_resumed(self):
        self.session.get.side_effect = [response(MODEL), response(PROJECTOR, body=DATA[PROJECTOR][:6]),
                                        response(PROJECTOR, 6)]
        with self.assertRaisesRegex(setup.SetupError, "interrupted"):
            self.run_setup()
        self.assertFalse(self.dest.exists())
        self.run_setup()
        self.assertEqual(self.session.get.call_count, 3)
        self.assertEqual(self.session.get.call_args.kwargs["headers"]["Range"], "bytes=6-")
        self.assertEqual((self.dest/PROJECTOR).read_bytes(), DATA[PROJECTOR])

    def test_range_ignored_never_appends_a_full_response(self):
        self.session.get.side_effect = [response(MODEL, body=DATA[MODEL][:4]),
                                        response(MODEL, full=True), response(PROJECTOR)]
        with self.assertRaises(setup.SetupError):
            self.run_setup()
        self.run_setup()
        self.assertEqual((self.dest/MODEL).read_bytes(), DATA[MODEL])

    def test_corrupt_download_keeps_verified_first_file_for_retry(self):
        self.session.get.side_effect = [response(MODEL), response(PROJECTOR, body=b"x"*len(DATA[PROJECTOR])),
                                        response(PROJECTOR)]
        with self.assertRaisesRegex(setup.SetupError, "checksum"):
            self.run_setup()
        self.assertFalse(self.dest.exists())
        self.run_setup()
        self.assertEqual(self.session.get.call_count, 3)

    def test_preserve_incomplete_or_altered_existing_pair(self):
        self.dest.mkdir(parents=True)
        path = self.dest/MODEL
        path.write_bytes(b"my custom file")
        with self.assertRaisesRegex(setup.SetupError, "did not verify"):
            self.run_setup()
        self.session.get.assert_not_called()
        self.assertEqual(path.read_bytes(), b"my custom file")
        path.write_bytes(DATA[MODEL])
        self.session.get.return_value = response(PROJECTOR)
        self.run_setup()
        self.assertEqual(self.session.get.call_count, 1)
        self.assertEqual((self.dest/PROJECTOR).read_bytes(), DATA[PROJECTOR])

    def test_owner_settings_and_other_models_win(self):
        for patch_cfg in (dict(enabled="off"), dict(device="gpu"), dict(model_path="mine"),
                          dict(mmproj_path="mine"), dict(endpoint_url="http://127.0.0.1:9000/v1")):
            saved = json.dumps(dict(json.loads(self.stock), **patch_cfg)).encode()
            self.config.write_bytes(saved)
            self.assertNotIn("ready", self.run_setup())
            self.assertEqual(self.config.read_bytes(), saved)
        self.config.write_bytes(self.stock)
        self.dest.mkdir(parents=True)
        (self.dest/"another.gguf").write_bytes(b"other")
        self.assertIn("Kept", self.run_setup())
        self.session.get.assert_not_called()

    def test_setting_change_during_download(self):
        def changed(url, **kwargs):
            self.config.write_text('{"enabled":"off"}', encoding="utf8")
            return response(MODEL if MODEL in url and PROJECTOR not in url else PROJECTOR)
        self.session.get.side_effect = changed
        with self.assertRaisesRegex(setup.SetupError, "changed"):
            self.run_setup()
        self.assertFalse(self.dest.exists())
        self.assertEqual(setup.vision_worker.load_settings(self.config)["enabled"], "off")

    def test_low_space_and_linked_partial(self):
        with patch.object(setup.shutil, "disk_usage", return_value=Mock(free=1)):
            with self.assertRaisesRegex(setup.SetupError, "free space"):
                self.run_setup()
        self.dest.parent.mkdir()
        saved = self.root/"original"
        saved.write_bytes(b"mine")
        os.link(saved, self.dest.parent/(MODEL+".partial"))
        with self.assertRaisesRegex(setup.SetupError, "links"):
            self.run_setup()
        self.assertEqual(saved.read_bytes(), b"mine")
        self.session.get.assert_not_called()

    def test_wrong_range_oversize_redirect_and_timeout(self):
        self.session.get.return_value = response(MODEL, 1)
        with self.assertRaisesRegex(setup.SetupError, "interrupted"):
            self.run_setup()
        self.session.get.return_value = response(MODEL, body=DATA[MODEL]+b"x")
        with self.assertRaisesRegex(setup.SetupError, "exceeded"):
            self.run_setup()
        self.session.get.return_value = Mock(is_redirect=True, headers={"Location":"https://example.org/file"})
        with self.assertRaisesRegex(RuntimeError, "Unexpected model download"):
            self.run_setup()
        self.assertEqual(self.session.get.call_count, 3)
        with patch.object(setup.requests, "Session") as client:
            c = client.return_value.__enter__.return_value
            c.get.side_effect = setup.requests.Timeout("private diagnostic")
            with self.assertRaisesRegex(setup.SetupError, "connection") as caught:
                setup.setup(self.root, self.messages.append)
            self.assertFalse(c.trust_env)
            self.assertNotIn("private diagnostic", str(caught.exception))
        self.assertFalse(self.dest.exists())

    def test_source_consent_and_optional_failure(self):
        with patch.object(setup, "setup", side_effect=setup.SetupError("offline")) as call:
            setup.offer(self.root, lambda prompt: False)
            call.assert_not_called()
            with contextlib.redirect_stdout(io.StringIO()) as log:
                setup.offer(self.root, lambda prompt: True)
            self.assertIn("retry", log.getvalue())
            call.assert_called_once_with(self.root)


PINNED = dict(setup.FILES)

if __name__ == "__main__":
    unittest.main(verbosity=2)
