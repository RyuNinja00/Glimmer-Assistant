import sys,json,os,time,hashlib,re
from pathlib import Path
W=Path(__file__).resolve().parent
sys.path.append(str(W))
from native_inventory import api,status
D=W.parent/'outputs/Glimmer-Studio'
T=W/'studio-install'
T.mkdir(exist_ok=True)
def profile():
    s=status()
    return {k:s.get(k) for k in ('active_model','context_length','cache_type_kv','gpu_layers','parallel_slots','disable_vision','speculative_type')}
def req(method,path,**params):
    r=api(method,path,**params)
    if not r.ok:
        print('failed',method,path,r.status_code, str(r.text[:190]) if 'chat/completions' in path else '')
        r.raise_for_status()
    if r.content:return r.json()
def get(path):return req('GET',path)
def store(p,o):
    p.write_text(json.dumps(o,indent=2,ensure_ascii=False),encoding='utf8')
def read(p):return json.loads(p.read_bytes())
def inventory():
    print(profile())
    paths=get('/openapi.json')['paths']
    print([p for p in paths if ('character' in p and '{' not in p) or 'tool-policy' in p])
    mc=get('/api/mcp/servers/')
    print(type(mc),list(mc.keys()) if isinstance(mc,dict) else len(mc))
    if type(mc)==list: print([(s['id'][:3],s.get('is_enabled'),'glimmer' in s['display_name'].lower()) for s in mc])
    if not (T/'baseline.json').exists():store(T/'baseline.json',dict(profile=profile(),servers=[(s['id'],s.get('is_enabled')) for s in mc] if type(mc)==list else []))
if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='inventory':inventory()

sys.path.insert(0,str(D))
import bridge
MCP='/api/mcp/servers/'
CHAR='/api/characters'
NAME='Glimmer Workshop'
def connect():
    if not (D/'Inbox').is_dir() or not (D/'Results').is_dir():raise RuntimeError('Create Inbox and Results first')
    bridge.key(True)
    bridge.launch()
    if not bridge.probe():
        raise RuntimeError("Workshop is still starting. Wait a few seconds and try again.")
    import requests
    s=requests.Session();s.trust_env=False
    if s.get(bridge.URL+'/mcp',timeout=5).status_code != 401:
        raise RuntimeError("The local helper did not confirm its access check. Close setup and review Setup help.")
    data=dict(url=bridge.URL+'/mcp',headers=bridge.headers())
    # Only repeat the discovery test. Never retry a write to the connector list.
    for delay in (0, 2, 5):
        if delay:
            time.sleep(delay)
            if not bridge.probe():
                raise RuntimeError("Workshop disconnected. Wait a few seconds and try again.")
        res=req('POST',MCP+'test',json=data)
        if res.get('ok'):
            break
    else:
        raise RuntimeError("Unsloth Studio could not find the Workshop tools. Keep Unsloth Studio open and try again.")
    if (T/'server.json').exists():return
    if any(x['display_name']==NAME or x['url']==data['url'] for x in get(MCP)):
        raise RuntimeError("A Workshop connector already exists. Use the original Glimmer Workshop shortcut.")
    row=req('POST',MCP,json={**data,'display_name':NAME,'is_enabled':True})
    store(T/'server.json',{'id':row['id'],'display_name':row['display_name']})
    print('registered',row.get('is_enabled'))
def details():
    print('bridge',bridge.probe())
    if not (T/'server.json').exists():return
    sid=read(T/'server.json')['id']
    print('saved',[(x['display_name'],x['is_enabled']) for x in get(MCP) if x['id']==sid])
    r=req('POST',MCP+sid+'/refresh')
    print('refresh',list(r)[:9] if type(r)==dict else len(r))
    r=get(MCP+sid+'/tools')
    print('tools',len(r),[t['name'] for t in r] if type(r)==list else list(r)[:10])
if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='connect':connect()
if __name__=='__main__' and sys.argv[1:2] and sys.argv[1] in ['connect','details']:details()

