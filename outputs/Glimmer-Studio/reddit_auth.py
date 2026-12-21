"""Local-only DPAPI credential store for optional read-only Reddit OAuth. Never exposed as an MCP tool."""
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORE = ROOT.parent.parent / "work/studio-install/reddit.bin"


def save(client_id, client_secret, contact):
    import win32crypt
    client_id, client_secret = client_id.strip(), client_secret.strip()
    contact = contact.strip().removeprefix("/u/").removeprefix("u/")
    if not all(re.fullmatch(r"[A-Za-z0-9_-]{1,256}", v) for v in (client_id, client_secret, contact)):
        raise ValueError("Enter your app ID, secret and Reddit username without spaces.")
    payload = json.dumps(dict(client_id=client_id, client_secret=client_secret,
                              user_agent=f"windows:glimmer-workshop:v2.0.0-rc.1 (by /u/{contact})")).encode()
    STORE.parent.mkdir(parents=True, exist_ok=True)
    if STORE.parent.resolve() != STORE.parent:
        raise ValueError("Use the original local settings directory.")
    blob = win32crypt.CryptProtectData(payload, "Glimmer Workshop Reddit OAuth", None, None, None, 1)
    tmp = tempfile.NamedTemporaryFile(dir=STORE.parent, delete=False)
    try:
        with tmp:
            tmp.write(blob)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, STORE)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def load():
    import win32crypt
    if STORE.resolve() != STORE or STORE.stat().st_nlink != 1 or STORE.stat().st_size > 16384:
        raise ValueError("Invalid local settings")
    return json.loads(win32crypt.CryptUnprotectData(STORE.read_bytes(), None, None, None, 1)[1])


def clear():
    if STORE.parent.resolve() != STORE.parent:
        raise ValueError("Unexpected settings directory")
    STORE.unlink(missing_ok=True)


def main():
    import tkinter as tk
    from tkinter import ttk, messagebox
    window = tk.Tk()
    window.title("Glimmer Workshop | Optional Reddit access")
    frame = ttk.Frame(window, padding=18)
    frame.pack()
    ttk.Label(frame, wraplength=440, text="Use only your own approved confidential Reddit app. "
              "After a public robots denial, Glimmer can request a thread from the Reddit API. "
              "Your username identifies the app to Reddit. Never enter a personal password.").grid(
                  row=0, columnspan=2, pady=10)
    fields = []
    for i, label in enumerate(("App client ID", "App secret", "Contact username"), 1):
        ttk.Label(frame, text=label).grid(row=i, column=0, sticky="w")
        field = ttk.Entry(frame, width=36, show="*" if i == 2 else "")
        field.grid(row=i, column=1, pady=4)
        fields.append(field)
    status = tk.StringVar(value="Saved locally. Access unverified." if STORE.is_file() else "Off")
    ttk.Label(frame, textvariable=status).grid(row=4, columnspan=2, pady=12)

    def change(remove):
        try:
            if remove:
                if not messagebox.askyesno("Remove settings", "Remove local Reddit app credentials?"):
                    return
                clear()
            else:
                save(*(f.get() for f in fields))
            for field in fields:
                field.delete(0, tk.END)
            status.set("Off" if remove else "Saved for this Windows user. Access unverified.")
        except ValueError as exc:
            messagebox.showerror("Check settings", str(exc))
        except Exception:
            messagebox.showerror("Settings unavailable", "Check the installation folder and Windows account.")

    ttk.Button(frame, text="Remove", command=lambda: change(True)).grid(row=5, column=0)
    ttk.Button(frame, text="Save locally", command=lambda: change(False)).grid(row=5, column=1)
    window.mainloop()


if __name__ == "__main__":
    main()
