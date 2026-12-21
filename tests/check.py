"""Run with the Unsloth Studio Python, -I -B. Add --browser for isolated Chromium checks."""
from pathlib import Path
import ast,csv,hashlib,json,sys,tempfile,subprocess,gzip,statistics
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'outputs';D=O/'Glimmer-Studio'
sys.path.insert(0,str(D))
import workshop as w
if not __debug__:raise SystemExit('Do not use -O with the test suite.')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(f):
    with (O/f).open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def check_evidence():
    for name,h in json.loads((D/'dependencies.json').read_bytes()).items():assert sha(O/name)==h,name
    for folder in ('Bracket','DryBox-Tray','Plate'):
        for name,h in json.loads((O/folder/'checks.json').read_bytes())['sha256'].items():assert sha(O/folder/name)==h,name
    print('All checked CAD sources and reference artifacts match')
    runs=rows('Qwen-vs-Glimmer.csv')
    assert len(runs)==28
    for prefix,expected in [('64',5),('q64',3)]:
        cells=[x for x in runs if x['run'].rstrip('b0123456789') in ('box'+prefix+'-control','dry'+prefix+'-control','dry'+prefix+'-diag')]
        assert len(cells)==6 and sum(int(x['within_limit_pass']) for x in cells)==expected
    context=rows('context-trials.csv')
    deep=[float(x['rate']) for x in context if x['kind']=='deep' and x['profile'].startswith('65536-')]
    assert len(deep)==3 and abs(statistics.median(deep)-38.25)<0.02,deep
    with gzip.open(ROOT/'evidence/gpu/agent-telemetry.csv.gz','rt') as f:
        assert sum(1 for _ in csv.DictReader(f))==11928
    print('Recomputed the paired 5/6 vs 3/6 result and 64K deep median. Telemetry is readable.')
def check_core(browser=False):
    tree=ast.parse((D/'workshop.py').read_text('utf8'))
    names={node.name for node in tree.body if isinstance(node,ast.FunctionDef) and any(isinstance(d,ast.Call) and getattr(d.func,'id','')=='tool' for d in node.decorator_list)}
    assert len(names)==17,len(names)
    assert json.loads(w.calculate('12 / 6 * 24'))['result']==48
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder).resolve()
        w.OUT=root/'Results';w.OUT.mkdir();w.BOX=root/'Inbox';w.BOX.mkdir()
        demo=w.BOX/'Demo';demo.mkdir()
        src=demo/'index.html'
        src.write_text('<!doctype html><meta name="viewport" content="width=device-width"><p id="answer">24</p>')
        staged=json.loads(w.revise_project('Inbox/Demo',[{'file':'index.html','old':'>24<','new':'>48<'}]))
        copy=staged['relative_folder']
        assert '>24<' in src.read_text() and '>48<' in (root/copy/'index.html').read_text()
        assert json.loads(w.resume_project('Demo'))['latest']['folder']==copy
        assert not json.loads(w.resume_project('NoSuchProject'))['found']
        if browser:
            result=json.loads(w.test_page(copy+'/index.html',True,[['expect','answer','48']]))
            assert result['passed'] and len(result['screens'])==3,result
            w.revise_project(copy,[])
            state=json.loads(w.resume_project('Demo'))
            assert not state['latest']['browser_tests'] and state['previous_passing_copy']['folder']==copy
            (root/copy/'index.html').write_text('changed')
            assert not json.loads(w.resume_project('Demo')).get('previous_passing_copy')
            print('Three viewport checks, stale evidence and tested-copy selection passed')
    print('Calculation, staging, source preservation and project continuity passed')
def run(script):
    subprocess.run([sys.executable,'-I','-B',str(ROOT/script)],check=True,cwd=ROOT)
if __name__=='__main__':
    check_evidence()
    check_core('--browser' in sys.argv)
    run('work/research/test.py')
    if '--browser' in sys.argv:run('work/browser/check.py')
    if '--browser' in sys.argv:run('tests/capabilities.py')
