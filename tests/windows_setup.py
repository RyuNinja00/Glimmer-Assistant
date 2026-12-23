"""Offline checks for profile selection, consent, downloads and preservation."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work"))
import windows_model as model
import install

DATA = b"GGUF fixture bytes"
NAME = "Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS"


def fails(fn, reason):
    try:
        fn()
    except (RuntimeError, install.SetupError) as exc:
        assert reason in str(exc), str(exc)
    else:
        raise AssertionError(reason)


def reply(block, offset=0):
    result = Mock(is_redirect=False, status_code=206)
    result.headers = {"Content-Range": f"bytes {offset}-{len(DATA)-1}/{len(DATA)}"}
    result.iter_content.return_value = [block]
    result.__enter__ = lambda self: self
    result.__exit__ = lambda *args: None
    return result


def check(root):
    # A clean Windows profile running npm 10.9.9 ignored the old --prefix argument.
    tools = root/"work/tools"
    tools.mkdir(parents=True)
    (tools/"package.json").write_text("{}")
    node = root/"node/node.exe"
    npm = node.parent/"node_modules/npm/bin/npm-cli.js"
    npm.parent.mkdir(parents=True)
    npm.touch()
    with patch.object(install,"WORK",tools.parent), patch.object(install,"NODE",node), \
         patch.object(install,"prerequisites",return_value=["python"]), patch.object(install,"run") as run:
        install.dependencies()
        call = run.call_args_list[0]
        assert call.kwargs["cwd"] == tools and call.args[0][:3] == [node,npm,"install"]
        assert "--ignore-scripts" in call.args[0]
        npm.unlink()
        fails(install.dependencies,"missing npm")
    assert model.FILES["IQ4_XS"][0] == 15218454464
    assert model.FILES["IQ3_XXS"][0] == 11142406592
    fixture = {"IQ4_XS": (len(DATA), sha256(DATA).hexdigest())}
    session = Mock()
    folder = root/"Models"
    fetch = lambda: model.download(folder, "IQ4_XS", session)
    session.get.return_value = Mock(is_redirect=True, headers={"Location":"https://huggingface.co.example.org/file"})
    fails(fetch, "Unexpected model download")
    assert session.get.call_count == 1
    admin = Mock()
    ask = Mock(return_value=False)
    ensure = lambda: model.ensure(admin, root, "IQ4_XS", ask)
    admin.profile.return_value = {"active_model":"already loaded"}
    ensure()
    ask.assert_not_called()
    admin.profile.return_value = {}
    fails(ensure, "declined")
    fails(lambda: model.ensure(admin,root,"current",ask), "Load a model")
    admin.req.assert_not_called()
    with patch.dict(model.FILES,fixture):
        session.get.return_value = reply(DATA[:4])
        fails(fetch, "interrupted")
        session.get.return_value = reply(DATA[-2:], 10)
        fails(fetch,"resume")
        session.get.return_value = reply(DATA[4:],4)
        target = fetch()
        assert session.get.call_args.kwargs["headers"]["Range"] == "bytes=4-"
        assert target.read_bytes() == DATA
        session.get.reset_mock()
        assert fetch() == target
        session.get.assert_not_called()
        target.write_bytes(b"x"*len(DATA))
        fails(ensure, "check failed")
        admin.req.assert_not_called()
        target.write_bytes(DATA)
        admin.profile.side_effect = [{}, {"active_model":"just loaded"}]
        ensure()
        admin.req.assert_not_called()
        admin.profile.side_effect = [{}, {}, {"active_model":NAME, "context_length":49152}]
        ensure()
        admin.req.assert_called_once_with("POST", "/api/inference/load", json=model.options(target))
        prof = admin.req.call_args.kwargs["json"]
        assert prof["gpu_memory_mode"]=="auto" and "gpu_layers" not in prof
        assert prof["max_seq_length"]==49152 and prof["cache_type_kv"]=="q8_0"
        assert prof["disable_vision"] and prof["n_parallel"]==1
        # A PC that cannot fit 48K tries 32K and 16K, then reports the problem.
        import requests
        admin.req.reset_mock()
        admin.req.side_effect = [requests.HTTPError("no fit"), requests.HTTPError("no fit"), None]
        admin.profile.side_effect = [{}, {}, {"active_model":NAME, "context_length":16384}]
        ensure()
        assert [c.kwargs["json"]["max_seq_length"] for c in admin.req.call_args_list] == [49152, 32768, 16384]
        admin.req.side_effect = requests.HTTPError("no fit")
        admin.profile.side_effect = [{}, {}]
        fails(ensure, "could not load")
        admin.req.side_effect = None
        admin.profile.side_effect = [{}, {}, {"active_model":"different"}]
        fails(ensure,"confirm")
    with patch.object(install,"DESKTOP",True), patch("builtins.input",side_effect=["no","yes"]):
        assert not install.consent("fixture") and install.consent("fixture")
    print("PASS consent, model preservation, redirects, interruption, resume, checksum, load and mismatch")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp).resolve())
