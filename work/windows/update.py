"""Offline file switch between a known published Windows app and this candidate.
Run from the downloaded launcher's private extraction, never the install being changed.
The desktop can also reconcile the local tool cache after a successful restore.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import socket
import sys
import tempfile
import zipfile

BASE_EXE = "36fd152fc579b07fc7ad366c6c73dce1c0b641a1e3ba934181b6f332d2025652"
BASE_SUM = "9c3dd86b25d69190a1ce40232bf5fe31ede408d0e7f851cbe272d607ce9a0216"
RC5_EXE = "5ea58503057367ff2fa7b072d82c4a57f820dfdc974f7bf966f83b39b2a714e3"
RC5_SUM = "48858706f2e7f1d3873a1f0bf49af06d712d25d177d4bb941fc8bb56f366b81a"
RC52_EXE = "a910f4f07529d37816df9acd4fa44e1efc626f3995f842bd84588c7bdc68c61b"
RC52_SUM = "bd622ce70e0fa644e9a8f5de08d1262fccc26ff654378d5b654a03ddec231fe2"
# One immutable predecessor list per build. Add a pair only after verifying
# both files against a published signed payload. Never infer a version by name.
BUILD = "2.0.0-rc.6-dev"
BACKUP = "Backup-before-" + BUILD + ".zip"
DESTINATION = "target.json"
NEW_SETTINGS = {f"outputs/Glimmer-Studio/{feature} settings.json" for feature in ("Learning", "RAG", "Run", "Vision")}
KEPT = "preserved-setting-names.txt"
STUDIO = "http://127.0.0.1:8888"
STABLE_TOOLS = set("list_files read_file summarize_csv calculate check_fit inspect_cad tray_report build_cad "
                   "stage_code patch_copy save_handoff find_handoffs github_snapshot project_map revise_project "
                   "test_page resume_project deep_research shop_compare browser_read project_memory".split())
RC5_TOOLS = STABLE_TOOLS | {"inspect_image", "search_project", "run_project", "apply_project", "track_task", "import_github"}
RELEASES = {BASE_EXE: (BASE_SUM, STABLE_TOOLS), RC5_EXE: (RC5_SUM, RC5_TOOLS),
            RC52_EXE: (RC52_SUM, RC5_TOOLS)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hashes(manifest):
    rows = {}
    seen = {"sha256sums", "glimmer.exe", BACKUP.casefold(), DESTINATION, KEPT}
    for line in manifest.decode().splitlines():
        sha, _, name = line.partition("  ")
        require(re.fullmatch("[0-9a-f]{64}", sha) and name and name.casefold() not in seen
                and not any(c in name for c in ":\\\0") and not Path(name).is_absolute()
                and all(part and part not in (".", "..") and part == part.rstrip(". ")
                        for part in name.split("/")), "Invalid file list in this build.")
        rows[name] = sha
        seen.add(name.casefold())
    require(rows, "Empty file list.")
    return rows


def current(path):
    require(path.resolve() == path and not path.is_symlink() and not path.is_junction(),
            "Use an ordinary local installation folder without links.")
    if not path.exists():
        return None
    require(path.is_file() and path.stat().st_nlink == 1,
            "A release file has been replaced or linked. Keep this installation.")
    return digest(path.read_bytes())


def replace(path, data):
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def switch(root, package, restore):
    require(root.is_absolute() and root.resolve() == root and not root.is_junction()
            and package.resolve() == package and not root.is_relative_to(package)
            and not package.is_relative_to(root), "Check the installation path.")
    require(current(root/"work/studio-install/character.json"), "Finish the previous installation first.")
    backup = root/BACKUP
    exists = current(backup) is not None
    require(exists or not restore, "No matching backup here.")
    launcher = current(package/"Glimmer.exe")
    new_digest = current(package/"SHA256SUMS")
    require(launcher and new_digest, "The installer is incomplete.")
    destination = {"launcher": launcher, "manifest": new_digest}
    preserved = set()
    if exists:
        with zipfile.ZipFile(backup) as saved:
            require(len(saved.namelist()) == len(set(saved.namelist())) and DESTINATION in saved.namelist()
                    and json.loads(saved.read(DESTINATION)) == destination,
                    "Use the exact download that made this backup.")
            old_sum = saved.read("SHA256SUMS")
            previous_exe = digest(saved.read("Glimmer.exe"))
            if KEPT in saved.namelist():
                preserved = NEW_SETTINGS.intersection(saved.read(KEPT).decode("utf8").splitlines())
    else:
        previous_exe = current(root/"Glimmer.exe")
        require(previous_exe in RELEASES and current(root/"SHA256SUMS") == RELEASES[previous_exe][0],
                "Use an original supported Glimmer app. Keep this installation and check Setup help.")
        old_sum = (root/"SHA256SUMS").read_bytes()
    require(previous_exe in RELEASES and digest(old_sum) == RELEASES[previous_exe][0],
            "The original app and file list do not match a published release.")
    new_sum = (package/"SHA256SUMS").read_bytes()
    require(digest(new_sum) == new_digest, "The installer changed during verification.")
    old, new = hashes(old_sum), hashes(new_sum)
    require(old.keys() <= new.keys(), "This update cannot remove existing release files.")
    # A changed factory default must never replace the owner's saved preference.
    preference = "outputs/Glimmer-Studio/Research settings.json"
    names = sorted(name for name in new if name != preference and new[name] != old.get(name)
                   and not (name in NEW_SETTINGS and name in old))
    names += ["SHA256SUMS", "Glimmer.exe"]
    old.update({"SHA256SUMS": digest(old_sum), "Glimmer.exe": previous_exe})
    new.update({"SHA256SUMS": new_digest, "Glimmer.exe": launcher})
    before = {}
    for name in names:
        require((package/name).resolve().is_relative_to(package) and current(package/name) == new[name],
                "The new package did not verify.")
        path = root/name
        value = current(path)
        # Leave user-created settings alone, even on rollback. Remove only
        # pristine factory defaults first installed by this upgrade.
        if name in NEW_SETTINGS and name not in old and value is not None:
            if not exists or name in preserved or value != new[name]:
                preserved.add(name)
                continue
        require(value == old.get(name) or (exists and value == new[name]),
                "An installed file differs from the releases. Keep your changes and see Setup help.")
        before[name] = value
    names = list(before)
    if not exists:
        # Exclusive creation and verification precede the first replacement.
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as temp:
            temp_path = Path(temp.name)
        try:
            with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as saved:
                saved.writestr(DESTINATION, json.dumps(destination))
                if preserved:
                    saved.writestr(KEPT, "\n".join(sorted(preserved)))
                for name in names:
                    if name in old:
                        saved.write(root/name, name)
            with zipfile.ZipFile(temp_path) as check:
                require(all(digest(check.read(n)) == old[n] for n in names if n in old),
                        "Backup did not verify. No program files changed.")
            with temp_path.open("r+b") as stream:
                os.fsync(stream.fileno())
            temp_path.rename(backup)
        finally:
            temp_path.unlink(missing_ok=True)
    with zipfile.ZipFile(backup) as saved:
        previous = {n: saved.read(n) for n in names if n in old}
    require(all(digest(data) == old[name] for name, data in previous.items()),
            "The backup could not be verified.")
    candidate = {n: (package/n).read_bytes() for n in names}
    require(all(digest(data) == new[n] for n, data in candidate.items()), "Package changed during verification.")
    target, source = (old, previous) if restore else (new, candidate)
    touched = []
    try:
        for name in names:
            if before[name] == target.get(name):
                continue
            path = root/name
            require(current(path) == before[name], "A release file changed during the update.")
            touched.append(name)
            replace(path, source.get(name))
            require(current(path) == target.get(name), "Update verification failed.")
    except Exception as exc:
        conflicts = 0
        for name in reversed(touched):
            path = root/name
            try:
                value = current(path)
                if value == before[name]:
                    continue
                if value != target.get(name):
                    conflicts += 1
                    continue
                replace(path, previous.get(name) if before[name] == old.get(name) else candidate[name])
                conflicts += current(path) != before[name]
            except (ValueError, OSError):
                conflicts += 1
        if conflicts:
            noun = "file" if conflicts == 1 else "files"
            raise ValueError(f"Switch paused. {conflicts} {noun} could not be put back. Keep the backup and retry from the same download after closing other apps.") from exc
        raise


def restored_bridge(root):
    """Use the original helper only after checking the signed release and saved backup."""
    require(root.is_absolute() and root.resolve() == root and not root.is_junction()
            and current(root/BACKUP), "Expected a restored Windows installation.")
    launcher = current(root/"Glimmer.exe")
    require(launcher in RELEASES and current(root/"SHA256SUMS") == RELEASES[launcher][0],
            "Expected a restored release.")
    with zipfile.ZipFile(root/BACKUP) as saved:
        require(digest(saved.read("Glimmer.exe")) == launcher and
                digest(saved.read("SHA256SUMS")) == RELEASES[launcher][0], "Backup and release differ.")
    files = hashes((root/"SHA256SUMS").read_bytes())
    script = "outputs/Glimmer-Studio/bridge.py"
    require(current(root/script) == files[script], "Restored helper differs from the original release.")
    for name, sha in files.items():
        if name.endswith((".py", ".cjs")):
            require(current(root/name) == sha, "Restored helper differs from the original release.")
    spec = importlib.util.spec_from_file_location("restored_bridge", root/script)
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    return bridge


def reconcile(root, bridge, call, expected=STABLE_TOOLS):
    """Refresh only the existing, enabled registration. Do not change permissions or the favorite."""
    state = root/"work/studio-install"
    for name in ("character.json", "server.json", "bridge.bin", "baseline.json"):
        require(current(state/name), "Incomplete registration.")
    saved = json.loads((state/"server.json").read_bytes())
    cid = json.loads((state/"character.json").read_bytes())["id"]
    sid = saved["id"]
    require(all(re.fullmatch(r"[a-zA-Z0-9_-]+", ident) for ident in (cid, sid)), "Unexpected record ID.")
    title = "Glimmer Workshop"
    url = bridge.URL+"/mcp"
    servers = "/api/mcp/servers/"
    matches = [row for row in call(servers) if row["display_name"] == title or row["url"] == url]
    require(len(matches) == 1 and matches[0]["id"] == sid and matches[0]["url"] == url
            and matches[0]["display_name"] == saved["display_name"] == title, "Check the saved connector.")
    if not matches[0]["is_enabled"] or matches[0].get("disabled_tools"):
        return "Workshop or individual tools are disabled. Settings were left unchanged."
    card = call("/api/characters/"+cid)
    require(card["name"] == title and card["assistant"]["mcpServers"] == [sid]
            and card["assistant"]["mcpTools"], "Check the saved assistant.")
    bridge.launch()
    require(bridge.probe(), "Restored helper did not start.")
    result = call(servers+sid+"/refresh", "POST")
    require(result.get("ok") and result.get("tool_count") == len(expected), "Refresh incomplete.")
    tools = call(servers+sid+"/tools")
    require(len(tools) == len(expected) and {t["name"] for t in tools} == expected,
            "Unexpected tool list.")
    return ""


def refresh_restored(root):
    """The backup is usable offline. Report discovery separately from the file transaction."""
    try:
        bridge = restored_bridge(root)
        import requests
        from unsloth_cli.commands import start
        if not start.verify_studio_identity(STUDIO):
            return "Open Unsloth Studio and wait for chat."
        with requests.Session() as session:
            session.trust_env = False
            session.headers["Authorization"] = "Bearer "+start._agent_api_key(STUDIO, None)

            def call(path, method="GET"):
                response = session.request(method, STUDIO+path, allow_redirects=False, timeout=25)
                require(response.status_code == 200, "Could not check registration.")
                return response.json()

            return reconcile(root, bridge, call, RELEASES[current(root/"Glimmer.exe")][1])
    except Exception:
        return "Check your saved Workshop connector and assistant in Unsloth Studio."


def main(action, root):
    require(action in ("restore", "update", "restore-desktop", "refresh"), "Choose Update or Restore.")
    if action != "refresh":
        with socket.socket() as guard:
            guard.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                guard.bind(("127.0.0.1", 18871))
            except OSError:
                raise ValueError("Workshop is running or its port is busy. Restart Windows and reopen the download before starting Workshop.") from None
            switch(root, Path(__file__).resolve().parents[2], action != "update")
    # Release the port before starting the restored helper. A failed refresh
    # must never undo completed file recovery or claim that tools are ready.
    if action in ("restore-desktop", "refresh"):
        note = refresh_restored(root)
        if note:
            print(note, file=sys.stderr)
            return 21  # Dedicated desktop status. Python also uses 2 for startup errors.
        print("Verified the restored tool list.")
    return 0


if __name__ == "__main__":
    try:
        action, folder = sys.argv[1:]
        sys.exit(main(action, Path(folder)))
    except ValueError as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("Could not switch releases. Keep the folder and backup. Close other apps and retry from the same download.")
