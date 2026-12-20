from local_studio import *
from pathlib import Path
import json,time,threading,subprocess,ctypes,sys,requests,random,statistics,traceback
import qdirect as trials
w=Path(__file__).resolve().parent
models=sorted((w/'qwen-model').glob('*.gguf'))
assert [p.stat().st_size for p in models]==[20516282464,11520258240]
out=w/sys.argv[1]
out.mkdir()
old=status()
orig=dict(model_path=old['model_identifier'],**studio._resident_runtime_payload(old,{}),gguf_variant=old['gguf_variant'])
assert 'Glimmer' in old['active_model'] and old['context_length']==49152 and old['gpu_layers']==53
(out/'rollback.json').write_text(json.dumps(orig))
stop=threading.Event()
profile='initial'
def monitor():
    with (out/'samples.csv').open('w') as f:
        print('epoch,profile,free_ram_GiB,commit_available_GiB,MiB,util,C,W',file=f)
        while not stop.is_set():
            m=(ctypes.c_ulonglong*8)();m[0]=64;ctypes.windll.kernel32.GlobalMemoryStatusEx(m)
            gpu=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,temperature.gpu,power.draw','--format=csv,noheader,nounits'],text=True)
            print(time.time(),profile,round(m[2]/2**30,2),round(m[4]/2**30,2),gpu.strip(),sep=',',file=f,flush=True)
            stop.wait(2)
def post(p):
    a=requests.post(base+'/api/inference/load',headers={'Authorization':'Bearer '+key},json=p,timeout=600)
    if not a.ok:raise RuntimeError((a.status_code,a.text[:850]))
    s=status()
    print({k:s.get(k) for k in ['active_model','context_length','gpu_layers','n_cpu_moe','cache_type_kv','speculative_type','parallel_slots','disable_vision']},flush=True)
    return s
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
    with requests.post(base+'/v1/chat/completions',headers={'Authorization':'Bearer '+key},json=body,stream=True,timeout=700) as resp:
        if not resp.ok:raise ValueError(str(resp.status_code)+' '+resp.text[:180])
        for line in resp.iter_lines(chunk_size=1):
            if not line.startswith(b'data:') or b'[DONE]' in line:continue
            obj=json.loads(line[5:])
            if obj.get('error'):raise RuntimeError(str(obj['error'])[:300])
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

threading.Thread(target=monitor,daemon=True).start()
try:
    for arg in sys.argv[2:]:
        if arg.startswith(('box','dry')):
            assert 'Qwen' in status()['active_model']
            ok=trials.run(arg)
            a=status()
            assert a['active_model']==s['active_model'] and a['context_length']==65536
            if not ok:print('Incomplete',arg,flush=True)
            continue
        if arg.startswith('test'):
            for kind,n in [('short',20),('equal',1845),('matched',2501),('deep',2710)]:
                if kind in arg:sweep(kind,n)
            continue
        profile=arg
        ctx,layers,moe,spec,kv=arg.split('-')
        p=dict(model_path=str(models[0]),max_seq_length=int(ctx),cache_type_kv=kv,disable_vision=True,n_parallel=1,speculative_type=spec,gpu_memory_mode='auto' if layers=='auto' else 'manual')
        if layers!='auto':p.update(gpu_layers=int(layers),n_cpu_moe=int(moe))
        print('Loading',arg,flush=True)
        s=post(p)
        assert 'Qwen' in s['active_model'] and s['context_length']==int(ctx)
        run(20,7,'warm')
        run(20,0,'pilot')
finally:
    profile='rollback'
    try:
        a=post(orig)
        assert a['active_model']==old['active_model'] and studio._resident_runtime_payload(a,{})==studio._resident_runtime_payload(old,{})
        (out/'restored.txt').write_text('verified')
        print('Restored',flush=True)
    finally:stop.set()