def setup():
    sid=read(T/'server.json')['id']
    config=read(D/'defaults.json')
    config['mcpServers']=[sid]
    fields=dict(name=NAME,description=(D/'Instructions.txt').read_text('utf8').strip(),assistant=config,favorite=True,creator='Glimmer Lab')
    if (T/'character.json').exists():raise RuntimeError('Preserving the existing character. Use the saved card.')
    if any(x['name']==NAME for x in get(CHAR)['characters']):raise RuntimeError('A Workshop character already exists')
    row=req('POST',CHAR,json=fields)
    store(T/'character.json',dict(id=row['id'],name=NAME))
    print('saved',row['name'],row['assistant']==config,row.get('favorite'))
    cid=row['id']
    verified=get(CHAR+'/'+cid)
    assert verified['assistant']==config and verified['description']==fields['description']
    card=get(CHAR+'/'+cid+'/export?format=json')
    store(D/'Workshop assistant.json',card)
    print('exported',card['spec'])
def active():
    return get(CHAR+'/'+read(T/'character.json')['id'])
if __name__=='__main__' and sys.argv[1:] == ['setup']:setup()

def run(prompt,tag):
    import requests
    c=active()
    cfg=c['assistant']
    before=profile()
    assert before==read(T/'baseline.json')['profile']
    assert bridge.probe()
    body=dict(model=before['active_model'],messages=[dict(role='system',content=c['description']),dict(role='user',content=prompt)],stream=True,temperature=cfg['temperature'],reasoning_effort=cfg['thinkingEffort'],max_tokens=1900,enable_tools=True,enabled_tools=['web_search'] if cfg['webSearch'] else [],mcp_enabled=cfg['mcpTools'],mcp_server_ids=cfg['mcpServers'],max_tool_calls_per_message=6)
    start=time.monotonic()
    events=[];text='';trace=[]
    from local_studio import base,key
    session=requests.Session()
    session.trust_env=False
    r=session.post(base+'/v1/chat/completions',headers={'Authorization':'Bearer '+key,'X-Unsloth-Events':'1'},json=body,stream=True,timeout=160)
    if not r.ok:print('HTTP',r.status_code,r.text[:240]);r.raise_for_status()
    for line in r.iter_lines(chunk_size=1):
        if not line.startswith(b'data:') or line.endswith(b'[DONE]'):continue
        v=json.loads(line[5:])
        if v.get('type')=='tool_start':
            name=v.get('tool_name',''); args=v.get('arguments',{})
            prefix='mcp__'+cfg['mcpServers'][0]+'__'
            local=name.removeprefix(prefix)
            print('call',local,ascii(str(args))[:125],flush=True)
            allowed=name.startswith(prefix) and (
                (local=='tray_report' and not args)
                or (local=='inspect_cad' and args.get('file') in ('tray_lid','bracket','plate','tray_body','tray_assembly'))
                or (local in ('check_fit','calculate') and tag in ('fit','volume','combo'))
                or (local=='github_snapshot' and args=={'repository':'unslothai/unsloth'} and tag=='git')
                or (local=='build_cad' and tag=='build' and args.get('kind')=='plate')
                or (local=='stage_code' and tag=='code' and set(args.get('files',{}))=={'rate.py'})
                or (local in ('find_handoffs','save_handoff') and tag in ('memo','recall') and args.get('project')=='WorkshopDemo' and (tag=='memo' or local=='find_handoffs'))
                or (local=='summarize_csv' and tag=='csv' and args.get('file') in ('WorkshopDemo.csv','Inbox/WorkshopDemo.csv'))
                or (local=='patch_copy' and tag=='patch' and args.get('file') in ('WorkshopDemo.py','Inbox/WorkshopDemo.py'))
                or (local=='read_file' and tag=='patch' and args.get('file') in ('WorkshopDemo.py','Inbox/WorkshopDemo.py'))
                or (local=='list_files' and tag in ('patch','csv','missing') and args.get('folder','Inbox')=='Inbox'))
            if name=='web_search' and tag=='web' and re.fullmatch(r'[a-zA-Z0-9 .:/_-]{1,140}',args.get('query','')) and 'unsloth' in args['query'].lower():allowed=True
            if name=='web_search' and tag=='web' and args.get('url') in ('https://unsloth.ai/docs/new/studio','https://unsloth.ai/docs','https://unsloth.ai/docs/new/studio/'):allowed=True
            if v.get('awaiting_confirmation'):
                req('POST','/api/inference/tool-confirm',json=dict(approval_id=v['approval_id'],decision='allow' if allowed else 'deny'))
                print('per call allowed',allowed,flush=True)
            v.pop('approval_id',None)
        for choice in v.get('choices',[]):
            delta=choice.get('delta',{})
            text+=delta.get('content') or ''
            if any(k not in ('role','content','reasoning','reasoning_content','refusal') for k in delta):
                events.append({k:x for k,x in delta.items() if k not in ('content','reasoning_content','reasoning','role')})
        extra={k:x for k,x in v.items() if k not in ('model','id','choices','usage','system_fingerprint','created','object','service_tier','timings')}
        if extra:events.append(extra)
    seconds=round(time.monotonic()-start,2)
    store(T/(tag+'.json'),dict(prompt=prompt,text=text,seconds=seconds,events=events))
    print(tag,seconds,len(events),ascii(text[:260]),list(events[0]) if events else [],flush=True)

