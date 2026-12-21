"""Synthetic cross-session recall. Alternating condition order. No stored user material."""
import sys,time,json,tempfile,re,requests
from pathlib import Path
U=Path(__file__).resolve().parent
W=U.parent
D=W.parent/'outputs/Glimmer-Studio'
sys.path.insert(0,str(D))
import workshop as w, project_memory as m,pi_advice as pi
pi.PI=W/'pi-harness/node_modules/@earendil-works/pi-coding-agent'
from unsloth_cli.commands import start as studio
base='http://127.0.0.1:8888';key=studio._agent_api_key(base,None)
model=studio._model_status(base,key)['active_model']
assert 'Glimmer' in model
s=requests.Session();s.trust_env=False
def native(q,ctx):
    body=dict(model=model,messages=[dict(role='system',content='Use the supplied local project facts. Prefer explicit corrections over stale history. Return UNKNOWN when unsupported.'),
        dict(role='user',content='Project evidence: '+json.dumps(ctx)+'\n'+q)],temperature=0.15,reasoning_effort='medium',max_tokens=720,stream=False,enable_tools=False)
    res=s.post(base+'/v1/chat/completions',json=body,headers={'Authorization':'Bearer '+key},timeout=100)
    res.raise_for_status()
    return res.json()['choices'][0]['message']['content'].split('</think>')[-1].strip()
cases=[('TrayDemo','lid gap','Set the lid gap to 0.62 mm per side.','What gap per side do I use for this lid? Reply only with the number in mm.','0.62'),
 ('SiteDemo','mobile width','The narrowest required mobile width is 347 pixels.','What is our narrowest required mobile width? Reply only with the number.','347'),
 ('SupplyDemo','pack count','The purchase lot is 37 units per pack.','What is our agreed pack count? Reply only with the number.','37'),
 ('OtherDemo','fixture width','The spare width is 21.','What is our agreed pack count? Reply only with the number.','UNKNOWN')]
def run():
    out=[]
    for project,k,v,q,expected in cases:
        if project=='TrayDemo':m.edit(w,project,'remember',k,'The lid gap was 0.81 mm.')
        m.edit(w,project,'remember',k,v)
        w.save_handoff(project,v,[])
        for n in range(3):w.save_handoff(project,'Reviewed prototype '+str(n),['Check alignment'])
    for index,(project,k,v,q,expected) in enumerate(cases):
        history=json.loads(w.find_handoffs(project))[:2]
        assert len(history)==2 and all('Reviewed prototype' in body and expected not in body and v not in body for _,body in history)
        old=dict(project=project,handoffs=[['recent '+str(i),body] for i,(_,body) in enumerate(history)])
        new=dict(old,memory=m.context(w,project,q))
        q+=' If it is not specified say UNKNOWN. No other words.'
        conditions=['studio-prior','studio-memory','pi-prior','pi-memory']
        if index%2:conditions.reverse()
        for label in conditions:
            ctx=new if label.endswith('memory') else old
            start=time.monotonic()
            try:
                answer=(pi.advise if label.startswith('pi') else native)(q,ctx)
                ok=answer.strip(' \n*.')==expected
                outcome=answer[:90]
            except Exception as e:ok=False;outcome='error '+type(e).__name__
            row=dict(project=project,condition=label,seconds=round(time.monotonic()-start,2),expected=expected,answer=outcome,passed=ok)
            print(project,label,row['seconds'],ascii(outcome),ok,flush=True)
            out.append(row)
            (U/('comparison'+suffix+'.json')).write_text(json.dumps(out,indent=2),encoding='utf8')
if __name__=='__main__':
    suffix=sys.argv[1] if len(sys.argv)>1 else ''
    assert re.fullmatch('[a-z0-9_-]{0,24}',suffix) and not (U/('comparison'+suffix+'.json')).exists()
    with tempfile.TemporaryDirectory(dir=U) as t:
        root=Path(t);w.ROOT=root;w.BOX=root/'Inbox';w.OUT=root/'Results';w.BOX.mkdir();w.OUT.mkdir()
        run()
