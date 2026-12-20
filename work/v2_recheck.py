"""Independent regression checks on the exact site the native model created."""
import json,sys,hashlib
from pathlib import Path
W=Path(__file__).resolve().parent
V=W/'workshop-v2';D=W.parent/'outputs/Glimmer-Studio'
sys.path.insert(0,str(D))
import workshop as w
if hasattr(w,'test_page'):
    test_page=w.test_page
else:
    from extension import test_page
def load(path):return json.loads(path.read_bytes())
def check(group):
    trial=load(V/(group+'-repair.json'))
    cases=[json.loads(res) for name,res in trial['completed'] if name=='test_page' and res.startswith('{')]
    assert cases and cases[-1]['passed']
    file=cases[-1]['file']
    assert len(cases[-1]['screens'])==3 and all(s['observed'] and s['observed'][-1]['actual']=='48' for s in cases[-1]['screens'])
    folder=(D/file).parent
    manifest=load(folder/'verification.json')
    for name in ['index.html','style.css','calc.js']:
        p=folder/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest[w.rel(p)]['sha256']
    demo=D/'Inbox/RateDemo'
    assert (folder/'index.html').read_bytes()==(demo/'index.html').read_bytes()
    assert 'grams * 12' in (demo/'calc.js').read_text() and 'min-width: 620px' in (demo/'style.css').read_text()
    assert 'grams * 24' in (folder/'calc.js').read_text() and 'min-width: 620px' not in (folder/'style.css').read_text()
    results=[]
    for case in [[['fill','grams','0'],['fill','hours','12'],['click','calculate'],['expect','result','0'],
                   ['fill','grams','2.5'],['fill','hours','5'],['click','calculate'],['expect','result','12']],
                 [['fill','grams','10'],['fill','hours','0'],['click','calculate'],['expect','result','Enter positive hours'],
                   ['fill','hours','-1'],['click','calculate'],['expect','result','Enter positive hours']]]:
        result=json.loads(test_page(file,True,case))
        assert result['passed'],result
        print(group,result['report'],[(r['width'],[e['actual'] for e in r['observed']]) for r in result['screens']])
        results.append(result)
    (V/(group+'-independent.json')).write_text(json.dumps(results,indent=2))
check(sys.argv[1])
