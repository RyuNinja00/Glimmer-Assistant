from pathlib import Path
import sys,os,tempfile,json,requests,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import *
sys.path.insert(0,str(D))
import controls,bridge
from unsloth_cli.commands import start as studio
common=['workshop.py','research_tools.py','browser_reader.py','browser-read.cjs','Instructions.txt','Start here.md','health.py']
extra=['preferences.py','Workshop settings.cmd','Research settings.json']
def require(ok,why):
    if not ok:raise RuntimeError(why)
def write(p,b):
    with tempfile.NamedTemporaryFile(delete=False,dir=p.parent) as f:
        f.write(b);tmp=f.name
    os.replace(tmp,p)
def api_client():
    session=requests.Session();session.trust_env=False
    session.headers['Authorization']='Bearer '+studio._agent_api_key(controls.base,None)
    def call(path,method='GET',**kwargs):
        r=session.request(method,controls.base+path,timeout=40,allow_redirects=False,**kwargs)
        r.raise_for_status()
        return r.json()
    return call
def restore(target):
    require(target in ['prior','new'],'Choose prior or new')
    require(D.is_dir() and D.resolve()==D and not D.is_junction(),'Unexpected installation')
    records={'prior':load(U/'prior.json'),'new':load(U/'new.json')}
    version=next((v for v,k in records.items() if k['workshop.py']==sha(D/'workshop.py')),None)
    require(version,'Unexpected Workshop build. Stopping.')
    for v,files in records.items():
        for name,h in files.items():require(sha(U/v/name)==h,'Unexpected stored file '+name)
    for name in common+(extra if version=='new' else []):
        if name=='Research settings.json':continue
        require(sha(D/name)==records[version][name],'Modified file, preserving '+name)
    if version=='prior':
        for name in extra:require(not (D/name).exists(),'Unexpected file, preserving '+name)
    call=api_client()
    mc='/api/mcp/servers/';sid=controls.read('server.json')['id']
    card='/api/characters/'+controls.read('character.json')['id']
    char=call(card)
    srv=next((r for r in call(mc) if r['id']==sid),None)
    require(srv and srv['display_name']=='Glimmer Workshop' and srv['url']==bridge.URL+'/mcp' and srv['is_enabled'] and bridge.probe(),'Start the current Workshop first')
    require(char['name']=='Glimmer Workshop' and char['assistant']['mcpServers']==[sid] and char['description']==(D/'Instructions.txt').read_text('utf8').strip(),'Changed assistant, preserving your edits')
    configs={'prior':load(A/'Workshop assistant.json')['data']['extensions']['unsloth_assistant'],'new':load(N/'defaults.json')}
    require(char['assistant']['starters']==configs[version]['starters'],'Custom starters detected. No changes made.')
    if version==target:
        print('Already active',version);return
    if version=='new':
        save(U/'saved-flags.json',{k:char['assistant'][k] for k in ('webFetch','codeTools')})
    resume=load(U/'saved-flags.json') if (U/'saved-flags.json').exists() else configs['new']
    def install(v):
        src=U/v
        controls.stop_local()
        require(not bridge.probe(),'Helper busy')
        if v=='prior':
            for f in extra:
                if (D/f).exists():
                    if f=='Research settings.json':
                        require(not (D/f).is_symlink() and (D/f).resolve()==D/f,'Settings redirected')
                        write(U/'saved-preference.json',(D/f).read_bytes())
                    else:require(sha(D/f)==records['new'][f],'Unexpected helper file')
                    (D/f).rename(Path(tempfile.mkdtemp(dir=U,prefix='saved-'))/f)
        for f in common+(extra if v=='new' else []):
            path=src/f
            if f=='Research settings.json' and (U/'saved-preference.json').exists():path=U/'saved-preference.json'
            write(D/f,path.read_bytes())
        bridge.launch()
        require(bridge.probe(),'Helper not ready')
        res=call(mc+sid+'/refresh','POST')
        tools=call(mc+sid+'/tools')
        require(res['ok'] and len(tools)==20 and 'browser_read' in [t['name'] for t in tools],'Tool inventory mismatch')
        cfg=dict(char['assistant'])
        for k in ('webFetch','codeTools'):
            if v!=version and cfg[k]==configs[version][k]:cfg[k]=(resume if v=='new' else configs['prior'])[k]
        instructions=(src/'Instructions.txt').read_text('utf8').strip()
        call(card,'PATCH',json=dict(assistant=cfg,description=instructions))
        result=call(card)
        require(result['description']==instructions and result['assistant']==cfg and result['favorite']==char['favorite'],'Assistant settings mismatch')
        write(D/'Workshop assistant.json',json.dumps(call(card+'/export?format=json'),ensure_ascii=False,indent=2).encode())
        print(v, 'verified',len(tools),'tools',len(cfg['starters']),'starters',flush=True)
    try:install(target)
    except Exception:
        install(version)
        raise
if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        print('Private packs present',all((U/f).exists() for f in ['prior.json','new.json']))
    elif not (U/'prior.json').exists():
        raise SystemExit('This migration requires its matching private snapshots. See docs/SETUP.md for fresh registration.')
    elif sys.argv[1:]==['seal']:
        require(not (U/'new.json').exists(),'Already sealed')
        save(U/'new.json',{f:sha(N/f) for f in common+extra+['defaults.json']})
    elif sys.argv[1:] in (['new'],['prior']):restore(sys.argv[1])
    else:raise SystemExit('Expected --check, seal, new or prior')
