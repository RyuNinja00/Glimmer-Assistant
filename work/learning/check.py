"""Local memory tests. Use synthetic data, temporary copies, no real user records."""
import json,sys,tempfile,concurrent.futures,re
from pathlib import Path
D=Path(__file__).resolve().parents[2]/'outputs/Glimmer-Studio'
sys.path.insert(0,str(D))
import workshop as w
def mem(*a,**kw):return json.loads(w.project_memory(*a,**kw))
def expect_error(fn,*a):
    try:fn(*a)
    except ValueError:return
    raise AssertionError('Should reject')
if not __debug__:raise SystemExit('Enable assertions')
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp).resolve()
    w.OUT=root/'Results';w.BOX=root/'Inbox';w.BOX.mkdir();w.OUT.mkdir()
    project='TrayTrial'
    assert not mem(project)['notes'] and not (root/'Memory').exists()
    for value in ('0.81 mm','0.62 mm'):
        assert mem(project,'remember','lid gap',value)['verified']
    for i in range(4):w.save_handoff(project,'Check appearance '+str(i),[])
    assert mem(project.lower(),'recall','LID GAP')['notes'][0]['value']=='0.62 mm'
    assert not mem(project+'Two')['notes']
    assert '0.81' not in w.resume_project(project) and '0.62' in w.resume_project(project)
    with concurrent.futures.ThreadPoolExecutor(3) as workers:
        assert all(workers.map(lambda i:mem(project,'remember','feature'+str(i),str(i))['verified'],range(14)))
    assert mem(project,'recall',query='which lid gap?')['notes'][0]['key']=='lid gap'
    assert len(mem(project,'list')['keys'])==12 and len(mem(project,'list',offset=12)['keys'])==3
    assert mem(project,'forget','lid gap')['verified']
    assert not mem(project,'recall','lid gap')['notes']
    expect_error(mem,'../a','remember','x','y')
    expect_error(mem,project,'remember','foo','password=NotARealPassword')
    expect_error(mem,project,'remember','foo','Bearer practise')
    sub=w.BOX/'RateDemo';sub.mkdir()
    src=sub/'index.html'
    src.write_text('<meta name="viewport" content="width=device-width"><input id="grams"><button id="run" onclick="document.getElementById(\'answer\').textContent=Number(document.getElementById(\'grams\').value)*2">Go</button><p id="answer">0</p>')
    assert mem('RateDemo','remember','format','show metric totals')['verified']
    folder=json.loads(w.revise_project('Inbox/RateDemo',[]))['relative_folder']
    steps=[['fill','grams','17'],['click','run'],['expect','answer','34']]
    def suggestions():return mem('RateDemo')['recheck']
    assert not suggestions()
    report=json.loads(w.test_page(folder+'/index.html',True,steps))
    assert report['passed'] and suggestions()[0]['steps']==steps
    assert not mem(project)['recheck']
    assert json.loads(w.project_map('Inbox/RateDemo'))['project_memory']['recheck'][0]['evidence']==report['report']
    nextcopy=json.loads(w.revise_project(folder,[]))['relative_folder']
    assert json.loads(w.resume_project('RateDemo'))['latest']['browser_tests']==[]
    assert json.loads(w.project_map(nextcopy))['project_memory']['recheck']
    mem('RateDemo','pause_tests')
    assert not suggestions()
    mem('RateDemo','resume_tests')
    assert suggestions()
    changed=json.loads(w.revise_project(nextcopy,[dict(file='index.html',old='*2',new='*3')]))['relative_folder']
    failed=json.loads(w.test_page(changed+'/index.html',True,steps))
    assert not failed['passed'] and not suggestions()
    steps[-1][-1]='51'
    assert json.loads(w.test_page(changed+'/index.html',True,steps))['passed']
    assert suggestions()[0]['steps']==steps
    for f in (folder,changed):(root/f/'index.html').write_text('tampered')
    assert not suggestions()
    p=w.memory.path(w,'RateDemo')
    p.write_text('{')
    assert 'error' in json.loads(w.resume_project('RateDemo'))['project_memory']
    print('PASS recall, correction, isolation, search, concurrent writes, paging, forget, private strings, UI reuse, failed-test suppression, retest, opt-out, invalidation and corrupt state')
    if 'full' in sys.argv:
        w.build_cad('plate',dict(width=47,depth=33,height=4,radius=3,holes=[]),project='PlateMemory')
        saved=json.loads(w.resume_project('PlateMemory'))
        assert saved['project_memory']['last_cad']['parameters']['width']==47
        assert not mem('PlateMemoryOther').get('last_cad')
        (root/saved['latest']['files'][0]).write_bytes(b'changed fixture')
        assert not mem('PlateMemory').get('last_cad')
        print('PASS automatic CAD parameter recall and changed geometry invalidation')
