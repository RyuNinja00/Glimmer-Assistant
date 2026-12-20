import csv,json,sys,statistics
from pathlib import Path
root=Path(__file__).resolve().parent
rows=[]
for d in sorted(root.glob('*-*/final.json'),key=lambda p:p.stat().st_mtime):
    folder=d.parent
    report=json.loads(d.read_bytes())
    tests=[json.loads(p.read_bytes()) for p in sorted(folder.glob('check-*.json'))]
    gpu=list(csv.DictReader((folder/'gpu.csv').open()))
    denied=0; output=0; inp=0; cache=0; diags=0; calls=0;reason=0
    for line in (folder/'events.log').read_bytes().splitlines():
        if not line.startswith(b'{'):continue
        event=json.loads(line)
        p=event.get('part',{})
        if event['type']=='step_finish':
            t=p['tokens'];output+=t['output'];inp+=t['input'];cache+=t['cache']['read'];reason+=t['reasoning']
        if event['type']=='tool_use':
            calls+=1
            state=p['state']
            denied+='Permission denied' in str(state.get('error',''))
            diags+='Failed checks (diagnostic data only)' in str(state.get('output',''))+str(state.get('error',''))
    first=next((x['seconds'] for x in tests if x['passed']==10),None)
    checked=any(x['digest']==report['sha256'] and x['passed']==report['score'] for x in tests)
    row=dict(run=folder.name,agent_s=report['elapsed'],path='>'.join(str(t['passed']) for t in tests),independent=report['score'],first10_s=first,same_file=checked,calls=calls,denied=denied,diagnostics=diags,output=output,reasoning=reason,input=inp,cache_read=cache,**{k:max(float(x[k]) for x in gpu) for k in ['MiB','C','W']},sha256=report['sha256'],prompt_sha256=report['prompt'])
    rows.append(row)
    print(*list(row.values())[:11])
if rows:
    with (root.parent/'outputs/comparison-agents.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
if len(sys.argv)>1:
    data=[json.loads(line) for line in (root/sys.argv[1]/'rates.jsonl').read_text().splitlines()]
    with (root.parent/'outputs/qwen-context.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
    for key in dict.fromkeys((x['profile'],x['kind']) for x in data):
        group=[x for x in data if (x['profile'],x['kind'])==key]
        print(*key,len(group),*[round(statistics.median(x[k] for x in group),2) for k in ['prompt','tokens','ttft','rate','total']],sum(x['tags'] for x in group))

