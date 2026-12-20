from local_studio import *
import htrials as trials,sys,json
from pathlib import Path
orig=json.loads((Path(__file__).parent/'sweep1/original.json').read_bytes())
def set_context(n):
    studio._http_json('POST',base+'/api/inference/load',key,dict(orig,max_seq_length=n),timeout=240,error='reload failed')
    check(n)
def check(n):
    s=status()
    assert s['model_identifier']==orig['model_path'] and s['context_length']==n and s['parallel_slots']==1
    for k in ['cache_type_kv','speculative_type','gpu_layers','disable_vision']:assert s[k]==orig[k]
    print('Verified',n,flush=True)
check(49152)
assert studio._resident_runtime_payload(status(),{}) == {k:v for k,v in orig.items() if k not in ('model_path','gguf_variant')}
try:
    set_context(65536)
    for name in sys.argv[1:]:
        assert '64' in name
        if not trials.run(name):break
        check(65536)
finally:
    set_context(49152)
    assert studio._resident_runtime_payload(status(),{}) == {k:v for k,v in orig.items() if k not in ('model_path','gguf_variant')}
    print('Restored all runtime fields')

