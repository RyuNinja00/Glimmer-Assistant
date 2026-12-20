import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import D
sys.path.insert(0,str(D))
import bring_files as b
from tkinter import Tk,filedialog,messagebox
from unittest.mock import patch
ui=Tk();ui.withdraw();print('Tcl/Tk',ui.tk.call('info','patchlevel'));ui.destroy()
with patch.object(filedialog,'askopenfilenames',return_value=()),patch.object(messagebox,'showinfo') as info:
    b.picker()
    assert not info.called
print('Dialog initialization and simulated cancel passed')
