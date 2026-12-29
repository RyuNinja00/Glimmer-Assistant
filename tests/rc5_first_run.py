"""CI only. Exercise the public release on a disposable Windows runner with no private data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen

if (not __debug__ or os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_REPOSITORY") != "RyuNinja00/Glimmer-Assistant"
        or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"):
    raise SystemExit("Run only on a disposable GitHub-hosted Windows runner.")

from pywinauto import Desktop
home = Path.home()
local = Path(os.environ["LOCALAPPDATA"])
app = local / "GlimmerWorkshop"
desktop = local / "Unsloth Studio (Desktop)" / "unsloth-studio.exe"
studio = home / ".unsloth/studio/unsloth_studio/Scripts/python.exe"
scratch = Path(os.environ["RUNNER_TEMP"])
repo = "https://github.com/RyuNinja00/Glimmer-Assistant"
phase=sys.argv[1]

def fetch(url, name, digest):
    dest = scratch/name
    with urlopen(url,timeout=100) as response, dest.open("xb") as f:
        shutil.copyfileobj(response, f)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest
    print("Download verified",name,dest.stat().st_size)
    return dest

def visible(proc):
    return [win for win in Desktop(backend="win32").windows(process=proc.pid,visible_only=True)
            if win.is_visible() and (win.window_text() or win.class_name() == "#32770")]

def captions(window):
    return [element.window_text() for element in window.children() if element.is_visible() and element.window_text()]

def button(window,label):
    candidates=[c for c in window.children() if c.is_visible() and c.window_text().replace("&","")==label]
    if len(candidates)!=1:
        raise RuntimeError(f"Expected one {label} button, found {len(candidates)}")
    print("Button",label)
    candidates[0].click()

def check_toggle(window, label, expected):
    # WinForms owner-draw returns BM_GETCHECK=0 even when the box is checked.
    # Read the actual accessibility toggle without clicking or forcing the choice.
    option, = [c for c in window.children() if c.window_text().startswith(label)]
    control = Desktop(backend="uia").window(handle=option.handle).wrapper_object()
    value = control.get_toggle_state()
    print("Vision toggle", label, value)
    assert value == expected

def wait_window(proc):
    for _ in range(45):
        for win in visible(proc):
            if win.window_text().startswith("Glimmer Workshop 2.0.0") and win.class_name()!="#32770":
                return win
        time.sleep(1)
    raise RuntimeError("Glimmer did not display the main window")

def ready():
    try:
        with urlopen("http://127.0.0.1:8888/api/health",timeout=2) as r:
            return r.status==200
    except OSError:
        return False

def consoles():
    return {w.handle for w in Desktop(backend="win32").windows(visible_only=True)
            if w.class_name() in ("ConsoleWindowClass","CASCADIA_HOSTING_WINDOW_CLASS")}

def wait_setup(proc,win,first=False):
    last=None
    baseline=consoles()
    new_consoles=set()
    consented=False
    for i in range(1200):
        new_consoles.update(consoles()-baseline)
        if proc.poll() is not None: raise RuntimeError("App exited early")
        for modal in visible(proc):
            if modal.class_name()!="#32770": continue
            msg=" ".join(captions(modal))
            print("Dialog",msg.split("?",1)[0][:200])
            if "using Windows Package Manager?" in msg or "Download Muse-Glimmer" in msg:
                if "using Windows Package Manager?" in msg and os.environ["QUANT"] == "new-pc":
                    assert "Node.js LTS" in msg and "Python 3.12" in msg
                consented |= "using Windows Package Manager?" in msg
                button(modal,"Yes")
            else: raise RuntimeError("Unexpected installer dialog")
        data=captions(win)
        if data!=last:
            print("Progress",[line for line in data if line not in (last or [])])
            last=data
        if "Workshop is ready" in data:
            assert any("All 27 tools found" in t for t in data)
            if first:
                assert any("Qwen vision is ready" in t for t in data)
            print("Additional visible console windows sampled while waiting",len(new_consoles))
            if first and os.environ["QUANT"]=="new-pc": assert consented
            return
        if i%60==0: print("Free GB",round(shutil.disk_usage(home).free/1e9,1))
        time.sleep(1)
    raise RuntimeError("Setup timeout")

def initial():
    assert not any(p.exists() for p in (app, desktop, studio, home/".unsloth"))
    print("Clean application state. Free C GB", round(shutil.disk_usage(home).free/1e9,1))
    print("Preinstalled dependencies", "Node",Path("C:/Program Files/nodejs/node.exe").exists(),
          "Python",shutil.which("python"),"py",shutil.which("py"),"winget",shutil.which("winget"))
    if os.environ["TARGET"] in ("public-rc5", "upgrade"):
        exe=fetch(repo+"/releases/download/workshop-v2.0.0-rc.5/Glimmer.exe","Glimmer.exe",
                  "5ea58503057367ff2fa7b072d82c4a57f820dfdc974f7bf966f83b39b2a714e3")
    else:
        assert os.environ["TARGET"] in ("source", "candidate")
        source = Path("app-source") if os.environ["TARGET"] == "candidate" else Path(".")
        subprocess.run([sys.executable,"-I","-B","work/windows/build.py"],cwd=source,check=True)
        compiled, = (source/"work/launchcheck").glob("build-*/Glimmer.exe")
        exe=scratch/"Glimmer.exe"
        shutil.copyfile(compiled,exe)
        print("Unsigned test build from",subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True).strip())
    proc=subprocess.Popen([exe])
    win=wait_window(proc)
    print("First window",captions(win))
    button(win,"Set up Glimmer")
    time.sleep(2)
    dialog=next(w for w in visible(proc) if w.class_name()=="#32770")
    assert any("Unsloth Studio" in t for t in captions(dialog))
    button(dialog,"No")
    assert not app.exists()
    print("PASS missing prerequisite detected before extraction")
    try:
        with urlopen("https://unsloth.ai/download/windows",timeout=30) as r:
            print("Website link", r.status, r.headers.get("Content-Type"))
    except OSError as exc:
        print("Website link failed",str(exc)[:70])
    win.close()
    proc.wait(timeout=12)


def prerequisite():
    installer=fetch("https://github.com/unslothai/unsloth/releases/download/v0.1.942-beta/Unsloth-Desktop-Windows.exe",
                    "UnslothDesktop.exe","f11d02973922547de39d472d705524947903f266d1133b911c7b3a1af4d0764b")
    subprocess.run([installer,"/S"],timeout=160,check=True)
    print("Unsloth Studio installed",desktop.is_file())
    assert desktop.is_file()


def start_studio():
    # Keep background app streams separate from the CI step log.
    host = subprocess.Popen([desktop], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Unsloth Studio desktop process started", host.pid > 0)
    for _ in range(45):
        for w in Desktop(backend="uia").windows(visible_only=True):
            if "unsloth" not in w.window_text().lower():continue
            buttons=[b for b in w.descendants(control_type="Button") if b.window_text()=="Get Started"]
            if not buttons:continue
            choices=w.descendants(control_type="CheckBox")
            print("Options",[(b.window_text(),b.get_toggle_state()) for b in choices])
            if choices:
                matching=[b for b in choices if "chat only" in b.window_text().lower()]
                if not matching and len(choices)==1 and any("Chat only" in t.window_text() for t in w.descendants(control_type="Text")):
                    matching=choices
                assert len(matching)==1
                expected=int(os.environ["SETUP"]=="chat")
                choice=matching[0]
                if choice.get_toggle_state()!=expected:
                    w.set_focus()
                    choice.click_input()
                    time.sleep(2)
                    check=w.descendants(control_type="CheckBox")
                    assert len(check)==1
                    choice=check[0]
                    print("Selected",choice.window_text(),choice.get_toggle_state())
                assert choice.get_toggle_state()==expected
            elif os.environ["SETUP"]=="chat":
                print("Controls",[(b.element_info.control_type,b.window_text()[:50]) for b in w.descendants() if b.window_text()][:30])
                raise RuntimeError("Chat only choice not found")
            print("Get Started",os.environ["SETUP"])
            buttons[0].click_input()
            time.sleep(3)
            return
        time.sleep(1)
    raise RuntimeError("Get Started was not displayed")


def wait_ready():
    for i in range(600):
        if studio.exists() and ready():
            print("Unsloth Studio ready",i,"seconds")
            return
        if i%15==0:
            print("Launching",i,"Python",studio.is_file(),"free GB",round(shutil.disk_usage(home).free/1e9,1))
            windows=Desktop(backend="uia").windows(visible_only=True)
            for w in windows:
                if "unsloth" in w.window_text().lower():
                    labels=[b.window_text()[:50] for b in w.descendants(control_type="Button")][:12]
                    print("Window",w.window_text()[:50],"Buttons",labels)
                    print("Status",[b.window_text()[:95] for b in w.descendants(control_type="Text") if len(b.window_text())<100][:8])
                    if i>=45 and any(k in labels for k in ["Retry","Try again","Get Started"]):
                        raise RuntimeError("First-run prompt did not advance")
        if i>120 and not studio.exists() and not (home/".unsloth/studio").exists():break
        time.sleep(1)
    raise RuntimeError("Unsloth Studio first run did not reach local chat")


def install():
    exe=scratch/"Glimmer.exe"
    assert not app.exists() and ready()
    env=os.environ.copy()
    if env["QUANT"] == "new-pc":
        # GitHub's throwaway image bundles Node and Python. Use the Windows package
        # manager only in this disposable image. Keep the CI interpreter out of the app's PATH.
        assert os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_ACTIONS")=="true"
        assert os.environ.get("GITHUB_REPOSITORY")=="RyuNinja00/Glimmer-Assistant"
        node=Path("C:/Program Files/nodejs/node.exe")
        for package in ("OpenJS.NodeJS.LTS","OpenJS.NodeJS.22","OpenJS.NodeJS"):
            if not node.exists():break
            subprocess.run(["winget","uninstall","--source","winget","--exact","--id",package,"--silent","--disable-interactivity"],timeout=90,check=False)
        # Some images carry a portable Node distribution with no uninstall record.
        # Preserve it on this VM while testing the same installer against an empty default path.
        if node.exists():
            old=Path("C:/Program Files/nodejs")
            saved=Path("C:/Program Files/GlimmerRunnerNodeBackup")
            assert old.resolve()==old and not old.is_junction() and not old.is_symlink()
            assert saved.resolve()==saved and not saved.exists()
            old.rename(saved)
        assert not node.exists()
        env["PATH"]=os.pathsep.join(p for p in env["PATH"].split(os.pathsep)
            if not any((Path(p)/name).is_file() for name in ("python.exe","py.exe")) or "windowsapps" in p.lower())
        print("Node still present",node.exists(),"WinGet",shutil.which("winget",path=env["PATH"]))
    proc=subprocess.Popen([exe],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    win=wait_window(proc)
    combo=next(c for c in win.children() if c.friendly_class_name()=="ComboBox")
    check_toggle(win, "Include on-demand Qwen vision", 1)
    combo.select(0 if os.environ.get("QUANT") in ("new-pc","IQ4_XS") else 1)
    button(win,"Try again" if "Try again" in captions(win) else "Set up Glimmer")
    wait_setup(proc,win,first=True)
    assert len(list((app/"Models/Vision").glob("*.gguf")))==2
    print("PASS ready")
    assert (app/"work/studio-install/character.json").exists()
    assert (app/"work/studio-install/server.json").exists()
    assert (app/"Glimmer.exe").read_bytes()==exe.read_bytes()
    assert (home/"Desktop/Glimmer Workshop.lnk").exists()
    button(win,"Copy first question")
    from pywinauto import clipboard
    assert "inspect_cad" in clipboard.GetData()
    button(win,"Close")
    proc.wait(timeout=10)


def again():
    os.startfile(str(home/"Desktop/Glimmer Workshop.lnk"))
    time.sleep(3)
    win=next(w for w in Desktop(backend="win32").windows(visible_only=True)
             if w.window_text().startswith("Glimmer Workshop 2.0.0"))
    from pywinauto import Application
    instance=Application().connect(process=win.process_id())
    class Launcher:
        pid=win.process_id()
        def poll(self):
            return None if instance.is_process_running() else 1
    check_toggle(win, "Set up or check Qwen vision", 0)
    button(win,"Start Glimmer")
    wait_setup(Launcher(),win)
    button(win,"Close")
    print("PASS repeat startup from desktop shortcut")


def switch_dialog(exe, undo):
    proc = subprocess.Popen([exe])
    win = wait_window(proc)
    check_toggle(win, "Set up or check Qwen vision", 0)
    button(win, "Restore previous" if undo else "Update Glimmer")
    question = "Restore the previous app" if undo else "Install 2.0.0-rc.6-dev here?"
    answer = "Previous app and tools verified." if undo else "Update verified."
    for expected, choice in [(question, "Yes"), (answer, "OK")]:
        until = time.monotonic()+150
        while time.monotonic() < until:
            for dialog in visible(proc):
                if dialog.class_name() != "#32770":
                    continue
                message = " ".join(captions(dialog))
                if expected not in message:
                    raise RuntimeError("Unexpected switch dialog: "+message[:200])
                button(dialog, choice)
                for _ in range(40):
                    if not dialog.is_visible():
                        break
                    time.sleep(.1)
                break
            else:
                if proc.poll() is not None:
                    raise RuntimeError("Launcher exited before confirmation")
                time.sleep(.5)
                continue
            break
        else:
            raise RuntimeError("Timed out waiting for switch dialog")
    assert proc.wait(timeout=15) == 0


def upgrade():
    """Only run after a real installation on this disposable runner."""
    assert os.environ["TARGET"] == "upgrade" and ready()
    installed = app/"Glimmer.exe"
    old = installed.read_bytes()
    assert hashlib.sha256(old).hexdigest() == "5ea58503057367ff2fa7b072d82c4a57f820dfdc974f7bf966f83b39b2a714e3"
    source = Path("app-source")
    subprocess.run([sys.executable, "-I", "-B", "work/windows/build.py"], cwd=source, check=True)
    exe, = (source/"work/launchcheck").glob("build-*/Glimmer.exe")
    desk = app/"outputs/Glimmer-Studio"
    project = desk/"Inbox"/"Upgrade test.txt"
    with project.open("x") as out:
        out.write("Keep this project.")
    prefs = desk/"Research settings.json"
    prefs.write_text(json.dumps({"safe_search": "moderate"}), encoding="utf8")
    files = [project, prefs, *(app/"work/studio-install"/name for name in
             ("server.json", "character.json", "desktop-choice.txt", "baseline.json", "bridge.bin"))]
    original = [p.read_bytes() for p in files]
    model = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in (app/"Models").rglob("*.gguf")}
    assert len(model) >= 3
    tools = [studio, "-I", "-B", "-u", "tests/rc5_first_tools.py"]
    # Collect each tool result independently. A failed cold start on the
    # public app must not prevent testing the upgrade or the restore.
    failures = []
    def check_tools(stage):
        if subprocess.run(tools, timeout=600, check=False).returncode:
            failures.append(stage)
            print("FAIL tool checks", stage)
    check_tools("public")
    for undo in (False, True):
        subprocess.run([*tools, "--stop-idle"], check=True, timeout=60)
        switch_dialog(exe.resolve(), undo)
        assert installed.read_bytes() == (old if undo else exe.read_bytes())
        assert (app/"Backup-before-2.0.0-rc.6-dev.zip").is_file()
        again()
        if not undo:
            assert (app/"SHA256SUMS").read_bytes() == (source/"SHA256SUMS").read_bytes()
        assert original == [p.read_bytes() for p in files]
        assert model == {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in (app/"Models").rglob("*.gguf")}
        print("PASS graphical", "rollback" if undo else "upgrade", "and unchanged settings, models and registration")
        check_tools("restored" if undo else "upgraded")
    assert not failures, f"Tool checks failed at these stages: {failures}"


def diagnostics():
    print("Free GB",round(shutil.disk_usage(home).free/1e9,1))
    print("Models",[(f.name, f.stat().st_size) for f in (app/"Models").glob("*")])
    print("Checkpoints", {s:(app/s).is_file() for s in ("work/cad-env/Scripts/python.exe",
        "work/tools/node_modules/playwright/cli.js","work/studio-install/server.json","work/studio-install/character.json")})


{"initial":initial,"prerequisite":prerequisite,"studio":start_studio,"ready":wait_ready,"install":install,
 "again":again,"upgrade":upgrade,"diagnostics":diagnostics}[phase]()
