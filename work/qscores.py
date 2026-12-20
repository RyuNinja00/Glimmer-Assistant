from pathlib import Path
import csv,json,hashlib,statistics,zipfile
w=Path(__file__).parent
o=w.parent/'outputs'
rows=[]
data=list(csv.DictReader((o/'comparison-agents.csv').open()))
for r in data:
    name=r['run']
    if '64-' not in name:continue
    folder=w/name
    f=json.loads((folder/'final.json').read_bytes())
    box=name.startswith('box')
    base=next(x for x in data if x['run']==('box' if box else 'dry')+'64-control1')
    assert r['prompt_sha256']==base['prompt_sha256']
    seq=[]
    for p in sorted(folder.glob('check-*.json')):
        chk=json.loads(p.read_bytes())
        if not seq or seq[-1]['digest']!=chk['digest']:seq.append(chk)
    if not box and seq and seq[0]['digest']!=hashlib.sha256((w/'DryBox-original/index.html').read_bytes()).hexdigest():
        seq.insert(0,dict(passed=3))
    capped=seq[min(3,len(seq)-1)]['passed'] if seq else 0
    r['score_by_limit']=capped
    r['repair_count']=max(0,len(seq)-1)
    r['within_limit_pass']=int(capped==10 and int(r['independent'])==10 and r['same_file']=='True' and not f.get('incomplete') and len(seq)<=4)
    r['status']='stopped loop' if not f['sha256'] else 'output limit' if f.get('limit') else 'stopped loop' if f.get('incomplete') else 'over budget' if len(seq)>4 else 'complete'
    print(name,r['agent_s'],capped,r['independent'],r['repair_count'],r['status'],r['denied'],r['reasoning'],r['within_limit_pass'])
    rows.append(r)
with (o/'Qwen-vs-Glimmer.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
for d in ('qcompare','qfast','qreview'):
    if not (w/d).exists():continue
    a=[x for x in csv.DictReader((w/d/'samples.csv').open()) if x['profile']=='65536-auto-0-auto-q8_0']
    if a:print(d,min(float(x['free_ram_GiB']) for x in a),min(float(x['commit_available_GiB']) for x in a),max(float(x['MiB']) for x in a),max(float(x['C']) for x in a),max(float(x['W']) for x in a))

