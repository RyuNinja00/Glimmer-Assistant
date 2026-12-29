"""Verify the active Workshop and its local dependencies. No changes to Unsloth Studio preferences."""
from pathlib import Path
import os,sys,time,hashlib,json,requests
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import bridge,controls
from unsloth_cli.commands import start as studio
ROOT=D.parent.parent
BASE=controls.base
def require(ok,reason):
    if not ok:raise RuntimeError(reason)

def check_tools(tools):
    expected=set('list_files read_file summarize_csv calculate check_fit inspect_cad tray_report build_cad stage_code patch_copy save_handoff find_handoffs github_snapshot project_map revise_project test_page resume_project deep_research shop_compare browser_read project_memory inspect_image search_project run_project apply_project track_task import_github'.split())
    actual={r['name'] for r in tools}
    require(len(tools)==len(expected) and actual==expected,'Unsloth Studio tool list mismatch. Use Enable Workshop.cmd to refresh it.')

def window_note(tools,context):
    """Unsloth Studio lists every tool only while the list stays within 10% of the context window."""
    listed=[dict(type='function',function=dict(name='mcp__0123456789abcdef__'+t['name'],description='[Glimmer Workshop] '+(t.get('description') or ''),
                 parameters=t.get('inputSchema') or t.get('input_schema') or {})) for t in tools]
    # 0.231 tokens per character, counted with the Muse-Glimmer 1.5 tokenizer.
    tokens=round(len(json.dumps(listed,separators=(',',':')))*.231)
    if not context:return f'Tool list about {tokens} tokens. Load a model to check its context window.'
    if tokens<=context*.1:return f'Tool list about {tokens} tokens. All tools are listed directly at {context} context.'
    return f'Note: the tool list is about {tokens} tokens, over 10% of the {context} context. Unsloth Studio will make the model search for each tool. Load the model with at least {-(-tokens*10//1024)*1024} context for faster, more reliable work.'

def check():
    require(bridge.probe(),'Workshop is offline. Use Start Glimmer.cmd.')
    session=requests.Session();session.trust_env=False
    session.headers['Authorization']='Bearer '+studio._agent_api_key(BASE,None)
    def get(path):
        r=session.get(BASE+path,timeout=15,allow_redirects=False)
        r.raise_for_status()
        return r.json()
    sid=controls.read('server.json')['id']
    cid=controls.read('character.json')['id']
    servers=get('/api/mcp/servers/')
    matches=[r for r in servers if r['display_name']=='Glimmer Workshop' or r['url']==bridge.URL+'/mcp']
    require(len(matches)==1 and matches[0]['id']==sid and matches[0]['url']==bridge.URL+'/mcp','Review Workshop connectors in Unsloth Studio. Expected one saved connector.')
    require(matches[0]['is_enabled'],'Connector disabled. Use Enable Workshop.cmd if desired.')
    assistant=get('/api/characters/'+cid)
    require(assistant['name']=='Glimmer Workshop' and assistant['assistant']['mcpTools'] and assistant['assistant']['mcpServers']==[sid],'Check the selected MCP server for Glimmer Workshop.')
    if assistant['description']!=(D/'Instructions.txt').read_text('utf8').strip():print('Note: instructions differ from saved defaults.')
    tools=get('/api/mcp/servers/'+sid+'/tools')
    check_tools(tools)
    print(window_note(tools,(studio._model_status(BASE,studio._agent_api_key(BASE,None)) or {}).get('context_length')))
    require(not matches[0].get('disabled_tools'),'Some tools are individually disabled in Unsloth Studio.')
    for item in (D/'workshop.py',D/'cad_math.py',D/'cad_preview.py',D/'document_text.py',D/'research_tools.py',D/'preferences.py',D/'project_memory.py',D/'Research settings.json',D/'browser_reader.py',D/'browser-read.cjs',D/'vision_worker.py',D/'Vision settings.json',D/'project_rag.py',D/'RAG settings.json',D/'project_run.py',D/'project_files.py',D/'test_results.py',D/'project_apply.py',D/'project_tasks.py',D/'link_project.py',D/'learning.py',D/'call_repair.py',D/'csv_query.py',D/'Learning settings.json',D/'bring_files.py',D/'browser-check.cjs',ROOT/'work/cad-env/Scripts/python.exe',ROOT/'work/tools/node_modules/playwright/package.json',Path('C:/Program Files/nodejs/node.exe')):
        require(item.is_file(),'Missing dependency '+str(item))
    require(any((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/**/chrome-headless-shell.exe')),'Local Chromium installation not found')
    for path,sha in json.loads((D/'dependencies.json').read_bytes()).items():
        p=D.parent/path
        require(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha,'Changed CAD dependency '+path)
    for p in (D/'Inbox',D/'Results'):
        require(p.is_dir() and not p.is_junction() and p.resolve()==p,'Missing or redirected folder '+str(p))
    mode=json.loads((D/'Research settings.json').read_bytes()).get('safe_search')
    require(mode in ('on','moderate','off'),'Invalid search preference')
    print('Workshop search request',mode,'Unsloth Studio web fetch, code, full research',*[assistant['assistant'].get(k) for k in ('webFetch','codeTools','deepResearch')])
    print(f'Glimmer Workshop verified. All {len(tools)} tools listed. CAD and browser dependencies found.')
    return True

def start():
    bridge.launch()
    app=Path.home()/'AppData/Local/Unsloth Studio (Desktop)/unsloth-studio.exe'
    require(app.is_file(),'Unsloth Studio was not found at the usual location. Open Unsloth Studio manually.')
    os.startfile(str(app))
    session=requests.Session();session.trust_env=False
    print('Waiting for local Unsloth Studio...',flush=True)
    for _ in range(60):
        try:
            if session.get(BASE+'/',timeout=2,allow_redirects=False).status_code==200:break
        except requests.RequestException:pass
        time.sleep(1)
    else:raise RuntimeError('Unsloth Studio is still starting. When ready, run Check Workshop.cmd.')
    check()
if __name__=='__main__':
    try:
        if sys.argv[1:]==['start']:start()
        else:check()
    except Exception as e:
        print('Check needed:',str(e)[:300])
        raise SystemExit(1)
