"""Owner's picker. Connects a real project folder so approved changes can be applied to it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop as w
import project_apply


def picker():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.withdraw()
    try:
        folder = filedialog.askdirectory(parent=root, title='Choose a project folder to connect to Glimmer', mustexist=True)
        if not folder:
            return
        if not messagebox.askyesno('Glimmer Workshop', f'Copy this project into Glimmer and connect it?\n\n{folder}\n\n'
                                   'Glimmer works on a copy. When you ask it to apply a change, it updates this folder too. '
                                   'It keeps a backup you can undo.', parent=root):
            return
        name = project_apply.link(w, folder)
        messagebox.showinfo('Glimmer Workshop', f'Connected as {name}.\n\nAsk Glimmer: "Map Inbox/{name}".', parent=root)
    except Exception as exc:
        messagebox.showerror('Glimmer Workshop', w.explain(exc), parent=root)
    finally:
        root.destroy()


if __name__ == '__main__':
    picker()
