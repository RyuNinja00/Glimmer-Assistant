"""Exercise updates against isolated, extracted copies of both Windows releases."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work/windows"))
import update


def files(folder):
    return {p.relative_to(folder).as_posix():update.digest(p.read_bytes())
            for p in folder.rglob("*") if p.is_file() and p.name != update.BACKUP}


def exercise(previous, package):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()/"Glimmer Workshop"
        shutil.copytree(previous, root)
        sample = ["work/studio-install/character.json", "work/studio-install/reddit.bin",
                  "outputs/Glimmer-Studio/Inbox/original.txt", "outputs/Glimmer-Studio/Memory/test.json",
                  "Models/Vision/Qwen3VL-2B-Instruct-Q4_K_M.gguf", "Models/Vision/mmproj-Qwen3VL-2B-Instruct-F16.gguf",
                  "outputs/Glimmer-Studio/Results/sample.txt","outputs/Glimmer-Studio/Research settings.json"]
        for name in sample:
            p = root/name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(b'{"safe_search":"off"}')
        before = files(root)
        preference = root/sample[-1]
        assert json.loads((package/sample[-1]).read_bytes()) == {"safe_search":"off"}
        target = root/"outputs/Glimmer-Studio/workshop.py"
        content = target.read_bytes()
        target.write_bytes(content+b"# custom")
        try:
            update.switch(root, package, False)
        except ValueError:
            assert target.read_bytes() == content+b"# custom" and not (root/update.BACKUP).exists()
        else:
            raise AssertionError("Would overwrite owner changes")
        target.write_bytes(content)
        real = update.replace
        attempted = []
        def fail_once(path, data):
            attempted.append(path)
            if len(attempted) == 4:
                raise OSError("simulated interruption")
            real(path, data)
        with patch.object(update, "replace", fail_once):
            try:
                update.switch(root, package, False)
            except OSError:
                assert len(attempted) == 7 and files(root) == before
            else:
                raise AssertionError("Failed write did not stop update")
        with zipfile.ZipFile(root/update.BACKUP) as z:
            assert not set(sample).intersection(z.namelist())
        update.switch(root, package, False)
        update.switch(root, package, False)
        after = files(root)
        assert all(after[k] == before[k] for k in sample)
        assert all(after[k] == sha for k,sha in files(package).items() if k not in sample)
        update.switch(root, package, True)
        assert files(root) == before
        assert update.restored_bridge(root).D == root/"outputs/Glimmer-Studio"
        helper = root/"outputs/Glimmer-Studio/bridge.py"
        saved_helper = helper.read_bytes()
        helper.write_bytes(saved_helper+b"# locally edited")
        try:
            update.restored_bridge(root)
        except ValueError as exc:
            assert "helper differs" in str(exc)
        else:
            raise AssertionError("An edited helper cannot be started by the recovery check")
        helper.write_bytes(saved_helper)
        assert files(root) == before
        for mode in ("on", "moderate"):
            setting=json.dumps({"safe_search":mode},indent=4).encode()
            preference.write_bytes(setting)
            update.switch(root,package,False)
            assert preference.read_bytes()==setting
            update.switch(root,package,True)
            assert preference.read_bytes()==setting
        # New settings may have been edited since the upgrade or kept from
        # another installation. Restoring 1.6.3 must leave those values intact.
        modes = {"Vision": b'{"enabled":"off"}', "Learning": b'{"enabled":"off"}',
                 "RAG": b'{"enabled":"off"}', "Run": b'{"enabled":"off"}'}
        update.switch(root, package, False)
        for label, data in modes.items():
            (root/f"outputs/Glimmer-Studio/{label} settings.json").write_bytes(data)
        for restore in (True, False, True):
            update.switch(root, package, restore)
            for label, data in modes.items():
                assert (root/f"outputs/Glimmer-Studio/{label} settings.json").read_bytes() == data
        # A setting may predate the first update and match its default.
        another = root.parent/"Separate copy"
        shutil.copytree(previous, another)
        saved = another/sample[0]
        saved.parent.mkdir(exist_ok=True, parents=True)
        saved.write_bytes(b"{}")
        prior = "outputs/Glimmer-Studio/Vision settings.json"
        (another/prior).write_bytes((package/prior).read_bytes())
        expected = files(another)
        update.switch(another, package, False)
        with zipfile.ZipFile(another/update.BACKUP) as z:
            assert prior not in z.namelist()
        update.switch(another, package, True)
        assert files(another) == expected
        print("PASS owner edits, failed write recovery, upgrade, repeat, private settings and byte-for-byte rollback")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    exercise(args.previous.resolve(), args.package.resolve())
