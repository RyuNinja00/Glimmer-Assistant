from trials import *
for folder in base.glob('*q64-*'):
    if (folder/'final.json').exists(): continue
    box=folder.name.startswith('box')
    app=folder/'app' if box else folder
    source=base/('BoxTurtle-02/app' if box else 'DryBox-original')
    prompt=source.parent/'PROMPT.txt' if box else source/'TEXT-PROMPT.txt'
    log=(folder/'events.log').read_bytes()
    assert b'agent exited with code' in log or b'output-limit' in log
    for file in ['verify.cjs','../check.cjs','../tools.cjs'] if box else ['verify.cjs']:
        assert digest(app/file)==digest(source/file)
    fingerprint=digest(app/'index.html') if (app/'index.html').exists() else ''
    elapsed=float(list(csv.DictReader((folder/'gpu.csv').open()))[-1]['seconds'])
    check=folder/'checks.json' if box else folder/'results/checks.json'
    with (folder/'independent.log').open('wb') as f:
        proc=sp.run(['node','verify.cjs'],cwd=app,stdout=f,stderr=sp.STDOUT)
    score=json.loads(check.read_bytes())['passed'] if check.exists() and proc.returncode in (0,1) else 0
    info=dict(name=folder.name,elapsed=elapsed,score=score,sha256=fingerprint,verifier_exit=proc.returncode,prompt=digest(prompt),incomplete=True,unchanged=not box and fingerprint==digest(source/'index.html'),limit=b'output-limit' in log)
    print(info)
    (folder/'final.json').write_text(json.dumps(info,indent=2))
