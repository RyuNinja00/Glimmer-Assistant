"""Read public first-launch UI labels only on a new, disposable desktop."""
import os
import time
assert os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_ACTIONS")=="true"
from pywinauto import Desktop,clipboard

desk=Desktop(backend="uia")
def app():
    return next(w for w in desk.windows(visible_only=True)
                if "unsloth" in w.window_text().lower())

def items():
    time.sleep(3)
    return [(c,c.element_info.control_type,c.window_text().strip()) for c in app().descendants() if c.is_visible()]

def click(target,opts):
    for node,typ,label in sorted(opts,key=lambda x:x[1] not in ("Button","MenuItem","Hyperlink")):
        if (label.lower() in (target.lower(),target.lower()+" new") or (target=="Glimmer Workshop" and label.startswith("Glimmer Workshop "))) and node.is_enabled():
            print("Click",typ,target)
            node.click_input()
            return True
    return False

def describe(opts):
    print("Actions",[(typ,label[:40]) for _,typ,label in opts if label and typ in ("MenuItem","Hyperlink","Button","Edit","TabItem")][:35])
    print("Headings",[label[:40] for _,typ,label in opts if label and typ=="Text"][:20])

print("Desktop opened")
w=app()
w.set_focus()
try: w.maximize()
except Exception: print('Leaving window at default size')
assert "inspect_cad" in clipboard.GetData()
controls=items()
describe(controls)
for step in range(8):
    if click("Glimmer Workshop",controls):
        print("PASS favorite visible in desktop")
        describe(items())
        break
    for target in ("Skip for now","Skip","Maybe later","Got it","Assistants","More","Open sidebar","Toggle sidebar","Expand sidebar","Open Assistants"):
        if click(target,controls):break
    else:
        if step==0:
            print("Allow extra time for webview")
            time.sleep(8)
        else: raise AssertionError("No recognized navigation item")
    controls=items()
    describe(controls)
else: raise AssertionError("No Workshop entry visible")
