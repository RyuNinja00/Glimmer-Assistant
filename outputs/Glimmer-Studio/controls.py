"""Controls only the connector created by Glimmer Workshop on this PC."""
import sys, json
from pathlib import Path
import requests,psutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge
from unsloth_cli.commands import start as studio
base='http://127.0.0.1:8888'
def read(name):
    return json.loads((bridge.WORK/name).read_bytes())
def stop_local():
    if not bridge.probe():return
    # Only the process started by bridge.launch with an exact script/argument match.
    for p in psutil.process_iter(['name','pid']):
        if (p.info['name'] or '').lower()!='pythonw.exe':continue
        try:
            command=p.cmdline()
            expected=Path(sys.executable).with_name('pythonw.exe').resolve()
            parent=p.parent()
            if (len(command)==5 and (Path(command[0]).resolve()==expected
                or (parent and Path(parent.exe()).resolve()==expected and parent.cmdline()[1:]==command[1:]))
                and command[1:3]==['-I','-B'] and command[4]=='serve' and Path(command[3]).resolve()==(bridge.D/'bridge.py').resolve()
                and any(c.status=='LISTEN' and c.laddr==('127.0.0.1',18871) for c in p.net_connections('tcp'))):
                p.terminate()
                p.wait(timeout=8)
                return
        except (psutil.NoSuchProcess,psutil.AccessDenied):continue
    if bridge.probe():raise RuntimeError('Could not verify the workshop process. No process was stopped.')
def tool_names():
    import workshop
    tools=workshop.server._tool_manager.list_tools()
    tools=[t for t in tools if workshop.advertised(t.name)]
    names={tool.name for tool in tools}
    if not names or len(names)!=len(tools):
        raise RuntimeError('Workshop tool inventory missing or repeated')
    return names


def toggle(on):
    token=studio._agent_api_key(base,None)
    session=requests.Session()
    session.trust_env=False
    session.headers['Authorization']='Bearer '+token
    def call(path,method='GET',**kwargs):
        r=session.request(method,base+path,timeout=25,allow_redirects=False,**kwargs)
        r.raise_for_status()
        return r.json()
    root='/api/mcp/servers/'
    saved=read('server.json')
    def current():
        row=next((s for s in call(root) if s['id']==saved['id']),None)
        if not row or row['display_name']!=saved['display_name'] or row['url']!=bridge.URL+'/mcp':
            raise RuntimeError('Connector identity changed. No changes made.')
        return row
    existing=current()
    if on:bridge.launch()
    if existing['is_enabled']!=on:
        call(root+saved['id'],'PUT',json={'is_enabled':on})
    if current()['is_enabled']!=on:raise RuntimeError('Unsloth Studio did not confirm the switch')
    if on:
        res=call(root+saved['id']+'/refresh','POST')
        expected=tool_names()
        if (not res.get('ok') or res.get('tool_count')!=len(expected)
                or {t['name'] for t in call(root+saved['id']+'/tools')}!=expected):
            raise RuntimeError('Please check connector status in Unsloth Studio')
    else:stop_local()
    print('Workshop connected and verified.' if on else 'Workshop connector disabled. Other Unsloth Studio settings and all files retained.')
if __name__=='__main__':
    if sys.argv[1:] not in (['enable'],['disable']):raise SystemExit('Choose enable or disable')
    toggle(sys.argv[1]=='enable')