if __name__=='__main__' and sys.argv[1:2] and sys.argv[1] =='first':run('How much clearance per side and how many open slots did the saved DryBox tray report verify?','first')

cases=dict(combo='Measure the original DryBox lid STL height in Z and compare it to the saved assembly height and nominal clearance. Give both heights and the clearance per side.',
fit='Measure my original bracket STL. Will it fit in 61 × 33 × 30.5 mm with 0.35 mm clearance per side on every axis? Check using the measured dimensions.',
volume='Calculate the volume in cubic mm of a cylinder of radius 12.35 mm and height 65.3 mm to 2 decimal places.',
csv='Summarize WorkshopDemo.csv in my Inbox. Give the mean humidity and any missing values.',
build='Create a new 60 x 35 mm plate with 3 mm thickness, 3 mm corner radius, and two 4 mm through holes centered at (-20, 0) and (20, 0) mm. Deliver STL and STEP, verify both.',
patch='Read WorkshopDemo.py in my Inbox. In a staged copy make rate raise ValueError for hours <= 0 and preserve the rest of the file. Check syntax.',
code='Create a new file named rate.py with a Python function per_day(grams, hours) returning grams per 24 hours. Reject nonpositive hours with ValueError. Save and check syntax.',
memo='Save a project handoff for WorkshopDemo. We chose the green enclosure, next measure the gasket. The test fixture is unavailable.',
recall='Resume WorkshopDemo using the saved handoff. What did we decide, what blocks testing and what comes next?',
git='Read the public unslothai/unsloth GitHub repository. What is the default branch? Cite the latest commit and its direct link.',
web='Search the public web for the official Unsloth Studio documentation on web search. Cite a direct official source and say briefly what it supports.',
general='What does a watertight STL mean in one sentence?',
missing='I cannot provide my SuperUnknown.stl file yet. How many triangles does it have?')
if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='batch':
    for tag in sys.argv[2:] or cases:
        try:run(cases[tag],tag)
        except Exception as e:print('TEST ERROR',tag,type(e).__name__,str(e)[:150],flush=True)
    print('profile unchanged',profile()==read(T/'baseline.json')['profile'])

if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='rollback-test':
    import controls
    before=active()
    base=read(T/'baseline.json')
    assert get(MCP)[0]['display_name']==NAME
    try:
        controls.toggle(False)
        assert not bridge.probe() and profile()==base['profile']
        print('disconnected, profile unchanged')
    finally:
        controls.toggle(True)
    assert bridge.probe() and active()['assistant']==before['assistant'] and profile()==base['profile']
    print('restored and verified')
if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='verify':
    c=active()
    assert c['assistant']['mcpServers']==[read(T/'server.json')['id']]
    assert c['description']==(D/'Instructions.txt').read_text('utf8').strip()
    print('assistant',c['name'],c['favorite'],len(c['assistant']['starters']),'same profile',profile()==read(T/'baseline.json')['profile'])
    details()

if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='process':
    import psutil
    for p in psutil.process_iter(['name','pid']):
        if (p.info['name'] or '').lower()!='pythonw.exe':continue
        try:
            cmd=p.cmdline()
            if str(D/'bridge.py') in cmd:
                print(cmd,p.pid,p.ppid(),p.exe(),[(x.status,x.laddr) for x in p.net_connections('tcp') if x.status=='LISTEN'])
        except (psutil.Error,PermissionError):continue

if __name__=='__main__' and sys.argv[1:2] and sys.argv[1]=='url':
    import requests
    from local_studio import base
    path='/characters/'+read(T/'character.json')['id']
    client=requests.Session()
    client.trust_env=False
    r=client.get(base+path,allow_redirects=False,timeout=4)
    print(r.status_code,r.headers.get('Content-Type'),'html',b'<!doctype html' in r.content.lower(),len(r.content))
    if r.status_code==200 and b'<!doctype html' in r.content.lower():
        store(T/'route.json',dict(url=base+path))
