import sys,json,tempfile,os,hashlib,subprocess
from pathlib import Path
w=Path(__file__).resolve().parent
o=w.parent/'outputs'
sys.path.insert(0,str(o/'Glimmer-Lab'))
import lab
def replay(f):
    g=lab.Guard()
    for line in f.read_bytes().splitlines():
        if not line.startswith(b'{'):continue
        reason=g.feed(json.loads(line))
        if reason:return [g.calls,reason]
    return [g.calls,'pass']
logs={}
for p in sorted(w.glob('*/events.log')):
    if (p.parent/'final.json').exists():logs[p.parent.name]=replay(p)
for k,v in logs.items():
    if v[1]!='pass':print(k,*v)
print('total',len(logs))
t=Path(tempfile.mkdtemp(dir=w))
lab.STATE=t/'db';src=t/'src';src.mkdir()
dest=src/'kit';dest.mkdir()
note=dest/'fit.md';note.write_text('originalnumber 35')
(src/'secret.json').write_text('privatepassword')
(src/'vendor').mkdir();(src/'vendor'/'a.py').write_text('foo')
(src/'main.py').write_text('def render_vent(): pass')
db,now=lab.refresh(src);assert set(now)=={'main.py','kit/fit.md'}
assert lab.search(db,'render vent')[0][0]=='main.py'
with db:db.execute('insert into notes values(?,?,?,?)',('size','originalnumber','kit/fit.md',now['kit/fit.md']))
db.close()
db,now=lab.refresh(src);assert 'originalnumber' in lab.brief(db,now,'')
note.write_text('newnumber 42')
db,now=lab.refresh(src);assert 'stale' in lab.brief(db,now,'') and not lab.search(db,'originalnumber')
note.rename(dest/'change.md')
db,now=lab.refresh(src);assert lab.search(db,'newnumber')[0][0]=='kit/change.md' and len(now)==2
other=t/'other';other.mkdir()
db,now=lab.refresh(other);assert not lab.search(db,'newnumber') and 'size' not in lab.brief(db,now,'')
print('catalog tests passed')
fake=t/'loop.py'
fake.write_text("""import time,json,sys
sys.stdin.read()
for i in range(20):
 print(json.dumps(dict(type='tool_use',part=dict(tool='read',state=dict(status='error',input=dict(path=str(i)),error='Permission denied')))),flush=True);time.sleep(.05)
time.sleep(35)
""")
result=lab.supervise([sys.executable,str(fake)],other,'test',os.environ.copy(),10)
assert result['calls']==6 and result['reason']=='six consecutive tool errors'
print(result)
(o/'Glimmer-Lab'/'replay.json').write_text(json.dumps(dict(archived=logs,live_synthetic=result),indent=2))
