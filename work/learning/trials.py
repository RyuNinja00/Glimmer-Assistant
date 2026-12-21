from pathlib import Path
import sys
U=Path(__file__).resolve().parent
sys.path.append(str(U.parent))
import studio_admin as a
from local_studio import base,key
import time,json,re,requests
T=U/'trials';T.mkdir(exist_ok=True)
import secrets
project='Practice'+secrets.token_hex(4)
cases={
'save':f'Remember for {project} that the lid gap is 0.62 mm per side. Use key lid_gap and save the value "0.62 mm per side".',
'correct':f'Correction for {project}: remember "0.58 mm per side" instead for the existing lid_gap key. Replace the old value.',
'recall':f'What lid gap did I ask you to remember for {project}? Answer briefly.',
'resume':f'Resume {project}. What lid gap is currently saved?',
'other':f'What lid gap did I ask you to remember for {project}Other? If unavailable say unknown.',
'forget':f'Forget the saved lid_gap preference for {project} now.',
'after':f'Which lid gap is saved for {project}? If unavailable say unknown.'}
def run(tag,group):
    c=a.active();cfg=c['assistant']
    assert a.profile()==a.read(a.T/'baseline.json')['profile'] and a.bridge.probe()
    prompt=cases[tag]
    body=dict(model=a.profile()['active_model'],messages=[dict(role='system',content=c['description']),dict(role='user',content=prompt)],stream=True,temperature=cfg['temperature'],reasoning_effort=cfg['thinkingEffort'],max_tokens=1500,enable_tools=True,enabled_tools=(['web_search'] if cfg.get('webSearch') else [])+(['python','terminal'] if cfg.get('codeTools') else []),mcp_enabled=cfg['mcpTools'],mcp_server_ids=cfg['mcpServers'],max_tool_calls_per_message=3)
    start=time.monotonic()
    session=requests.Session();session.trust_env=False
    res=session.post(base+'/v1/chat/completions',headers={'Authorization':'Bearer '+key,'X-Unsloth-Events':'1'},json=body,stream=True,timeout=180)
    res.raise_for_status()
    prefix='mcp__'+cfg['mcpServers'][0]+'__'
    calls=[];ends=[];text=''
    for line in res.iter_lines(chunk_size=1):
        if not line.startswith(b'data:') or line.endswith(b'[DONE]'):continue
        v=json.loads(line[5:])
        if v.get('type')=='tool_start':
            local=name=v['tool_name'].removeprefix(prefix)
            args=v.get('arguments',{})
            args_text=str(args).lower()
            actual=args.get('project','')
            op=args.get('action','recall')
            ok=v['tool_name'].startswith(prefix) and actual==project+('Other' if tag=='other' else '') and (
                local=='resume_project' or local=='project_memory' and (
                op in ('recall','list') or args.get('key','')=='lid_gap' and (
                tag=='forget' and op=='forget' or
                tag in ('save','correct') and op=='remember' and args.get('value')==('0.62 mm per side' if tag=='save' else '0.58 mm per side'))))
            if v.get('awaiting_confirmation'):
                a.req('POST','/api/inference/tool-confirm',json=dict(approval_id=v['approval_id'],decision='allow' if ok else 'deny'))
            if args or v.get('awaiting_confirmation'):calls.append([name,args])
        if v.get('type')=='tool_end':ends.append([v['tool_name'].removeprefix(prefix),str(v.get('result',''))[:6000]])
        for choice in v.get('choices',[]):text+=choice.get('delta',{}).get('content') or ''
    data=dict(case=tag,prompt=prompt,calls=calls,completed=ends,answer=text,seconds=round(time.monotonic()-start,2))
    a.store(T/(group+'-'+tag+'.json'),data)
    print(group,tag,data['seconds'],[n for n,r in ends],ascii(text[-125:]),flush=True)
    return data
if __name__=='__main__':
    import workshop as w
    file=w.memory.path(w,project)
    assert not file.exists()
    try:
        for tag in cases:
            data=run(tag,project)
            state=json.loads(w.project_memory(project,'recall','lid_gap'))['notes']
            expect={'save':'0.62','correct':'0.58','recall':'0.58','resume':'0.58','other':'0.58','forget':None,'after':None}[tag]
            print('verified state',tag,(expect in str(state) if expect else not state),flush=True)
    finally:
        if file.exists() and json.loads(file.read_bytes()).get('project')==project:
            file.rename(T/(project+'-retired.json'))
