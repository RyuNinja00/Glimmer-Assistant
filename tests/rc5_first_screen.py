"""Read public first-launch UI labels only on a new, disposable desktop."""
import os
import time
if (not __debug__ or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
        or os.environ.get("GITHUB_REPOSITORY") != "RyuNinja00/Glimmer-Assistant"):
    raise SystemExit("Only run on the disposable Windows runner.")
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
    print("Visible controls",len(opts))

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
            for target in ("Start new chat","Chat","Start chat","Chat with Glimmer Workshop"):
                if click(target,controls):
                    controls=items()
                    describe(controls)
                    break
        question = clipboard.GetData().strip()
        assert "inspect_cad" in question
        for _ in range(6):
            editors = [c for c,typ,label in controls if typ=="Edit" and label=="Message input"]
            if len(editors) == 1:
                break
            controls = items()
        else:
            raise AssertionError("Missing message input for the selected Workshop")
        editors[0].click_input()
        # Keep the insertion point in the editor, not the window chrome.
        from pywinauto.keyboard import send_keys
        import win32clipboard, win32con
        send_keys("^v")
        time.sleep(2)
        # Chromium can expose the label without a UIA text value. Read the
        # editor back independently. A stale input clipboard cannot pass.
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
        finally:
            win32clipboard.CloseClipboard()
        send_keys("^a^c")
        time.sleep(1)
        if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            copied = clipboard.GetData()
            if " ".join(copied.split()) == " ".join(question.split()):
                print("PASS verified first question by copying it back from the editor without sending")
                raise SystemExit(0)
        for _ in range(6):
            controls = items()
            for c,typ,label in controls:
                if typ != "Edit":
                    continue
                values = [label]
                for getter in (lambda control=c: control.iface_value.CurrentValue,
                               lambda control=c: control.iface_text.DocumentRange.GetText(-1)):
                    try:
                        values.append(getter())
                    except Exception:
                        continue
                if any(" ".join(question.split()) in " ".join(str(v).split()) for v in values):
                    print("PASS verified first question in message input without sending")
                    raise SystemExit(0)
        raise AssertionError("Could not verify the clipboard question in the message input")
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
raise AssertionError("No Workshop entry visible")
