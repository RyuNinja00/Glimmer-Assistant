"""Explicitly selected files only. The model has no access to this picker."""
import os,sys,tempfile,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import workshop as w

def safe_name(name):
    stem=Path(name).stem
    stem=re.sub('[^A-Za-z0-9_. -]','_',stem)
    stem=re.sub(r'\.{2,}','_',stem).strip(' .')[:72].rstrip(' .')
    if not stem or not re.match('[A-Za-z0-9_]',stem):stem='File_'+stem
    return w.clean(stem+Path(name).suffix.lower())
def copy_one(src):
    src=Path(src)
    w.check(src.is_absolute() and not str(src).startswith('\\\\') and src.is_file() and not src.is_symlink() and src.resolve()==src and src.stat().st_nlink==1,'Choose a regular local file')
    box=w.owned(w.BOX)
    w.check(not src.is_relative_to(box),'Already in Inbox')
    ext=src.suffix.lower()
    w.check(ext in w.TEXT|w.DOCS|w.SHAPES and src.name.lower() not in w.RESERVED,'Unsupported file')
    name=safe_name(src.name)
    size=16_000_000 if ext in w.DOCS else 25_000_000 if ext in w.SHAPES else 2_000_000
    with src.open('rb') as f:data=f.read(size+1)
    w.check(len(data)<=size,'File too large')
    if ext in w.TEXT:w.screen(data.decode('utf-8-sig'))
    with tempfile.TemporaryDirectory(dir=box,prefix='.importing-') as td:
        ready=Path(td)/'copy'
        ready.write_bytes(data)
        w.check(ready.read_bytes()==data,'Verification failed')
        for idx in range(1000):
            dest=box/(name if not idx else Path(name).stem+'-'+str(idx+1)+ext)
            if dest.exists():continue
            try:
                if os.name=='nt':ready.rename(dest)
                else:os.link(ready,dest)
                return dest.name
            except FileExistsError:continue
    raise RuntimeError('No free file name')
def picker():
    import tkinter as tk
    from tkinter import filedialog,messagebox
    root=tk.Tk()
    root.withdraw()
    try:
        sources=filedialog.askopenfilenames(parent=root,title='Copy trusted files to Glimmer Workshop Inbox')
        if not sources:return
        if len(sources)>25:
            messagebox.showerror('Glimmer Workshop','Choose up to 25 files at once.',parent=root);return
        report=[]
        for p in sources:
            try:report.append('Inbox/'+copy_one(p))
            except Exception as e:report.append(Path(p).name+' skipped. '+str(e)[:120])
        messagebox.showinfo('Glimmer Workshop','\n'.join(report)+'\n\nAsk Glimmer Workshop about the copied files by name.',parent=root)
    finally:root.destroy()
if __name__=='__main__':picker()
