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
    assert bridge.probe()
    import requests
    s=requests.Session();s.trust_env=False
    assert s.get(bridge.URL+'/mcp',timeout=5).status_code==401
    data=dict(url=bridge.URL+'/mcp',headers=bridge.headers())
    res=req('POST',MCP+'test',json=data)
    print('native discovery',res.get('ok'),list(res.keys()),str(res.get('error'))[:100])
    assert res['ok']
    if (T/'server.json').exists():return
    assert not any(x['display_name']==NAME or x['url']==data['url'] for x in get(MCP))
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
