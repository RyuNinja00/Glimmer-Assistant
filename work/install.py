"""First-time Windows setup. Run through Install Glimmer.cmd with Unsloth Studio Python."""
import argparse
import contextlib
import io
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

WORK = Path(__file__).resolve().parent
ROOT = WORK.parent
NODE = Path("C:/Program Files/nodejs/node.exe")
CAD = WORK / "cad-env/Scripts/python.exe"
STUDIO = Path.home() / "AppData/Local/Unsloth Studio (Desktop)/unsloth-studio.exe"
PYTHON = [sys.executable, "-I", "-B"]
DESKTOP = False
RECOVERY = ("Workshop records differ between this folder and Unsloth Studio. Use the original "
            "installation and see docs/OPERATIONS.md. Keep the saved files.")


class SetupError(Exception):
    pass


def consent(text):
    if DESKTOP:
        print("CONFIRM " + text, flush=True)
        return input().strip() == "yes"
    return input(text + " [y/N] ").strip().lower() in ("y", "yes")


def run(command, remedy, progress=None, *, cwd=ROOT, **kwargs):
    if DESKTOP:
        kwargs.update(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                      creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        with subprocess.Popen(command, cwd=cwd, **kwargs) as process:
            start = time.monotonic()
            while True:
                try:
                    code = process.wait(timeout=30 if progress else None)
                    break
                except subprocess.TimeoutExpired:
                    print(f"{progress} ({int(time.monotonic() - start)} seconds elapsed)")
            if code:
                raise SetupError(remedy)
    except OSError as exc:
        raise SetupError(remedy) from exc


def python312():
    # The launcher can miss a working per-user install. Avoid the Microsoft Store alias.
    candidates = [CAD, Path.home() / "AppData/Local/Programs/Python/Python312/python.exe",
                  Path("C:/Program Files/Python312/python.exe"), shutil.which("python")]
    commands = [[p] for p in candidates if p and Path(p).is_file()
                and "windowsapps" not in str(p).lower()]
    launcher = shutil.which("py")
    if launcher and "windowsapps" not in launcher.lower():
        commands.append([launcher, "-3.12"])
    for cmd in commands:
        try:
            result = subprocess.run([*cmd, "-I", "-c",
                                     "import sys,venv; sys.exit(sys.version_info[:2] != (3,12) or sys.maxsize < 2**32)"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    creationflags=subprocess.CREATE_NO_WINDOW if DESKTOP else 0)
            if result.returncode == 0:
                return cmd
        except OSError:
            continue
    return None


def prerequisites():
    missing = []
    if not NODE.is_file():
        missing.append(("Node.js LTS", "OpenJS.NodeJS.LTS"))
    python = python312()
    if not python:
        missing.append(("Python 3.12 (64-bit)", "Python.Python.3.12"))
    if missing:
        names = " and ".join(name for name, _ in missing)
        tip = f"Install {names} using the default location, then run setup again. See docs/SETUP.md."
        winget = shutil.which("winget")
        if not winget or not consent(f"Install {names} using Windows Package Manager? Windows may ask for permission."):
            raise SetupError(tip)
        for name, package in missing:
            print("Installing", name)
            flags = ["--disable-interactivity"] if DESKTOP else []
            run([winget, "install", "--exact", "--id", package, "--source", "winget", "--no-upgrade", *flags], tip)
        python = python312()
        if not python or not NODE.is_file():
            raise SetupError(tip)
    return python


def dependencies():
    print("[2/4] Checking Node.js and Python 3.12...")
    python = prerequisites()
    print("Installing the browser tools and Chromium. Downloads can take several minutes.")
    tools = WORK / "tools"
    npm = NODE.parent / "node_modules/npm/bin/npm-cli.js"
    # npm 10 on Windows can look in the launch folder despite --prefix.
    if not npm.is_file():
        raise SetupError("Node.js is missing npm. Install Node.js LTS with npm at the default location and retry.")
    if not (tools / "package.json").is_file():
        raise SetupError("Browser setup files are incomplete. Open Setup help for recovery.")
    run([NODE, npm, "install", "--ignore-scripts", "--no-fund", "--no-audit"],
        "The browser tools could not download. Check your connection and retry. If it persists, "
        "open Setup help and check the Node.js LTS installation.", cwd=tools,
        progress="Downloading browser tools. Keep this window open.")
    run([NODE, tools / "node_modules/playwright/cli.js", "install", "chromium"],
        "Chromium installation failed. Check your connection and free disk space.",
        env=dict(os.environ, PLAYWRIGHT_SKIP_BROWSER_GC="1", PLAYWRIGHT_BROWSERS_PATH=str(Path.home() / "AppData/Local/ms-playwright")))
    print("[3/4] Installing CAD tools in a separate folder. This may take several minutes.")
    if not CAD.exists():
        run([*python, "-I", "-m", "venv", WORK / "cad-env"],
            "Could not create work/cad-env. Check Python 3.12 and folder permissions.")
    run([CAD, "-I", "-c",
         "import sys; assert sys.version_info[:2] == (3,12) and sys.prefix != sys.base_prefix"],
        "The CAD environment is invalid. See the CAD recovery steps in docs/SETUP.md.")
    run([CAD, "-I", "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         "--only-binary=:all:", "-r", ROOT / "outputs/Glimmer-Lab/cad-requirements.txt"],
        "CAD installation failed. Check your internet connection and disk space, then retry.",
        progress="Still installing CAD tools. Keep this window open.")
    print("Testing Chromium, project memory and a sample CAD build in temporary folders...")
    run([*PYTHON, WORK / "learning/check.py", "full"],
        "The local browser or CAD test failed. See docs/SETUP.md before registering.")


def studio():
    import requests
    session = requests.Session()
    session.trust_env = False

    def ready():
        try:
            return session.get("http://127.0.0.1:8888/", timeout=2, allow_redirects=False).status_code == 200
        except requests.RequestException:
            return False

    if not ready() and STUDIO.is_file():
        print("Opening Unsloth Studio. Wait for Unsloth Studio to finish starting.")
        os.startfile(str(STUDIO))
        for _ in range(60):
            if ready():
                break
            time.sleep(1)
    if not ready():
        raise SetupError("Open Unsloth Studio and wait for the local server on port 8888, then retry.")
    sys.path.insert(0, str(WORK))
    if DESKTOP:
        from unsloth_cli.commands import start
        if not start.verify_studio_identity("http://127.0.0.1:8888"):
            raise SetupError("Could not verify Unsloth Studio. Open Unsloth Studio and retry when ready.")
    import studio_admin as admin
    return admin


def registration_state(a):
    """Only resume a matching local registration. Never adopt another folder's IDs."""
    servers = [s for s in a.get(a.MCP) if s["display_name"] == a.NAME or s["url"] == a.bridge.URL + "/mcp"]
    cards = [c for c in a.get(a.CHAR)["characters"] if c["name"] == a.NAME]
    server = a.T / "server.json"
    card = a.T / "character.json"
    if (servers and not server.exists()) or (cards and not card.exists()):
        raise SetupError("Glimmer Workshop already exists in Unsloth Studio. Use Start Glimmer.cmd in its original folder.")
    if server.exists():
        if (len(servers) != 1 or servers[0]["id"] != a.read(server)["id"]
                or servers[0]["display_name"] != a.NAME or servers[0]["url"] != a.bridge.URL + "/mcp"
                or not (a.T / "bridge.bin").is_file() or not (a.T / "baseline.json").is_file()):
            raise SetupError(RECOVERY)
        if not servers[0]["is_enabled"]:
            raise SetupError("Workshop is disabled. Use Enable Workshop.cmd in outputs/Glimmer-Studio if desired.")
    if card.exists():
        if not server.exists() or len(cards) != 1 or cards[0]["id"] != a.read(card)["id"]:
            raise SetupError(RECOVERY)
        return "installed"
    if (a.D / "Workshop assistant.json").exists():
        raise SetupError(RECOVERY)
    return "connected" if server.exists() else "new"


def check_port(a):
    if (a.T / "bridge.bin").is_file() and a.bridge.probe():
        return
    try:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 18871))
    except OSError as exc:
        raise SetupError("Port 18871 is busy. Check for an existing Workshop. Leave unknown processes running.") from exc


def current_project_tools(tools):
    """Check cached map, read, patch, receipt, CAD, page, browser, vision and RAG descriptors before reusing a connector."""
    schemas = {t["name"]: (t.get("inputSchema") or {}).get("properties", {}) for t in tools}
    return ("files" in schemas.get("read_file", {})
              and ({"start_line", "end_line"} <= schemas.get("patch_copy", {}).keys()
                   or ("patch_copy" not in schemas and "snapshot" in schemas.get("import_github", {})
                       and "handoffs_only" in schemas.get("resume_project", {})
                       and "scope" in schemas.get("project_memory", {}) and len(schemas)==22))
              and {"any_of", "cursor", "full"} <= schemas.get("project_map", {}).keys()
              and "full" in schemas.get("revise_project", {})
              and {"screenshots", "vision_question"} <= schemas.get("test_page", {}).keys()
              and "vision_question" in schemas.get("inspect_cad", {})
              and {"preview", "vision_question"} <= schemas.get("build_cad", {}).keys()
              and {"image_count", "start_image", "vision_question", "vision_detail", "allow_duplicates", "load_page_images"} <= schemas.get("browser_read", {}).keys()
              and {"file", "files", "question", "mode", "detail", "action"} <= schemas.get("inspect_image", {}).keys()
              and {"folder", "query", "project", "mode", "action"} <= schemas.get("search_project", {}).keys()
              and {"commands", "timeout_seconds", "input_text", "edits"} <= schemas.get("run_project", {}).keys()
              and {"folder", "action", "project"} <= schemas.get("apply_project", {}).keys()
              and {"goal", "steps", "done", "lesson"} <= schemas.get("track_task", {}).keys()
              and {"repository", "ref"} <= schemas.get("import_github", {}).keys())


def installed_tools(a, health):
    """Refresh a stale listing once, only after checking registration and launching our helper."""
    from requests import HTTPError
    sid = a.read(a.T / "server.json")["id"]
    server = a.MCP + sid
    try:
        tools = a.get(server + "/tools")
    except HTTPError as exc:
        response = exc.response
        if response is None or response.status_code != 409 or "refresh" not in response.text.casefold():
            raise
    else:
        # Cached descriptors can be stale after a source update or restart
        # too. A Windows app backup is unrelated to the connector's cache.
        try:
            health.check_tools(tools)
        except RuntimeError:
            pass  # Missing, extra or duplicate tool names. Refresh once.
        else:
            if current_project_tools(tools):
                return
    print("Refreshing the saved Workshop tool list in Unsloth Studio...")
    if not a.req("POST", server + "/refresh").get("ok"):
        raise SetupError("Unsloth Studio could not refresh Workshop. Retry from the installed app.")
    try:
        tools = a.get(server + "/tools")
    except HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 409:
            raise SetupError("The tool list is still unavailable. Restart Unsloth Studio and try again.") from exc
        raise
    health.check_tools(tools)
    if not current_project_tools(tools):
        raise SetupError("Unsloth Studio still lists the older tools. Restart Windows and retry.")


def register(a, health):
    state = registration_state(a)
    before = a.profile()
    if not before.get("active_model"):
        raise SetupError("Load a local model in Unsloth Studio, then run setup again.")
    if state == "installed":
        print("Already installed here. Checking the saved Workshop without changing settings.")
        a.bridge.launch()
        installed_tools(a, health)
        if not (a.D / "Workshop assistant.json").exists():
            print("The private export is missing. Back up your assistant in Unsloth Studio.")
    else:
        check_port(a)
        for name in ("Inbox", "Results"):
            folder = a.D / name
            folder.mkdir(exist_ok=True)
            if folder.resolve() != folder or folder.is_junction():
                raise SetupError(f"Use an ordinary local folder for {name}.")
        print("Connecting Workshop to Unsloth Studio and checking tool discovery...")
        # The admin CLI prints raw diagnostic fields. Keep those out of setup output.
        with contextlib.redirect_stdout(io.StringIO()):
            a.inventory()
            if state == "new":
                a.connect()
            else:
                a.bridge.launch()
            sid = a.read(a.T / "server.json")["id"]
            refreshed = a.req("POST", a.MCP + sid + "/refresh")
            if not refreshed.get("ok"):
                raise SetupError("Unsloth Studio could not refresh Workshop. Check the connector and retry here.")
            if registration_state(a) != "connected":
                raise SetupError(RECOVERY)
            health.check_tools(a.get(a.MCP + sid + "/tools"))
            a.setup()
        if registration_state(a) != "installed" or not a.active().get("favorite"):
            raise SetupError(RECOVERY)
    health.check()
    if a.profile() != before:
        raise SetupError("The loaded model or profile changed during registration. Check Unsloth Studio before starting a chat.")


def main(dependencies_only=False, selection=None):
    if not __debug__ or sys.version_info < (3, 13) or not Path(sys.executable).with_name("pythonw.exe").is_file():
        raise SetupError("Run Install Glimmer.cmd with an initialized Unsloth Studio installation (Python 3.13 or newer).")
    print("[1/4] Checking Unsloth Studio components...")
    run([*PYTHON, "-c", "from mcp.server.mcpserver import MCPServer; "
         "import tkinter,venv,ensurepip,win32crypt,requests,psutil,lxml,pymupdf,ddgs,urllib3,certifi,uvicorn,starlette,docx; "
         "from unsloth_cli.commands import start as s; assert callable(s._agent_api_key) and callable(s._model_status)"],
        "Unsloth Studio components are missing or incompatible. Let Unsloth Studio finish setup. See docs/SETUP.md.")
    installed = (WORK / "studio-install/character.json").exists()
    if dependencies_only or not installed:
        print("Checking the original release files...")
        run([*PYTHON, ROOT / "tests/verify_release.py"],
            "Release check failed. Check the files above against a clean copy. Keep existing installations.")
    if not dependencies_only:
        print("Checking Unsloth Studio for an existing Workshop...")
        a = studio()
        import health
        state = registration_state(a)
        if state != "installed":
            check_port(a)
        if selection == "current" and not a.profile().get("active_model"):
            raise SetupError("Select one of the two Glimmer downloads here, or load a model in Unsloth Studio and retry.")
    if dependencies_only or not installed:
        dependencies()
    if dependencies_only:
        print("[4/4] Dependencies verified. Unsloth Studio registration was skipped.")
        return
    print("[4/4] Verifying the model and Workshop in Unsloth Studio...")
    if selection:
        import windows_model
        windows_model.ensure(a, ROOT, selection, consent)
    elif not a.profile().get("active_model"):
        input("In Unsloth Studio, load a local GGUF model. When it can answer a chat, press Enter here. ")
    register(a, health)
    print("\nWorkshop is ready. In Unsloth Studio open More > Assistants > Glimmer Workshop.")
    print("Start a new chat and ask: Use inspect_cad to measure the original tray lid height in Z.")
    if not selection:
        print("Expect 5.2 mm. Next time, double-click Start Glimmer.cmd.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dependencies-only", action="store_true", help="Skip Unsloth Studio API access and registration")
    parser.add_argument("--desktop", choices=["current","IQ4_XS","IQ3_XXS"], help="Windows app progress and confirmation protocol")
    args = parser.parse_args()
    DESKTOP = bool(args.desktop)
    try:
        main(args.dependencies_only, args.desktop)
        # The graphical launcher's checkbox handles desktop downloads separately.
        if not args.desktop and not args.dependencies_only:
            sys.path.insert(0, str(WORK))
            from qwen_setup import offer
            offer(ROOT, consent)
    except (KeyboardInterrupt, EOFError):
        sys.exit("Stopped. Run setup again from this same folder to continue.")
    except (SetupError, RuntimeError) as exc:
        sys.exit(str(exc))
    except AssertionError:
        sys.exit("Unsloth Studio did not confirm the connector or assistant. Check the saved entries "
                 "and follow docs/OPERATIONS.md before retrying.")
    except Exception as exc:
        sys.exit(f"Setup could not finish ({type(exc).__name__}). Check Unsloth Studio and folder permissions. "
                 "Retry from this folder. If it persists see docs/OPERATIONS.md.")
