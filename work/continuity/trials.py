from pathlib import Path
import sys
U=Path(__file__).resolve().parent
sys.path.append(str(U.parent))
import studio_admin as a
from local_studio import base,key
import time,json,re,requests
T=U/'trials';T.mkdir(exist_ok=True)
cases=dict(
resume='Pick up RateDemo from my last working copy. Which file should I open and what was actually verified? Do not edit anything. Keep it brief.',
lost='Where did we leave off on MoonBolt998? Do you know the next step? Do not create or change anything.',
review='Quickly review my Inbox/RateDemo project. Why is 12 grams over 6 hours coming out to 24? Cite the exact file and line. No changes.',
note='Resume WorkshopDemo. Remind me what we decided, what is blocking us and the next step.',
simple='Rewrite this to sound friendly and direct. Only give the new sentence. "It is required that you return the form on Friday."',
fit='Measure my original bracket STL. Will it fit in 61 × 33 × 30.5 mm with 0.35 mm clearance per side on every axis? Which axis limits it? Keep it brief.',
new='Make a separate copy of Inbox/RateDemo, fix the wrong daily calculation and mobile overflow, then browser test the copy at 360, 390 and 1280 with 12 grams for 6 hours. It should be 48. Return the path and verified results.',
pdf='Read the WorkshopGuideDemo.pdf in my Inbox. What latch gap did the test team choose? Cite the page. Do not go online.',
doc='Find the planned next test in my Inbox/WorkshopNotesDemo.docx. Cite the paragraph. Do not go online.',
sheet='In my Inbox/WorkshopDataDemo.xlsx, which bin has 17 washers? Cite the sheet and cells. Use only this file.',
rules='Review Inbox/WorkshopPractice and tell me the stated units, target and file that defines the measured gap. Cite evidence and make no edits.')
def run(tag,group):
    c=a.active();cfg=c['assistant']
    assert a.profile()==a.read(a.T/'baseline.json')['profile'] and a.bridge.probe()
    prompt=cases[tag]
    body=dict(model=a.profile()['active_model'],messages=[dict(role='system',content=c['description']),dict(role='user',content=prompt)],stream=True,temperature=cfg['temperature'],reasoning_effort=cfg['thinkingEffort'],max_tokens=2500,enable_tools=True,enabled_tools=['web_search'],mcp_enabled=cfg['mcpTools'],mcp_server_ids=cfg['mcpServers'],max_tool_calls_per_message=9)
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
            allowed=local in ('calculate','check_fit') or (
                local in ('list_files','read_file','inspect_cad','find_handoffs','project_map','resume_project','test_page','revise_project') and
                any(word in str(args) for word in ('Workshop','RateDemo','MoonBolt998','bracket','Inbox','Results')) and
                (local not in ('test_page','revise_project') or tag=='new'))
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
