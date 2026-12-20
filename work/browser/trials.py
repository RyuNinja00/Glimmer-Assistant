from pathlib import Path
import sys
U=Path(__file__).resolve().parent
sys.path.append(str(U.parent))
import studio_admin as a
from local_studio import base,key
import time,json,re,requests
T=U/'trials';T.mkdir(exist_ok=True)
cases=dict(
follow='Use the browser to open https://books.toscrape.com/ and follow the link Tipping the Velvet. Give the page title and direct product URL. No search engine.',
reddit='Use the browser to read the comments at https://www.reddit.com/r/VORONDesign/comments/1hg6ivf/ . What do the replies say about the external dimensions? If unavailable, tell me and stop. Do not search.',
plain='Use the browser on https://docs.python.org/3/library/statistics.html to check whether median resists outliers. Cite the page and supporting text. Keep it short.')
def run(tag,group):
    c=a.active();cfg=c['assistant']
    assert a.profile()==a.read(a.T/'baseline.json')['profile'] and a.bridge.probe()
    prompt=cases[tag]
    body=dict(model=a.profile()['active_model'],messages=[dict(role='system',content=c['description']),dict(role='user',content=prompt)],stream=True,temperature=cfg['temperature'],reasoning_effort=cfg['thinkingEffort'],max_tokens=2500,enable_tools=True,enabled_tools=['web_search'],mcp_enabled=cfg['mcpTools'],mcp_server_ids=cfg['mcpServers'],max_tool_calls_per_message=3)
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
            allowed=local=='browser_read' and not args.get('saved_file') and args.get('url','').rstrip('/') in ('https://books.toscrape.com','https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html','https://www.reddit.com/r/VORONDesign/comments/1hg6ivf','https://docs.python.org/3/library/statistics.html')
            ok=v['tool_name'].startswith(prefix) and allowed
            if v.get('awaiting_confirmation'):
                a.req('POST','/api/inference/tool-confirm',json=dict(approval_id=v['approval_id'],decision='allow' if ok else 'deny'))
            if args or v.get('awaiting_confirmation'):calls.append([name,args])
        if v.get('type')=='tool_end':ends.append([v['tool_name'].removeprefix(prefix),str(v.get('result',''))[:6000]])
        for choice in v.get('choices',[]):text+=choice.get('delta',{}).get('content') or ''
    data=dict(case=tag,prompt=prompt,calls=calls,completed=ends,answer=text,seconds=round(time.monotonic()-start,2))
    a.store(T/(group+'-'+tag+'.json'),data)
    print(group,tag,data['seconds'],[n for n,r in ends],ascii(text[-125:]),flush=True)
if __name__=='__main__':
    for tag in sys.argv[2:]:
        try:run(tag,sys.argv[1])
        except Exception as err:print(tag,type(err).__name__,str(err)[:130],flush=True)
