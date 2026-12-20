import sys, shutil,tempfile,json,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent; W=R.parent;D=W.parent/'outputs/Glimmer-Studio'
j=json.loads
with tempfile.TemporaryDirectory(dir=W) as tmp:
    root=Path(tmp)
    for f in ('workshop.py','browser-check.cjs','dependencies.json'):
        shutil.copy2(R/'candidate'/f,root/f)
    sys.path.insert(0,str(root))
    import workshop as w
    w.ROOT=D
    sys.path.append(str(W))
    if 'browser' not in sys.argv:
        import workshop_test
        workshop_test.unit()
    w.OUT=root/'Results';w.BOX=root/'Inbox'
    w.BOX.mkdir();w.OUT.mkdir()
    site=w.BOX/'Demo'
    (site/'assets').mkdir(parents=True)
    shutil.copy2(D.parent/'Glimmer Desk.png',site/'assets/cover.png')
    (site/'package.json').write_text('{"name":"example"}')
    (site/'index.html').write_text("""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<img width="120" src="assets/cover.png" alt="Cover">
<p>Control check</p><select id="kind"><option value="A">first</option><option value="B">second</option></select>
<input type="checkbox" id="yes"><output id="shown">A off</output>
<script>document.onchange=()=>document.querySelector('#shown').textContent=document.querySelector('#kind').value+(document.querySelector('#yes').checked?' on':' off')</script>""")
    out=j(w.revise_project('Inbox/Demo/',[]))
    assert out['omitted']==['package.json'] and (Path(out['folder'])/'assets/cover.png').read_bytes()==(site/'assets/cover.png').read_bytes()
    fn=out['relative_folder']+'/index.html'
    steps=[['select','kind','B'],['check','yes'],['expect','shown','B on'],['uncheck','yes'],['expect','shown','B off']]
    test=j(w.test_page(fn,True,steps))
    assert test['passed'],test
    print('image, select, check, uncheck, observed values passed at all widths',flush=True)
    (Path(out['folder'])/'assets/cover.png').write_bytes(b'changed')
    try:w.test_page(fn)
    except ValueError as e:assert 'hash mismatch' in str(e)
    else:raise AssertionError('changed image')
    print('changed asset refused')
    script=(W/'v2_test.py').read_text('utf8')
    (root/'regress.py').write_text('import sys,json,hashlib,shutil,time\nfrom pathlib import Path\nimport workshop as w\nx=w\nV=Path(__file__).resolve().parent\nD=w.ROOT\ndef js(s):'+script.split('def js(s):',1)[1])
    sys.path.insert(0,str(root))
    import regress
    regress.run()
    print('complete suite PASS')
