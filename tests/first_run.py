"""CI only. Exercise the public release on a disposable Windows runner with no private data."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.request import urlopen

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("Run only on a disposable GitHub-hosted Windows runner.")

from pywinauto import Desktop
home = Path.home()
local = Path(os.environ["LOCALAPPDATA"])
app = local / "GlimmerWorkshop"
desktop = local / "Unsloth Studio (Desktop)" / "unsloth-studio.exe"
studio = home / ".unsloth/studio/unsloth_studio/Scripts/python.exe"
scratch = Path(os.environ["RUNNER_TEMP"])
repo = "https://github.com/RyuNinja00/Glimmer-Assistant"
assert not any(p.exists() for p in (app, desktop, studio, home/".unsloth"))
print("Clean application state. Free C GB", round(shutil.disk_usage(home).free/1e9,1))
print("Preinstalled dependencies", "Node",Path("C:/Program Files/nodejs/node.exe").exists(),
      "Python",shutil.which("python"),"py",shutil.which("py"),"winget",shutil.which("winget"))

def fetch(url, name, digest):
    dest = scratch/name
    with urlopen(url,timeout=100) as response, dest.open("xb") as f:
        shutil.copyfileobj(response, f)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest
    print("Download verified",name,dest.stat().st_size)
    return dest

def visible(proc):
    return [win for win in Desktop(backend="win32").windows(process=proc.pid,visible_only=True)
            if win.is_visible() and win.window_text()]

def captions(window):
    return [element.window_text() for element in window.children() if element.is_visible() and element.window_text()]

def button(window,label):
    candidates=[c for c in window.children() if c.is_visible() and c.window_text().replace("&","")==label]
    if len(candidates)!=1:
        raise RuntimeError(f"Expected one {label} button, found {len(candidates)}")
    print("Button",label)
    candidates[0].click()

def wait_window(proc):
    for _ in range(45):
        for win in visible(proc):
            if win.window_text()=="Glimmer Workshop" and win.class_name()!="#32770":
                return win
        time.sleep(1)
    raise RuntimeError("Glimmer did not display the main window")

def ready():
    try:
        with urlopen("http://127.0.0.1:8888/api/health",timeout=2) as r:
            return r.status==200
    except OSError:
        return False

def wait_setup(proc,win):
    last=None
    for i in range(1200):
        if proc.poll() is not None: raise RuntimeError("App exited early")
        for modal in visible(proc):
            if modal.class_name()!="#32770": continue
            msg=" ".join(captions(modal))
            print("Dialog",msg[:280])
            if "using Windows Package Manager?" in msg or "Download Muse-Glimmer" in msg:
                button(modal,"Yes")
            else: raise RuntimeError("Unexpected installer dialog")
        data=captions(win)
        if data!=last:
            print("View",str(data)[:1100])
            last=data
        if "Workshop is ready" in data:
            return
        if i%60==0: print("Free GB",round(shutil.disk_usage(home).free/1e9,1))
        time.sleep(1)
    raise RuntimeError("Setup timeout")

readme=urlopen("https://raw.githubusercontent.com/RyuNinja00/Glimmer-Assistant/main/README.md",timeout=30).read().decode()
url=re.search(r"\[Download Glimmer for Windows\]\((https:[^)]+)\)",readme)[1]
assert url.startswith(repo+"/releases/download/")
exe=fetch(url,"Glimmer.exe","ddc66dde91f75d674247221d81d5ba68fcea3a75caf93cb332bca454a9219bfa")
proc=subprocess.Popen([exe])
win=wait_window(proc)
print("First window",captions(win))
button(win,"Set up Glimmer")
time.sleep(2)
dialog=next(w for w in visible(proc) if w.class_name()=="#32770")
assert any("Unsloth Desktop" in t for t in captions(dialog))
button(dialog,"No")
assert not app.exists()
print("PASS missing prerequisite detected before extraction")
try:
    with urlopen("https://unsloth.ai/download/windows",timeout=30) as r:
        print("Website link", r.status, r.headers.get("Content-Type"))
except OSError as exc:
    print("Website link failed",str(exc)[:70])
installer=fetch("https://github.com/unslothai/unsloth/releases/download/v0.1.940-beta/Unsloth-Desktop-Windows-x64.exe",
                "UnslothDesktop.exe","d7c9009192e66ca7c17283dca76de3e955d017ae6beef4c44410ad45998fe562")
subprocess.run([installer,"/S"],timeout=160,check=True)
print("Unsloth Desktop installed",desktop.is_file())
assert desktop.is_file()
host=subprocess.Popen([desktop])
for i in range(720):
    if studio.exists() and ready():break
    if i%30==0:
        print("Starting Unsloth Desktop",i,"seconds", "Python ready",studio.exists(),"process",host.poll(),
              "windows",[w.window_text()[:60] for w in visible(host)][:3],
              "free GB",round(shutil.disk_usage(home).free/1e9,1))
    time.sleep(1)
else:
    raise RuntimeError("Unsloth Desktop first run did not reach local chat")
print("Unsloth Studio ready")
combo=next(c for c in win.children() if c.friendly_class_name()=="ComboBox")
combo.select(1)
button(win,"Try again" if "Try again" in captions(win) else "Set up Glimmer")
wait_setup(proc,win)
print("PASS ready")
assert (app/"work/studio-install/character.json").exists()
assert (app/"work/studio-install/server.json").exists()
assert (app/"Glimmer.exe").read_bytes()==exe.read_bytes()
assert (home/"Desktop/Glimmer Workshop.lnk").exists()
button(win,"Copy first question")
button(win,"Close")
proc.wait(timeout=10)
proc=subprocess.Popen([app/"Glimmer.exe"])
win=wait_window(proc)
button(win,"Start Glimmer")
wait_setup(proc,win)
print("PASS repeat startup")
