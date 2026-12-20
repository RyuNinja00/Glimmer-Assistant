import sys, json, shutil,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import *
sys.path.insert(0,str(D))
import workshop as w,bridge,health
def retained():
    originals=load(U/'existing.json')
    for f,sha256 in originals.items():assert sha(D/f)==sha256,f
    print('Retained original hashes',len(originals))
def local():
    original=load(U/'trials/after-new.json')
    built=[json.loads(r) for n,r in original['completed'] if n=='revise_project'][-1]
    check=[json.loads(r) for n,r in original['completed'] if n=='test_page'][-1]
    assert check['passed'] and all(i['observed'][-1]['actual']=='48' for i in check['screens'])
    assert built['relative_folder'] in load(U/'trials/after-resume.json')['answer']
    with tempfile.TemporaryDirectory(dir=U) as td:
        w.BOX=Path(td)/'Inbox';w.OUT=Path(td)/'Results'
        w.BOX.mkdir();w.OUT.mkdir()
        for p in [Path(built['folder']), (D/check['report']).parent]:
            shutil.copytree(p,w.OUT/p.name)
        def latest():return json.loads(w.resume_project('RateDemo'))['latest']
        assert latest()['browser_tests'][0]['passed']
        other=json.loads(w.revise_project(built['relative_folder'],[]))
        updated=json.loads(w.resume_project('RateDemo'))
        assert updated['latest']['folder']==other['relative_folder'] and not updated['latest']['browser_tests']
        assert updated['previous_passing_copy']['folder']==built['relative_folder']
        print('Older tested copy identified separately from latest untested copy')
        (w.OUT/Path(built['folder']).name/'style.css').write_text('body {}')
        assert 'previous_passing_copy' not in json.loads(w.resume_project('RateDemo'))
        (w.OUT/Path(other['folder']).name/'style.css').write_text('changed')
        assert not latest()['browser_tests'] and latest()['integrity'].startswith('changed')
        assert not json.loads(w.resume_project('Other'))['found']
        print('Matching browser evidence and stale-result refusal verified')
if __name__=='__main__':
    if (U/'existing.json').exists() and (U/'trials/after-new.json').exists():
        retained();local()
    else:
        import subprocess
        print('No private history available. Running the portable regression suite.')
        subprocess.run([sys.executable,'-I','-B',str(U.parents[1]/'tests/check.py'),'--browser'],check=True)
    if sys.argv[1:]==['live']:
        sys.path.insert(0,str(U.parent/'restore'))
        from deploy import api_client
        call=api_client()
        health.check()
        chars=[c for c in call('/api/characters')['characters'] if c['name']=='Glimmer Workshop']
        assert len(chars)==1 and len(chars[0]['assistant']['starters'])==8
        assert len([s for s in call('/api/mcp/servers/') if s['display_name']=='Glimmer Workshop'])==1
        print('1 assistant, 1 connector, 8 starters.')
