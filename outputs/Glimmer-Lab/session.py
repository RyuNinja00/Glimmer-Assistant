"""Unsloth Studio integration. Keep Unsloth imports out of offline commands."""
import sys,json,subprocess
from pathlib import Path
import lab
def main():
    if len(sys.argv)<3 or sys.argv[2] not in ('run','design'):
        return lab.main()
    mode=None
    if sys.argv[2]=='design':
        if len(sys.argv)!=5 or sys.argv[3] not in ('tray','plate','part'):
            raise SystemExit('Lab.cmd PROJECT design tray|plate "instructions"')
        mode=sys.argv[3]
        schema=json.loads((lab.HOME/(mode+'.json')).read_text())
        example=json.dumps({k:[] if k=='holes' else 0 for k in schema})
        details=('Height includes cover, clearance is per side. Width and depth are external. Slots run along depth. Use integer count slots.' if mode=='tray' else 'Holes are [x,y,diameter] in mm with XY origin at plate center. Height means thickness.')
        if mode=='part':
            details='Use {"ops":[...]} with up to 60 ordered [action,primitive,cx,cy,cz,A,B,C] arrays. Centers, not corners. action add or cut. box has A B C sizes along XYZ. cylX cylY cylZ have A diameter, B length, C zero. Extend cuts beyond walls. One connected solid after each operation, no redundant cuts.'
        sys.argv[2:]=['run','Read the relevant project specifications and saved decisions. '+sys.argv[4]+' Write only valid numeric JSON in model.json with exactly the keys of this format example. Derive values from the specifications, do not blindly copy the example. All dimensions in millimetres. '+details+' Example '+example,'--edit','model.json']
    from unsloth_cli.commands import start as studio
    base='http://127.0.0.1:8888'
    key=studio._agent_api_key(base,None)
    def status():return studio._model_status(base,key)
    def runtime(s):return studio._resident_runtime_payload(s,{})
    def post(p):studio._http_json('POST',base+'/api/inference/load',key,p,timeout=300,error='Unsloth Studio load failed')
    old=status()
    if 'Glimmer' not in str(old.get('active_model')) or old.get('parallel_slots')!=1 or old.get('context_length') not in (49152,65536):
        raise SystemExit('Load the tested single-slot Glimmer profile at 48K or 64K first.')
    original=dict(runtime(old),model_path=old['model_identifier'],gguf_variant=old['gguf_variant'])
    try:
        if old['context_length']!=65536 or old.get('speculative_type')!='auto':
            post(dict(original,max_seq_length=65536,speculative_type='auto'))
        s=status()
        if s['active_model']!=old['active_model'] or s['context_length']!=65536:raise RuntimeError('Unexpected profile')
        folder=lab.main()
    finally:
        s=status()
        if s.get('active_model') and s.get('active_model')!=old['active_model']:raise RuntimeError('Another model was selected. Left that session untouched.')
        if runtime(s)!=runtime(old) or not s.get('active_model'):post(original)
        s=status()
        if s.get('active_model')!=old['active_model'] or runtime(s)!=runtime(old):raise RuntimeError('Verify the Unsloth Studio profile manually.')
        print('Verified Unsloth Studio rollback',s['context_length'])
    if mode:
        python=lab.HOME.parent.parent/'work/cad-env/Scripts/python.exe'
        subprocess.run([str(python),'-I',str(lab.HOME/'cad.py'),mode,str(folder/'copy/model.json'),str(folder/'geometry')],check=True)
        from preview import viewer
        viewer(folder/'geometry')
        print('Geometry',folder/'geometry')
    return folder
if __name__=='__main__':main()
