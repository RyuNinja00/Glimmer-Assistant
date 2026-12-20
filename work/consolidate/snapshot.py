from pathlib import Path
import hashlib,shutil,json,sys
R=Path(__file__).resolve().parent
D=R.parent.parent/'outputs/Glimmer-Studio'
B=R/'prior';S=R/'candidate'
for d in (B,S):d.mkdir(exist_ok=True)
files=[p for p in D.iterdir() if p.is_file()]
for f in files:
    if not (B/f.name).exists():shutil.copy2(f,B/f.name)
    if f.name in ['bridge.py','dependencies.json','controls.py','browser-check.cjs'] and not (S/f.name).exists():shutil.copy2(f,S/f.name)
def sig(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not (R/'prior-files.json').exists():
    (R/'prior-files.json').write_text(json.dumps({p.name:sig(p) for p in files},indent=2))
    (R/'keep.json').write_text(json.dumps({p.relative_to(D).as_posix():sig(p) for top in ['Results','Inbox'] for p in (D/top).rglob('*') if p.is_file()},indent=2))
print(len(files),'files backed up. Preserving',len(json.loads((R/'keep.json').read_bytes())),'files')
