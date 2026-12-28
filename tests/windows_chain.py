"""Exercise published signed baselines and a staged Windows payload without touching a registered PC."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work/windows"))
import update


def inventory(root):
    return {p.relative_to(root).as_posix(): update.digest(p.read_bytes())
            for p in root.rglob("*") if p.is_file() and p.name != update.BACKUP}


def checked_previous(folder, exe, manifest):
    assert update.current(folder/"Glimmer.exe") == exe and update.current(folder/"SHA256SUMS") == manifest
    files = update.hashes((folder/"SHA256SUMS").read_bytes())
    assert inventory(folder) == dict(files, **{"Glimmer.exe": exe, "SHA256SUMS": manifest})


def register(folder):
    keep = ["work/studio-install/character.json", "work/studio-install/server.json",
            "work/studio-install/desktop-choice.txt", "outputs/Glimmer-Studio/Research settings.json",
            "outputs/Glimmer-Studio/Memory/user.json", "outputs/Glimmer-Studio/Learning/history.db",
            "outputs/Glimmer-Studio/Inbox/My project/notes.txt", "outputs/Glimmer-Studio/Results/old.bin",
            "Models/chat.gguf", "Models/Vision/vision.gguf", "Models/Vision/mmproj.gguf"]
    for name in keep:
        p = folder/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('{"synthetic":true}', encoding="utf8")
    return set(keep)


def rejected(root, package, restore=False):
    before = inventory(root)
    try:
        update.switch(root, package, restore)
    except (ValueError, zipfile.BadZipFile):
        assert inventory(root) == before
    else:
        raise AssertionError("Expected a conflict without replacement")


def concurrent_edit(root, package, restore):
    """An edit in the middle of the undo list cannot prevent recovery of independent files."""
    snapshot = inventory(root)
    replace = update.replace
    touched = []
    later = b"synthetic edit during the switch"

    def interrupt(path, data):
        replace(path, data)
        touched.append(path)
        if len(touched) == 3:
            touched[1].write_bytes(later)
            raise OSError("simulated failed replacement")

    try:
        with patch.object(update, "replace", interrupt):
            update.switch(root, package, restore)
    except ValueError as exc:
        assert "1 " in str(exc) and "could not be put back" in str(exc), exc
    else:
        raise AssertionError("Missing conflict report")
    name = touched[1].relative_to(root).as_posix()
    assert inventory(root) == {**snapshot, name: update.digest(later)}
    rejected(root, package, restore)
    # Emulate an owner resolving the one conflict. Preserve the new backup for retry.
    if name not in snapshot:
        touched[1].unlink()
    elif restore:
        touched[1].write_bytes((package/name).read_bytes())
    else:
        with zipfile.ZipFile(root/update.BACKUP) as saved:
            touched[1].write_bytes(saved.read(name))
    assert inventory(root) == snapshot


def exercise(stable, public, package):
    checked_previous(stable, update.BASE_EXE, update.BASE_SUM)
    checked_previous(public, update.RC5_EXE, update.RC5_SUM)
    spec = importlib.util.spec_from_file_location("public_rc5_update", public/"work/windows/update.py")
    first = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(first)
    assert first.BACKUP != update.BACKUP
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()/"Independent RC5"
        shutil.copytree(public, root)
        private = register(root)
        for name in update.NEW_SETTINGS:
            (root/name).write_text('{"enabled":"off"}', encoding="utf8")
        kept = private | update.NEW_SETTINGS
        before = inventory(root)
        # A different binary cannot borrow a supported manifest, or vice versa.
        for name in ("Glimmer.exe", "SHA256SUMS", "work/windows/update.py"):
            target = root/name
            original = target.read_bytes()
            target.write_bytes(original+b"edited")
            rejected(root, package)
            assert not (root/update.BACKUP).exists()
            target.write_bytes(original)
        concurrent_edit(root, package, False)
        real = update.replace
        def interrupted(path, content):
            real(path, content)
            if path.name == "SHA256SUMS":
                raise KeyboardInterrupt
        try:
            with patch.object(update, "replace", interrupted):
                update.switch(root, package, False)
        except KeyboardInterrupt:
            assert update.current(root/"Glimmer.exe") == update.RC5_EXE
            assert update.current(root/"SHA256SUMS") == update.current(package/"SHA256SUMS")
        else:
            raise AssertionError("Did not reach interruption")
        update.switch(root, package, False)
        after = inventory(root)
        assert all(after[k] == before[k] for k in kept)
        assert all(after[k] == v for k, v in inventory(package).items() if k not in kept)
        update.switch(root, package, False)
        backup = root/update.BACKUP
        with zipfile.ZipFile(backup) as z:
            assert kept.isdisjoint(z.namelist())
            assert json.loads(z.read(update.DESTINATION))["launcher"] == after["Glimmer.exe"]
        original = backup.read_bytes()
        backup.write_bytes(b"truncated")
        rejected(root, package, True)
        backup.write_bytes(original)
        rejected(root, public, True)
        concurrent_edit(root, package, True)
        print("PASS concurrent edits preserved during upgrade and restore, independent files recovered", flush=True)
        def failed_restore(path, content):
            real(path, content)
            if path.name == "Glimmer.exe" and update.digest(content) == update.RC5_EXE:
                raise OSError("interrupted after final replacement")
        try:
            with patch.object(update, "replace", failed_restore):
                update.switch(root, package, True)
        except OSError:
            assert inventory(root) == after
        else:
            raise AssertionError("Restore did not run")
        update.switch(root, package, True)
        assert inventory(root) == before
        assert update.restored_bridge(root).D == root/"outputs/Glimmer-Studio"
        print("PASS published RC5, mismatches, interrupted upgrade, private state, recovery and exact rollback", flush=True)
        root = Path(tmp).resolve()/"Two upgrades"
        shutil.copytree(stable, root)
        register(root)
        baseline = inventory(root)
        first.switch(root, public, False)
        pilot = inventory(root)
        setting = "outputs/Glimmer-Studio/Vision settings.json"
        assert json.loads((root/setting).read_bytes())["startup_timeout_seconds"] == 45
        assert json.loads((package/setting).read_bytes())["startup_timeout_seconds"] == 120
        update.switch(root, package, False)
        assert update.current(root/setting) == pilot[setting]
        print("PASS existing 45-second setting preserved separately from the new 120-second default", flush=True)
        assert update.current(root/first.BACKUP) == pilot[first.BACKUP]
        update.switch(root, package, True)
        assert inventory(root) == pilot
        first.switch(root, public, True)
        assert inventory(root) == dict(baseline, **{first.BACKUP: pilot[first.BACKUP]})
        print("PASS 1.6.3 -> published RC5 -> candidate -> published RC5 -> 1.6.3", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stable", "public", "package"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    exercise(args.stable.resolve(), args.public.resolve(), args.package.resolve())
