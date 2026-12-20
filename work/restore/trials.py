from pathlib import Path
import sys
U=Path(__file__).resolve().parent
sys.path.append(str(U.parent))
import studio_admin as a
from local_studio import base,key
import time,json,re,requests
T=U/'trials';T.mkdir(exist_ok=True)
cases=dict(
fetch='Test the built-in Studio web_search tool in URL mode. Use web_search with url https://docs.python.org/3/library/statistics.html only, no MCP tools or general search. Report if the fetch tool could retrieve the title and median section.',
amazon='Use browser_read on https://www.amazon.com/dp/B07DC3XFYW . Is there a verified current price? If the page asks for action, state exactly what happened. No search.',
shop='Use shop_compare with query "6 inch stainless steel digital caliper", stores ["amazon.com"], max_pages 1. Show up to two actual product links if found. Identify unverified leads. Do not use other tools.',
calc='Test the Studio native Python tool. Run exactly print(6*7) with that tool, no other statements or tools. If it fails, report the failure.',

follow='Use the browser to open https://books.toscrape.com/ and follow the link Tipping the Velvet. Give the page title and direct product URL. No search engine.',
reddit='Use the browser to read the comments at https://www.reddit.com/r/VORONDesign/comments/1hg6ivf/ . What do the replies say about the external dimensions? If unavailable, tell me and stop. Do not search.',
plain='Use the browser on https://docs.python.org/3/library/statistics.html to check whether median resists outliers. Cite the page and supporting text. Keep it short.')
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
            allowed=local=='browser_read' and not args.get('saved_file') and args.get('url','').rstrip('/') in ('https://www.amazon.com/dp/B07DC3XFYW','https://books.toscrape.com','https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html','https://www.reddit.com/r/VORONDesign/comments/1hg6ivf','https://docs.python.org/3/library/statistics.html')
            if tag=='shop' and local=='shop_compare' and args.get('stores')==['amazon.com'] and args.get('query')=='6 inch stainless steel digital caliper' and not args.get('urls') and not args.get('saved_files') and args.get('max_pages')==1:allowed=True
            ok=(v['tool_name'].startswith(prefix) and allowed) or (tag=='calc' and v['tool_name']=='python' and str(args.get('code','')).replace(' ','').strip()=='print(6*7)')
            if tag=='fetch':ok=v['tool_name']=='web_search' and args.get('url')=='https://docs.python.org/3/library/statistics.html' and not args.get('query')
            if v.get('awaiting_confirmation'):
                a.req('POST','/api/inference/tool-confirm',json=dict(approval_id=v['approval_id'],decision='allow' if ok else 'deny'))
            if args or v.get('awaiting_confirmation'):calls.append([name,args])
        if v.get('type')=='tool_end':ends.append([v['tool_name'].removeprefix(prefix),str(v.get('result',''))[:6000]])
        for choice in v.get('choices',[]):text+=choice.get('delta',{}).get('content') or ''
    data=dict(case=tag,prompt=prompt,calls=calls,completed=ends,answer=text,seconds=round(time.monotonic()-start,2))
    a.store(T/(group+'-'+tag+'.json'),data)
    print(group,tag,data['seconds'],[n for n,r in ends],ascii(text[-125:]),flush=True)
if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3 or not re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',sys.argv[1]):
        raise SystemExit('Run with assertions enabled and supply a group and case names')
    failures=0
    for tag in sys.argv[2:]:
        try:run(tag,sys.argv[1])
        except Exception as err:
            failures+=1
            print(tag,type(err).__name__,str(err)[:130],flush=True)
    if failures:raise SystemExit(1)
