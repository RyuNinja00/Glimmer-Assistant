"""Update and restore a customized folder, using temporary copies only."""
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
               u.DESK+"Research settings.json": b"default", u.DESK+"Run settings.json": b"run",
               u.DESK+"Vision settings.json": b'{"enabled":"off"}'})
    rejected("no registered Glimmer", u.update, old, new)
    private = {"work/studio-install/character.json": b"{}", u.DESK+"Inbox/a.txt": b"mine", u.DESK+"Memory/m.json": b"m",
               u.DESK+"Results/r.txt": b"r", u.DESK+"workshop.py": b"v1 with my edit", u.DESK+"Research settings.json": b'{"safe_search":"moderate"}'}
    private.update({
        "Models/Vision/Qwen3VL-2B-Instruct-Q4_K_M.gguf": b"local model fixture",
        "Models/Vision/mmproj-Qwen3VL-2B-Instruct-F16.gguf": b"local projector fixture",
        u.DESK+"Vision settings.json": b'{"enabled":"auto","device":"cpu","idle_ttl_seconds":300}',
    })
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
    backup, names, edited, kept = u.update(old, new)
    assert kept == []
    after = tree(old)
    assert edited == [u.DESK+"workshop.py"] and after[u.DESK+"workshop.py"] == b"v2" and after[u.DESK+"new_tool.py"] == b"new"
    assert after[u.DESK+"Research settings.json"] == private[u.DESK+"Research settings.json"] and after[u.DESK+"Run settings.json"] == b"run"
    assert all(after[n] == private[n] for n in private if "workshop" not in n) and after["gone.txt"] == b"kept"
    assert u.update(old, new) == (None, [], [], [])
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
# Files the owner edited stay through updates. Only a file changed on both sides is a question.
stamps = (f"20261224-{n:06}" for n in range(100))  # Several updates run within one second here.
with tempfile.TemporaryDirectory() as temp, patch.object(u.time, "strftime", lambda form: next(stamps)):
    base = Path(temp).resolve()
    old = base/"Glimmer"
    v1 = {"run.cmd": b"model=%MODEL%\n", "both.cmd": b"a\nb\n", "eol.md": b"one\ntwo\n", "core.py": b"v1"}
    v2 = v1 | {"both.cmd": b"a\nb2\n", "eol.md": b"one\ntwo\nthree\n", "core.py": b"v2", "mine.txt": b"release"}
    make(old, v1 | {"work/studio-install/character.json": b"{}"})
    for name, body in (("v2", v2), ("v3", v2 | {"core.py": b"v3"}), ("v4", v2 | {"core.py": b"v3", "run.cmd": b"new\n"})):
        make(base/name, body)
    edits = {"run.cmd": b"model=R:/mine.gguf\n", "both.cmd": b"a\nmine\n", "mine.txt": b"my own file"}
    for name, body in (edits | {"eol.md": b"one\r\ntwo\r\n"}).items():
        (old/name).write_bytes(body)
    start, asked = tree(old), []

    def keep(name):
        asked.append(name)
        return True
    backup, names, edited, kept = u.update(old, base/"v2", keep)
    assert sorted(asked) == ["both.cmd", "mine.txt"] and sorted(kept) == sorted(edits) and edited == []
    assert names == ["SHA256SUMS", "core.py", "eol.md"], names
    assert all((old/n).read_bytes() == b for n, b in edits.items()) and (old/"core.py").read_bytes() == b"v2"
    # Rerunning the same download never replaces an edit, and restore leaves kept files alone.
    again = u.update(old, base/"v2")
    assert again[:3] == (None, [], []) and sorted(again[3]) == sorted(edits)
    u.restore(old)
    assert tree(old) == start
    # A later release asks nothing about files it did not change.
    u.update(old, base/"v2", keep)
    asked.clear()
    backup, names, edited, kept = u.update(old, base/"v3", keep)
    assert asked == [] and sorted(kept) == sorted(edits) and names == ["SHA256SUMS", "core.py"]
    # Declining installs the new file, and the backup still brings the edit back.
    backup, names, edited, kept = u.update(old, base/"v4", lambda name: False)
    assert edited == ["run.cmd"] and (old/"run.cmd").read_bytes() == b"new\n"
    u.restore(old, backup)
    assert (old/"run.cmd").read_bytes() == edits["run.cmd"]
    # Without the installed list an edit cannot be told from an older version, so it is replaced and backed up.
    (old/"SHA256SUMS").unlink()
    backup, names, edited, kept = u.update(old, base/"v4", keep)
    assert kept == edited == [] and (old/"run.cmd").read_bytes() == b"new\n"
    u.restore(old, backup)
    assert (old/"run.cmd").read_bytes() == edits["run.cmd"]
merged = u.merge_prompt("A\nB old\nCall me Sam.\n", "A\nB old\n", "A\nB new\n")
assert merged == "A\nB new\n\n"+u.ADDED+"\nCall me Sam."
assert u.merge_prompt(merged, "A\nB new", "A\nB newer") == "A\nB newer\n\n"+u.ADDED+"\nCall me Sam."
assert u.merge_prompt("A\nB old", "A\nB old", "A\nB new") == "A\nB new"
print("PASS source update, kept and declined owner edits, private files, interruption, repeat, restore and prompt merge")
