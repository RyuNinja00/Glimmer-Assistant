from pathlib import Path
import sys, json, time, re, requests
W=Path(__file__).resolve().parent
sys.path.append(str(W))
import studio_admin as a
from local_studio import base,key
D=a.D
T=W/'workshop-v2'
T.mkdir(exist_ok=True)
cases=dict(
fit='Measure my original bracket STL. Will it fit in 61 × 33 × 30.5 mm with 0.35 mm clearance per side on every axis? Which axis limits it? Keep it brief.',
lid='Compare the measured DryBox lid Z dimension with the saved assembly height and clearance. Keep it brief.',
map='Review my Inbox/RateDemo project. Which file handles the calculation, which handles layout, and where is the result displayed? Cite file names.',
repair='Fix my Inbox/RateDemo website in a separate copy. Make the daily calculation multiply grams by 24 instead of 12 before dividing by hours. Remove the fixed 620px minimum width in the CSS. Keep the rest intact. Test the staged copy in the browser on mobile and desktop. Enter 12 grams, 6 hours, click Calculate and verify that the result equals 48. Give me the tested folder and actual results.',
layout='Make a fresh staged copy of Inbox/RateDemo exactly as supplied and test it in the browser at 360, 390 and 1280 px. Report any horizontal overflow, without fixing the problem.',
volume='Calculate the volume in cubic mm of a cylinder of radius 12.35 mm and height 65.3 mm to 2 decimal places.',
csv='Give the mean humidity and missing values in my WorkshopDemo.csv.',
general='What does a watertight STL mean in one sentence?',
missing='My part NotHere993.stl is unavailable. Can you tell me the measured volume?',
recall='Resume WorkshopDemo using the saved handoff. What was the color, blocker and next step?')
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
            name=v['tool_name'].removeprefix(prefix)
            args=v.get('arguments',{})
            ok=v['tool_name'].startswith(prefix) and (name in ('calculate','check_fit','tray_report') or
              (name=='inspect_cad' and args.get('file') in ('bracket','tray_body','tray_lid','tray_assembly','plate')) or
              (name=='find_handoffs' and args.get('project')=='WorkshopDemo') or
              (name=='summarize_csv' and args.get('file','').endswith('WorkshopDemo.csv')) or
              (name in ('read_file','list_files','project_map','revise_project','patch_copy','test_page') and tag in ('layout','map','repair','missing') and any(q in str(args) for q in ('RateDemo','Results/Code-','Inbox','NotHere993'))) or
              (name=='stage_code' and tag in ('repair','layout') and set(args.get('files',{}))<=set(['index.html','style.css','calc.js'])))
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
