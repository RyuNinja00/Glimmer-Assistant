from pathlib import Path
import json,hashlib,shutil
U=Path(__file__).resolve().parent;D=U.parent.parent/'outputs/Glimmer-Studio'
A=U/'prior';N=U/'new'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,record):p.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    for d in (A,N):d.mkdir(exist_ok=True)
    assert not (U/'prior.json').exists()
    files=[p for p in D.iterdir() if p.is_file()]+list((D/'Recovery').glob('*.cmd'))
    for p in files:
        dest=A/p.relative_to(D)
        dest.parent.mkdir(exist_ok=True)
        shutil.copy2(p,dest)
    save(U/'prior.json',{p.relative_to(D).as_posix():sha(p) for p in files})
    save(U/'existing.json',{p.relative_to(D).as_posix():sha(p) for top in ('Results','Inbox') for p in (D/top).rglob('*') if p.is_file()})
    print('saved',len(files),'Workshop files and',len(load(U/'existing.json')),'original hashes')
