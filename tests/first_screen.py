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
        text=" ".join(label.lower().split())
        match=text in (target.lower(),target.lower()+" new")
        if target=="Assistants" and typ=="MenuItem" and text=="assistants new assistant":match=True
        if target=="Glimmer Workshop":match |= text.startswith("glimmer workshop ") or "glimmer workshop" in text and typ in ("Hyperlink","ListItem")
        if match and node.is_enabled():
            print("Click",typ,target)
            if target=="Assistants" and typ=="MenuItem":
                node.click_input(coords=(42,node.rectangle().height()//2))
            else:
                node.click_input()
            return True
    return False

def describe(opts):
    print("Actions",[(typ,label[:40]) for _,typ,label in opts if label and typ in ("MenuItem","Hyperlink","Button","Edit","TabItem")][:60])
    print("Headings",[label[:40] for _,typ,label in opts if label and typ=="Text"][:20])

print("Desktop opened")
w=app()
w.set_focus()
try: w.maximize()
except Exception: print('Leaving window at default size')
assert "inspect_cad" in clipboard.GetData()
opened=False
for step in range(9):
    controls=items()
    describe(controls)
    labels={label for _,_,label in controls}
    if "Welcome to Unsloth" in labels or "Your name" in labels:
        assert click("Skip setup",controls) or click("Close",controls)
        continue
    if click("Skip tour",controls) or click("Skip",controls) or click("Got it",controls):continue
    if click("Glimmer Workshop",controls):
        print("PASS favorite visible in desktop after onboarding")
        controls=items()
        describe(controls)
        if not any(typ=="Edit" and label=="Message input" for _,typ,label in controls):
            for target in ("Chat","Start chat","Chat with Glimmer Workshop"):
                if click(target,controls):
                    controls=items()
                    describe(controls)
                    break
        for control,typ,label in controls:
            if typ=="Edit" and label=="Message input":
                control.click_input()
                app().type_keys("^v")
                time.sleep(2)
                print("Pasted the clipboard into Message input without sending")
                break
        break
    if click("Assistants",controls):
        opened=True
        continue
    if opened:
        if step==5:
            print("Refresh the assistant list")
            app().type_keys("^r")
            opened=False
        continue
    if click("More",controls) or click("Open sidebar",controls) or click("Expand sidebar",controls):continue
    time.sleep(4)
else: raise AssertionError("No Workshop entry visible")
