from local_studio import *
from pathlib import Path
import subprocess,sys,json
w=Path(__file__).resolve().parent
s=status()
orig=dict(model_path=s['model_identifier'],gguf_variant=s['gguf_variant'],**studio._resident_runtime_payload(s,{}))
assert 'Glimmer' in s['active_model'] and s['context_length']==49152
(w/'lab-rollback.json').write_text(json.dumps(orig))
try:
    studio._http_json('POST',base+'/api/inference/load',key,dict(orig,max_seq_length=65536),timeout=240,error='load failed')
    assert status()['context_length']==65536
    subprocess.run([sys.executable,str(w.parent/'outputs/Glimmer-Lab/lab.py'),str(w/'TrayDesign'),'run','Read the complete housing, fabrication and airflow files and format.json, and use the saved fit decision. Write tray.json using the exact numeric keys of format.json, in mm. Compute outer width and depth from shelf margins. Height is closed height including cover. Use the specified ventilation slots and walls. No markdown.','--edit','tray.json'],check=True)
finally:
    studio._http_json('POST',base+'/api/inference/load',key,orig,timeout=240,error='restore failed')
    a=status()
    assert a['active_model']==s['active_model'] and studio._resident_runtime_payload(a,{})==studio._resident_runtime_payload(s,{})
    print('Verified rollback',flush=True)
