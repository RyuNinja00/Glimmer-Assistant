"""Update an existing, customized Glimmer folder from this checkout, or put it back.

Run Update Glimmer.cmd from a fresh download of the repository. Every replaced file goes into one
backup first. Files the owner edited are kept unless the release changed them too, and then it asks.
Projects, results, memory, tasks, settings, existing models and credentials are preserved.
Interactive updates can offer to add the optional Qwen pair after the file update.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

PACKAGE = Path(__file__).resolve().parents[1]
DESK = "outputs/Glimmer-Studio/"
# The owner's saved choices. New ones are added, existing ones are left alone.
KEEP = {DESK+n for n in ("Research settings.json", "Vision settings.json", "RAG settings.json", "Run settings.json",
                              "Learning settings.json")}
PREFIX = "Backup-source-"
ADDED = "Owner preferences kept from your previous prompt"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(folder):
    rows = (line.split("  ", 1) for line in (folder/"SHA256SUMS").read_text("utf8").splitlines())
    return {name: sha for sha, name in rows}


def is_release(data, sha):
    """True for the released file, also when Git or an editor only converted its line endings."""
    text = data.replace(b"\r\n", b"\n")
    return sha in (digest(data), digest(text), digest(text.replace(b"\n", b"\r\n")))


def plain(root, name):
    """Bytes of an ordinary file inside root, or None when absent."""
    path = root/name
    require(path.resolve().is_relative_to(root) and not path.is_symlink(), f"{name} is linked elsewhere. Update it by hand")
    if not path.exists():
        return None
    require(path.is_file(), f"{name} is a folder")
    return path.read_bytes()


def put(root, name, data):
    path = root/name
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def check_folder(root):
    require(root.is_dir() and (root/"work/studio-install/character.json").is_file(),
            "That folder has no registered Glimmer Workshop. Choose the folder that contains Start Glimmer.cmd and work")
    require(root != PACKAGE and not root.is_relative_to(PACKAGE) and not PACKAGE.is_relative_to(root),
            "Download the update into a separate folder first")
    require(not (root/"Glimmer.exe").is_file(),
            "That is a Windows app installation. Update it with a newer Glimmer.exe instead")


def write_all(root, wanted, before):
    done = []
    try:
        for name, data in wanted.items():
            require(plain(root, name) == before[name], f"{name} changed during the update")
            done.append(name)
            put(root, name, data)
            require(plain(root, name) == data, f"{name} did not verify")
    except Exception:
        for name in reversed(done):
            put(root, name, before[name])
        raise


def update(root, package=PACKAGE, keep_mine=lambda name: False):
    """Return the backup, the files written, the edited files replaced and the edited files kept.

    keep_mine(name) decides only when both the owner and the release changed a file.
    """
    root = root.resolve()
    check_folder(root)
    new = manifest(package)
    files = {name: (package/name).read_bytes() for name in new}
    bad = [name for name, data in files.items() if digest(data) != new[name]]
    require(not bad, "This download is incomplete or changed: "+", ".join(bad[:4]))
    files["SHA256SUMS"] = (package/"SHA256SUMS").read_bytes()
    try:
        released = manifest(root)
    except (OSError, ValueError):
        released = {}
    before = {name: plain(root, name) for name in files}
    wanted = {name: data for name, data in files.items()
              if before[name] != data and not (name in KEEP and before[name] is not None)}
    # Without the installed release list nobody can tell an edit from an older version.
    edited = [n for n in wanted if released and n != "SHA256SUMS" and before[n] is not None
              and not (n in released and is_release(before[n], released[n]))]
    kept = [n for n in edited if released.get(n) == new[n] or keep_mine(n)]
    for name in kept:
        del wanted[name]
    edited = [n for n in edited if n not in kept]
    if not wanted:
        return None, [], [], kept
    backup = root/(PREFIX+time.strftime("%Y%m%d-%H%M%S")+".zip")
    record = dict(before={n: digest(before[n]) if before[n] is not None else None for n in wanted},
                  after={n: digest(d) for n, d in wanted.items()})
    with zipfile.ZipFile(backup, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr("record.json", json.dumps(record))
        for name in wanted:
            if before[name] is not None:
                z.writestr("files/"+name, before[name])
    with zipfile.ZipFile(backup) as z:
        require(z.testzip() is None and all(z.read("files/"+n) == before[n] for n in wanted if before[n] is not None),
                "The backup did not verify. Nothing was changed")
    write_all(root, wanted, before)
    return backup, sorted(wanted), edited, kept


def restore(root, backup=None):
    root = root.resolve()
    check_folder(root)
    choices = sorted(p for p in root.glob(PREFIX+"*.zip") if not p.name.endswith(".restored.zip"))
    backup = backup or (choices[-1] if choices else None)
    require(backup, "No source update backup in that folder")
    with zipfile.ZipFile(backup) as z:
        record = json.loads(z.read("record.json"))
        old = {n: z.read("files/"+n) if sha else None for n, sha in record["before"].items()}
    require(all(sha is None or digest(old[n]) == sha for n, sha in record["before"].items()), "The backup is damaged")
    now = {n: plain(root, n) for n in old}
    changed = [n for n in old if (digest(now[n]) if now[n] is not None else None) not in (record["after"][n], record["before"][n])]
    require(not changed, "Edited since the update, so nothing was restored: "+", ".join(changed[:4]))
    write_all(root, {n: d for n, d in old.items() if now[n] != d}, now)
    backup.rename(backup.with_suffix(".restored.zip"))
    return sorted(old)


def merge_prompt(saved, old, new):
    """The new prompt, with any lines the owner added or reworded kept at the end, where they win."""
    known = {line.strip() for line in (old+"\n"+new).splitlines()}
    own = [line.rstrip() for line in saved.splitlines() if line.strip() and line.strip() not in known and line.strip() != ADDED]
    return new.strip()+("\n\n"+ADDED+"\n"+"\n".join(own) if own else "")


def helper(root, action):
    command = [sys.executable, "-I", "-B", str(root/DESK/"controls.py"), action]
    done = subprocess.run(command, capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    require(done.returncode == 0, f"Could not {action} the Workshop connector. Open Unsloth Studio, wait for it to finish starting and retry. "
            + (done.stderr.strip().splitlines() or [""])[-1][:200])


def sync_prompt(root, old, ask):
    """Offer the new instructions to the saved favorite. The previous text is kept in a private file."""
    sys.path.insert(0, str(root/DESK))
    import controls
    import requests
    from unsloth_cli.commands import start as studio
    session = requests.Session()
    session.trust_env = False
    session.headers["Authorization"] = "Bearer "+studio._agent_api_key(controls.base, None)
    url = controls.base+"/api/characters/"+controls.read("character.json")["id"]

    def card():
        reply = session.get(url, timeout=15, allow_redirects=False)
        reply.raise_for_status()
        return reply.json()
    before = card()
    require(before.get("name") == "Glimmer Workshop", "Unexpected assistant. The prompt was not changed")
    target = merge_prompt(before["description"], old, (root/DESK/"Instructions.txt").read_text("utf8"))
    if before["description"].strip() == target.strip():
        print("The saved favorite already has these instructions.")
        return
    copy = root/"work/studio-install"/("prompt-"+time.strftime("%Y%m%d-%H%M%S")+".txt")
    copy.write_text(before["description"], encoding="utf8")
    proposal = copy.with_name(copy.stem+"-new.txt")
    proposal.write_text(target, encoding="utf8")
    if not ask("Update the saved favorite's instructions so it knows the new tools? Your own added lines are kept at the end"):
        print("Left the favorite as it was. The proposed text is in", proposal)
        return
    session.patch(url, json={"description": target}, timeout=15, allow_redirects=False).raise_for_status()
    after = card()
    require(after["description"].strip() == target.strip() and after["assistant"] == before["assistant"],
            f"Unsloth Studio did not confirm the new instructions. Paste them yourself from {proposal}")
    print("Favorite updated. The previous instructions are in", copy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--files-only", action="store_true", help="Do not contact Unsloth Studio")
    args = parser.parse_args()

    def ask(text):
        return input(text+" [y/N] ").strip().lower() in ("y", "yes")
    folder = args.folder
    if folder is None:
        import tkinter
        from tkinter import filedialog
        window = tkinter.Tk()
        window.withdraw()
        chosen = filedialog.askdirectory(title="Choose your current Glimmer folder (it contains Start Glimmer.cmd)")
        window.destroy()
        require(chosen, "No folder chosen. Nothing changed")
        folder = Path(chosen)
    root = folder.resolve()
    check_folder(root)
    if not ask(f"{'Restore the previous files in' if args.restore else 'Update'} {root}?"):
        print("Nothing changed.")
        return
    if not args.files_only:
        helper(root, "disable")
    old = (plain(root, DESK+"Instructions.txt") or b"").decode("utf8", "replace")
    try:
        if args.restore:
            print("Restored", len(restore(root)), "files.")
        else:
            listed = (root/"SHA256SUMS").is_file()
            backup, names, edited, kept = update(root, keep_mine=lambda name: not ask(
                f"You edited {name} and this update changes it too. Replace yours with the new one? Yours goes in the backup"))
            if not backup:
                print("Already up to date.")
            else:
                print(f"Updated {len(names)} files. Backup: {backup.name}")
                for name in edited:
                    print("  Replaced", name+", which you had edited. Your version is in the backup.")
                if not listed:
                    print("  This folder had no SHA256SUMS list, so edited files could not be recognized. "
                          "Any you changed are in the backup. The next update will recognize them.")
            for name in kept:
                print("  Kept your edited", name)
    finally:
        if not args.files_only:
            helper(root, "enable")
    if args.files_only:
        return
    if args.restore:
        print("If you accepted new instructions, paste the older prompt-....txt from work/studio-install back into the favorite.")
    else:
        sync_prompt(root, old, ask)
        sys.path.insert(0, str(PACKAGE / "work"))
        from qwen_setup import offer
        offer(root, ask)
    print("Done. Start a new chat with the Glimmer Workshop favorite.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
