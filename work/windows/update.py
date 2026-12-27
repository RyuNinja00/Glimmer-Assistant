"""Offline file switch between the signed Windows 1.6.3 install and this candidate.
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
BACKUP = "Backup-1.6.3.zip"
NEW_SETTINGS = {f"outputs/Glimmer-Studio/{feature} settings.json" for feature in ("Learning", "RAG", "Run", "Vision")}
KEPT = "preserved-setting-names.txt"
STUDIO = "http://127.0.0.1:8888"
STABLE_TOOLS = set("list_files read_file summarize_csv calculate check_fit inspect_cad tray_report build_cad "
                   "stage_code patch_copy save_handoff find_handoffs github_snapshot project_map revise_project "
                   "test_page resume_project deep_research shop_compare browser_read project_memory".split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hashes(manifest):
    rows = [line.split("  ", 1) for line in manifest.decode().splitlines()]
    return {name: sha for sha, name in rows}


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
            and root != package and not package.is_relative_to(root), "Check the installation path.")
    require(current(root/"work/studio-install/character.json"), "Finish the previous installation first.")
    backup = root/BACKUP
    exists = current(backup) is not None
    require(exists or not restore, "No matching backup here.")
    preserved = set()
    if exists:
        with zipfile.ZipFile(backup) as saved:
            old_sum = saved.read("SHA256SUMS")
            if KEPT in saved.namelist():
                preserved = NEW_SETTINGS.intersection(saved.read(KEPT).decode("utf8").splitlines())
    else:
        require(current(root/"SHA256SUMS") == BASE_SUM and current(root/"Glimmer.exe") == BASE_EXE,
                "Only the original signed Glimmer 1.6.3 download can be updated here.")
        old_sum = (root/"SHA256SUMS").read_bytes()
    require(digest(old_sum) == BASE_SUM, "The backup manifest differs from 1.6.3.")
    new_sum = (package/"SHA256SUMS").read_bytes()
    old, new = hashes(old_sum), hashes(new_sum)
    require(old.keys() <= new.keys(), "This update cannot remove existing release files.")
    # A changed factory default must never replace the owner's saved preference.
    preference = "outputs/Glimmer-Studio/Research settings.json"
    names = sorted(name for name in new if name != preference and new[name] != old.get(name))
    names += ["SHA256SUMS", "Glimmer.exe"]
    old.update({"SHA256SUMS": BASE_SUM, "Glimmer.exe": BASE_EXE})
    new.update({"SHA256SUMS": digest(new_sum), "Glimmer.exe": current(package/"Glimmer.exe")})
    require(new["Glimmer.exe"], "The new launcher is missing.")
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
                if preserved:
                    saved.writestr(KEPT, "\n".join(sorted(preserved)))
                for name in names:
                    if name in old:
                        saved.write(root/name, name)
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
            replace(path, source.get(name))
            touched.append(name)
            require(current(path) == target.get(name), "Update verification failed.")
    except Exception:
        for name in reversed(touched):
            path = root/name
            if current(path) == target.get(name):
                replace(path, previous.get(name) if before[name] == old.get(name) else candidate[name])
        raise


def restored_bridge(root):
    """Use the original helper only after checking the signed release and saved backup."""
    require(root.is_absolute() and root.resolve() == root and not root.is_junction()
            and current(root/"Glimmer.exe") == BASE_EXE and current(root/"SHA256SUMS") == BASE_SUM
            and current(root/BACKUP), "Expected a restored 1.6.3 installation.")
    files = hashes((root/"SHA256SUMS").read_bytes())
    script = "outputs/Glimmer-Studio/bridge.py"
    require(current(root/script) == files[script], "Restored helper differs from 1.6.3.")
    spec = importlib.util.spec_from_file_location("restored_bridge", root/script)
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    return bridge


def reconcile(root, bridge, call):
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
    require(result.get("ok") and result.get("tool_count") == len(STABLE_TOOLS), "Refresh incomplete.")
    tools = call(servers+sid+"/tools")
    require(len(tools) == len(STABLE_TOOLS) and {t["name"] for t in tools} == STABLE_TOOLS,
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

            return reconcile(root, bridge, call)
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
                raise ValueError("Workshop is running or its port is busy. Restart Windows and reopen the download before starting Workshop.")
            switch(root, Path(__file__).resolve().parents[2], action != "update")
    # Release the port before starting the restored helper. A failed refresh
    # must never undo completed file recovery or claim that tools are ready.
    if action in ("restore-desktop", "refresh"):
        note = refresh_restored(root)
        if note:
            print(note, file=sys.stderr)
            return 21  # Dedicated desktop status. Python also uses 2 for startup errors.
        print("Verified 21 restored tools.")
    return 0


if __name__ == "__main__":
    try:
        action, folder = sys.argv[1:]
        sys.exit(main(action, Path(folder)))
    except ValueError as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("Could not switch releases. Keep the folder and backup. Close other apps and retry from the same download.")
