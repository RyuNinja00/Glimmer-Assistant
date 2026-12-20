from pathlib import Path
import csv,json,statistics,hashlib,zipfile
w=Path(__file__).resolve().parent
o=w.parent/'outputs'
rows=[]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f in sorted(w.glob('dry64h-*/final.json'),key=lambda f:f.stat().st_mtime):
    d=f.parent
    r=json.loads(f.read_bytes())
    assert r['prompt']==digest(w/'DryBox-original/TEXT-PROMPT.txt')
    assert digest(d/'verify.cjs')==digest(w/'DryBox-original/verify.cjs')
    assert digest(d/'index.html')==r['sha256']
    checks=[json.loads(p.read_bytes()) for p in sorted(d.glob('check-*.json'))]
    seq=[]
    for c in checks:
        if not seq or seq[-1]['digest']!=c['digest']:seq.append(c)
    assert seq[0]['digest']==digest(w/'DryBox-original/index.html')
    tools=denied=reads=chars=out=reason=inp=cache=diag=full=0
    for line in (d/'events.log').read_bytes().splitlines():
        if not line.startswith(b'{'):continue
        e=json.loads(line);p=e.get('part',{})
        if e['type']=='step_finish':
            t=p['tokens'];out+=t['output'];reason+=t['reasoning'];inp+=t['input'];cache+=t['cache']['read']
        if e['type']=='tool_use':
            tools+=1;state=p['state'];v=state.get('output','') or ''
            denied+='Permission denied' in str(state.get('error'))
            if p['tool']=='read':
                reads+=1;chars+=len(v);full+=len(v)>37000
            diag+='Failed checks (diagnostic data only)' in v
    gpu=list(csv.DictReader((d/'gpu.csv').open()))
    wh=sum((float(a['W'])+float(b['W']))*(float(b['seconds'])-float(a['seconds']))/7200 for a,b in zip(gpu,gpu[1:]))
    ok=r['score']==10 and r['verifier_exit']==0 and seq[-1]['digest']==r['sha256'] and len(seq)<=4
    row=dict(condition=d.name.split('diag')[1][:-1],run=d.name[-1],seconds=r['elapsed'],first10=next((c['seconds'] for c in checks if c['passed']==10),None),scores='>'.join(str(c['passed']) for c in checks),independent=r['score'],accepted=ok,repairs=len(seq)-1,tools=tools,denied=denied,reads=reads,read_chars=chars,large_reads=full,input=inp,cache_read=cache,output=out,reasoning=reason,diagnostic_calls=diag,peak_MiB=max(int(x['MiB']) for x in gpu),gpu_Wh=round(wh,2),sha256=r['sha256'])
    rows.append(row)
    print(*list(row.values())[:-1])
if rows:
    with (o/'DryBox-harness.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
for key in dict.fromkeys(x['condition'] for x in rows):
    group=[r for r in rows if r['condition']==key]
    print(key,*[round(statistics.mean(r[field] for r in group),2) for field in ['seconds','tools','read_chars','input','gpu_Wh']])
