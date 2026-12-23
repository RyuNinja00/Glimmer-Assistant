"""Update and restore a customized folder, using temporary copies only."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work"))
import source_update as u


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and not p.name.startswith(u.PREFIX)}


def make(root, files):
    for name, body in files.items():
        p = root/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    if "SHA256SUMS" not in files:
        (root/"SHA256SUMS").write_text("".join(f"{u.digest(b)}  {n}\n" for n, b in sorted(files.items())), encoding="utf8")


def rejected(text, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        assert text in str(exc), exc
    else:
        raise AssertionError("Expected refusal: "+text)


with tempfile.TemporaryDirectory() as temp:
    base = Path(temp).resolve()
    old, new = base/"Glimmer", base/"download"
    make(old, {"README.md": b"1", u.DESK+"workshop.py": b"v1", u.DESK+"Research settings.json": b'{"safe_search":"off"}', "gone.txt": b"kept"})
    make(new, {"README.md": b"2", u.DESK+"workshop.py": b"v2", u.DESK+"new_tool.py": b"new",
               u.DESK+"Research settings.json": b"default", u.DESK+"Run settings.json": b"run"})
    rejected("no registered Glimmer", u.update, old, new)
    private = {"work/studio-install/character.json": b"{}", u.DESK+"Inbox/a.txt": b"mine", u.DESK+"Memory/m.json": b"m",
               u.DESK+"Results/r.txt": b"r", u.DESK+"workshop.py": b"v1 with my edit", u.DESK+"Research settings.json": b'{"safe_search":"moderate"}'}
    for name, body in private.items():
        (old/name).parent.mkdir(parents=True, exist_ok=True)
        (old/name).write_bytes(body)
    start = tree(old)
    # An interrupted write puts everything back.
    real, seen = u.put, []

    def flaky(root, name, data):
        seen.append(name)
        if len(seen) == 3:
            raise OSError("interrupted")
        real(root, name, data)
    with patch.object(u, "put", flaky):
        try:
            u.update(old, new)
        except OSError:
            pass
        else:
            raise AssertionError("Expected interruption")
    assert tree(old) == start
    for p in old.glob(u.PREFIX+"*"):
        p.unlink()
    backup, names, edited = u.update(old, new)
    after = tree(old)
    assert edited == [u.DESK+"workshop.py"] and after[u.DESK+"workshop.py"] == b"v2" and after[u.DESK+"new_tool.py"] == b"new"
    assert after[u.DESK+"Research settings.json"] == private[u.DESK+"Research settings.json"] and after[u.DESK+"Run settings.json"] == b"run"
    assert all(after[n] == private[n] for n in private if "workshop" not in n) and after["gone.txt"] == b"kept"
    assert u.update(old, new) == (None, [], [])
    (old/"README.md").write_bytes(b"edited later")
    rejected("Edited since the update", u.restore, old)
    (old/"README.md").write_bytes(b"2")
    u.restore(old)
    assert tree(old) == start
    rejected("No source update backup", u.restore, old)
    (new/"README.md").write_bytes(b"damaged")
    rejected("incomplete or changed", u.update, old, new)
    (old/"Glimmer.exe").write_bytes(b"x")
    rejected("Windows app installation", u.update, old, new)
merged = u.merge_prompt("A\nB old\nCall me Sam.\n", "A\nB old\n", "A\nB new\n")
assert merged == "A\nB new\n\n"+u.ADDED+"\nCall me Sam."
assert u.merge_prompt(merged, "A\nB new", "A\nB newer") == "A\nB newer\n\n"+u.ADDED+"\nCall me Sam."
assert u.merge_prompt("A\nB old", "A\nB old", "A\nB new") == "A\nB new"
print("PASS source update, owner edits, private files, interruption, repeat, restore and prompt merge")
