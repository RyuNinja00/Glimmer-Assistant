from local_studio import *
import time,json,requests,statistics,random,sys,subprocess,threading
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/sys.argv[1]
out.mkdir()
s=status()
assert s['context_length']==49152 and s['gpu_layers']==53 and s['cache_type_kv']=='q8_0' and 'Glimmer' in s['active_model']
orig=dict(model_path=s['model_identifier'],**studio._resident_runtime_payload(s,{}))
if orig['model_path'].startswith('ref:'):
    orig['gguf_variant']=s['gguf_variant']
else:
    assert orig['model_path'].lower().endswith('.gguf')
(out/'original.json').write_text(json.dumps(orig))
def load(ctx,b=None,kv='q8_0',spec='off'):
    p=dict(orig,speculative_type=spec,max_seq_length=ctx,cache_type_kv=kv)
    if b:p.update(n_ubatch=b)
    studio._http_json('POST',base+'/api/inference/load',key,p,timeout=240,error='reload failed')
    a=status()
    cfg={k:a.get(k) for k in ('context_length','gpu_layers','parallel_slots','cache_type_kv','requested_n_ubatch','disable_vision','speculative_type')}
    print(cfg,flush=True)
    assert a['active_model']==s['active_model'] and a['context_length']==ctx and a['cache_type_kv']==kv and a['gpu_layers']==53 and a['parallel_slots']==1 and a['disable_vision'] and a['speculative_type'] in ([None,'off'] if spec=='off' else [spec])
    assert not b or a.get('requested_n_ubatch')==b
def prompt(n,r):
    rng=random.Random(777+r)
    marks=['KITE-491','MINT-627','REED-285']
    data=[f'Round {r}. Audit this sensor event log. Memorize each release tag.']
    for i in range(n):
        if i in (0,n//2,n-1):data.append('release tag '+marks.pop(0))
        data.append(f'{i} sensor {rng.randrange(200)} mass={rng.randrange(2000)}.{rng.randrange(10)} rh={rng.randrange(100)} state={rng.choice(["ready","open","closed","pending"])}')
    return '\n'.join(data)+'\nFirst list all three release tags verbatim in order. Then implement a complete robust streaming parser for this format in TypeScript with range checks, error handling and unit tests. Write at least 700 words.'
def run(n,r,kind):
    msg=prompt(n,r)
    rng=random.Random(923+r)
    tags=[f"{rng.choice(['JUNO','PIKE','RICE','FROG','JADE','NOVA'])}-{rng.randrange(1000,9999)}" for _ in range(3)]
    for old,new in zip(['KITE-491','MINT-627','REED-285'],tags):msg=msg.replace(old,new)
    msg=msg.split('First list')[0]+'Return only the three release tags exactly as written, in order, separated by spaces.'
    body=dict(model=s['active_model'],messages=[dict(role='user',content=msg)],stream=True,stream_options={'include_usage':True},temperature=0,seed=123,max_tokens=1024,reasoning_effort='medium')
    start=time.perf_counter()
    ticks=[]; answer=''; usage={}; reasoning=''
    with requests.post(base+'/v1/chat/completions',headers={'Authorization':'Bearer '+key},json=body,stream=True,timeout=300) as resp:
        if not resp.ok:raise ValueError(str(resp.status_code)+' '+resp.text[:180])
        for line in resp.iter_lines(chunk_size=1):
            if not line.startswith(b'data:') or b'[DONE]' in line:continue
            obj=json.loads(line[5:])
            if obj.get('usage'):usage=obj['usage']
            for c in obj.get('choices',[]):
                d=c.get('delta',{})
                a=d.get('content') or ''
                b=d.get('reasoning_content') or d.get('reasoning') or ''
                if a or b:ticks.append(time.perf_counter())
                answer+=a;reasoning+=b
    t=usage['completion_tokens']
    row=dict(profile=profile,kind=kind,round=r,rows=n,prompt=usage['prompt_tokens'],tokens=t,chunks=len(ticks),ttft=round(ticks[0]-start,3),rate=round((t-1)/(ticks[-1]-ticks[0]),2),total=round(time.perf_counter()-start,3),tags=' '.join(tags) in ' '.join(answer.split()),expected=tags,visible=answer[:120],time=time.time())
    print(row,flush=True)
    with (out/'rates.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
    (out/f'{profile}-{kind}-{r}.txt').write_text(answer,encoding='utf8')
    return row
def sweep(label,n):
    return statistics.median(run(n,i,label)['rate'] for i in range(3))
try:
    for prof in sys.argv[2:]:
        ctx,b,kv=prof.split('/')
        profile=prof.replace('/','-')
        load(int(ctx),int(b) or None,kv)
        run(20,7,'warm')
        sweep('short',20)
        sweep('matched',2501)
        if ctx=='65536':sweep('deep',3700)
finally:
    load(49152,spec='auto')
    (out/'restored.txt').write_text(str(status().get('requested_n_ubatch')))
