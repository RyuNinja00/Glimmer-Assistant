import json, os, subprocess as sp, hashlib, shutil, time, sys, threading, csv
from pathlib import Path
base=Path(__file__).resolve().parent
bin_dir=Path(os.getenv('GLIMMER_AGENT_BIN',str(base/'tools/node_modules/.bin')))
os.environ['DRYBOX_ROOT']=str(base)
cli=Path.home()/'.unsloth/studio/bin/unsloth.exe'
os.environ['PATH']=str(bin_dir)+os.pathsep+os.environ['PATH']
os.environ['PYTHONUTF8']='1'
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def watch(done, folder, start, app, checks):
    seen=None
    with (folder/'gpu.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['seconds','MiB','util','C','W'])
        while not done.is_set():
            if checks.exists():
                try:
                    changed=checks.stat().st_mtime_ns
                    if seen!=changed:
                        snapshot=json.loads(checks.read_bytes())
                        snapshot.update(seconds=round(time.monotonic()-start,2),digest=digest(app/'index.html'))
                        (folder/f'check-{changed}.json').write_text(json.dumps(snapshot))
                        seen=changed
                        print(folder.name,snapshot['seconds'],snapshot['passed'],flush=True)
                except (ValueError,OSError):
                    pass
            sample=sp.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,temperature.gpu,power.draw','--format=csv,noheader,nounits'],text=True)
            writer.writerow([round(time.monotonic()-start,2),*sample.strip().split(', ')])
            out.flush()
            done.wait(1)
def run(name):
    box=name.startswith('box')
    source=base/('BoxTurtle-02' if box else 'DryBox-original')
    folder=base/name
    folder.mkdir()
    app=folder/'app' if box else folder
    if box:
        app.mkdir()
        for f in ['check.cjs','tools.cjs']:
            shutil.copy(source/f,folder)
        checks=folder/'checks.json'
        prompt=source/'PROMPT.txt'
        source=source/'app'
    else:
        shutil.copy(source/'index.html',app)
        checks=app/'results/checks.json'
        prompt=source/'TEXT-PROMPT.txt'
    for f in ['AGENTS.md','verify.cjs']:
        shutil.copy(source/f,app)
    shutil.copy(base/'fixture-policy.jsonc',app/'opencode.jsonc')
    if 'plus' in name:
        with (app/'AGENTS.md').open('a',encoding='utf8') as out:
            out.write('\n'+(base/'review.md').read_text(encoding='utf8'))
    from navigation import supplement
    supplement(app,name)
    print('Starting',name,flush=True)
    args=[str(cli),'start','opencode','--no-serve','--reasoning-effort','medium','--max-seq-length','49152','--max-tokens','8128','--speculative-type','auto','run','--standalone','--format','json']
    if '64' in name:
        args[args.index('49152')]='65536'
    start=time.monotonic()
    done=threading.Event()
    monitor=threading.Thread(target=watch,args=(done,folder,start,app,checks),daemon=True)
    monitor.start()
    try:
        with (folder/'events.log').open('wb') as log:
            env=os.environ.copy()
            if 'diag' in name:
                env['NODE_OPTIONS']=(env.get('NODE_OPTIONS','')+' --require="'+(base/'diagnostics.cjs').as_posix()+'"').strip()
            proc=sp.run(args,cwd=app,input=prompt.read_bytes(),stdout=log,stderr=sp.STDOUT,env=env,timeout=1200)
        elapsed=round(time.monotonic()-start,2)
        time.sleep(1.6)
    finally:
        done.set()
        monitor.join()
    if proc.returncode or not (app/'index.html').exists():
        print('Runner error',proc.returncode,flush=True)
        return False
    for file in ['verify.cjs','../check.cjs','../tools.cjs'] if box else ['verify.cjs']:
        assert digest(app/file)==digest(source/file)
    fingerprint=digest(app/'index.html')
    with (folder/'independent.log').open('wb') as out:
        result=sp.run(['node','verify.cjs'],cwd=app,stdout=out,stderr=sp.STDOUT)
    assert fingerprint==digest(app/'index.html')
    score=json.loads(checks.read_bytes())['passed'] if checks.exists() and result.returncode in (0,1) else None
    report=dict(name=name,elapsed=elapsed,score=score,sha256=fingerprint,verifier_exit=result.returncode,prompt=digest(prompt))
    (folder/'final.json').write_text(json.dumps(report,indent=2))
    print(report,flush=True)
    return True
if __name__=='__main__':
    for name in sys.argv[1:]:
        if not run(name):
            sys.exit(1)

