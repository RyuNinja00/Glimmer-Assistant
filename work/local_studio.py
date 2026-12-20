from unsloth_cli.commands import start as studio
base='http://127.0.0.1:8888'
key=studio._agent_api_key(base,None)
def status():
    return studio._model_status(base,key)
if __name__=='__main__':
    s=status()
    print({k:v for k,v in s.items() if k in ('model_name','model_id','model_path','active_model','gpu_layers','gpu_memory_mode','cache_type_kv','speculative_type','requested_context_length','context_length','disable_vision','requested_n_ubatch','n_ubatch','n_batch','parallel_slots')})
    print([k for k in s if 'model' in k or 'ref' in k])
    print([m.get('id') for m in studio._loaded_models(base,key)])
