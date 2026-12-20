import os,sys,json,tempfile,types
from pathlib import Path
w=Path(__file__).resolve().parent; h=w.parent/'outputs/Glimmer-Lab'
sys.path.insert(0,str(h))
s=Path(tempfile.mkdtemp(dir=w));os.environ['GLIMMER_DESK_STATE']=str(s)
import desk,lab,sources
fixture=w/'logicFixture'
assert '6 g/day' in desk.table(fixture/'weights.csv')
assert '6 g/day' in (w/'testdeskstate2/answer-ieci44th/result.md').read_text('utf8').replace(chr(92),'')
r=w/'glimmer-state/session-2o89so2t'
assert (r/'copy/units.json').read_text()=='{"rate":"g/day"}'
assert (r/'copy/trend.py').read_text().strip().endswith('(g1-g0)/hours*24')
assert (fixture/'units.json').read_text()=='{"rate":"g/h"}'
for url in ['http://example.org','https://localhost/','https://127.0.0.1/','https://[::1]/','https://192.168.0.1/','https://a@localhost/']:
    try:sources.public(url)
    except ValueError:continue
    raise AssertionError(url)
print('CSV, two-file patch and URL tests passed')
inputs=dict(project=str(fixture),mode='inspect',file=str(h.parent/'Bracket/part.stl'),fit='65 x 34 x 30')
a=desk.work(inputs)
assert '[5.0, 2.0, 0.0]' in a['answer']
print('CAD fit passed')
calls=[]
def fake(args):
    d=Path(tempfile.mkdtemp(dir=s)); (d/'copy').mkdir()
    (d/'copy/units.json').write_text('{"rate":"g/day"}' if calls else '{bad')
    calls.append(args);return d
desk.worker=fake
rec=desk.work(dict(project=str(fixture),mode='code',targets='units.json',task='fix'))
assert len(calls)==2 and 'Repair only' in calls[-1][2] and 'Attempt 2' in rec['answer']
assert 'g/day' in (Path(rec['folder'])/'changes.patch').read_text()
print('two-pass repair feedback passed')
desk.CANCEL.touch()
try:desk.cancelled();raise AssertionError()
except ValueError:pass
print('cancellation checkpoint passed')
fake=types.ModuleType('adsk');sys.modules['adsk']=fake;sys.modules['adsk.core']=types.ModuleType('adsk.core');fake.core=sys.modules['adsk.core']
dialog=types.SimpleNamespace(showOpen=lambda:1,filename='example.step')
calls.clear()
manager=types.SimpleNamespace(createSTEPImportOptions=lambda file:file,importToNewDocument=lambda file:calls.append(file) or True)
instance=types.SimpleNamespace(userInterface=types.SimpleNamespace(createFileDialog=lambda:dialog),importManager=manager,activeViewport=types.SimpleNamespace(fit=lambda:calls.append('fit')))
fake.core.Application=types.SimpleNamespace(get=lambda:instance);fake.core.DialogResults=types.SimpleNamespace(DialogOK=1)
from FusionImport import FusionImport
FusionImport.run(None)
assert calls==['example.step','fit']
print('Fusion mock passed')

