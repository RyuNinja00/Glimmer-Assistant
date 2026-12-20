import sys,json,hashlib,shutil,time
from pathlib import Path
W=Path(__file__).resolve().parent;V=W/'workshop-v2';D=W.parent/'outputs/Glimmer-Studio'
shutil.copyfile(D/'dependencies.json',V/'dependencies.json')
sys.path.insert(0,str(V))
import workshop as w
import extension as x
def js(s):return json.loads(s)
def refuse(fn):
    try:fn()
    except (ValueError,FileNotFoundError,KeyError):return
    raise AssertionError('request should have failed')
def run():
    root=V/('test-'+str(time.time_ns()))
    w.BOX=root/'Inbox';w.OUT=root/'Results'
    w.BOX.mkdir(parents=True);w.OUT.mkdir()
    w.MANIFEST=json.loads((D/'dependencies.json').read_text())
    w.ROOT=D
    shutil.copytree(D/'Inbox/RateDemo',w.BOX/'RateDemo')
    before={p.name:p.read_bytes() for p in (w.BOX/'RateDemo').iterdir()}
    project='Inbox/RateDemo'
    assert len(js(x.project_map(project))['files'])==3
    steps=[['fill','grams','12'],['fill','hours','6'],['click','calculate'],['expect','result','48']]
    def test(r,interactive=True):
        name=r['relative_folder']+'/index.html'
        report=js(x.test_page(name,interactive,steps if interactive else []))
        print('browser',report['passed'],[(row['overflow_px'],row['observed'],row['errors'][:2]) for row in report['screens']],flush=True)
        return report
    orig=js(x.revise_project(project,[]))
    bad=test(orig)
    assert not bad['passed'] and all(r['observed'][0]['actual']=='24' for r in bad['screens'])
    assert [r['overflow_px']>0 for r in bad['screens']]==[True,True,False]
    edits=[dict(file='style.css',old='min-width: 620px;',new='min-width: 0;'),dict(file='calc.js',old='grams * 12',new='grams * 24')]
    fixed=js(x.revise_project(orig['relative_folder'],edits))
    assert test(fixed)['passed']
    assert test(fixed,False)['passed']
    assert before=={p.name:p.read_bytes() for p in (w.BOX/'RateDemo').iterdir()}
    for op in [lambda:x.project_map('Inbox'),lambda:x.project_map('Inbox/../RateDemo'),lambda:x.revise_project(project,[edits[0],edits[0]]),lambda:x.test_page('Inbox/RateDemo/index.html'),lambda:x.test_page(orig['relative_folder']+'/index.html',True,[['eval','x']]),lambda:x.test_page(orig['relative_folder']+'/index.html',False,steps),lambda:w.stage({'a.txt':'a','a.txt/f.js':'b'},{}),lambda:w.stage({'a/b/c/d/w.txt':'bad'},{}),lambda:w.inspect_cad('bracket',[1,2],0)]:refuse(op)
    (Path(fixed['folder'])/'index.html').write_text('changed')
    refuse(lambda:test(fixed))
    check=js(w.stage({'index.html':'<p id="msg">hello</p><script>throw Error("test failure")</script>'},{}))
    assert not js(x.test_page(check['relative_folder']+'/index.html',True))['passed']
    blocked=js(w.stage({'index.html':'<p>Hello</p><script src="https://example.invalid/outside.js"></script>'},{}))
    rx=js(x.test_page(blocked['relative_folder']+'/index.html',True))
    assert not rx['passed'],rx
    assert js(w.inspect_cad('bracket',[61,33,30.5],.35))['fit']['limiting_axes']==['Z']
    assert js(w.inspect_cad('tray_lid'))['saved_comparison']['assembly_minus_lid_mm']==19.8
    print('all module tests passed')
if __name__=='__main__':run()
