from local_studio import base,key,status
import requests,re
def api(method,path,**kwargs):
    s=requests.Session()
    s.trust_env=False
    return s.request(method,base+path,headers={'Authorization':'Bearer '+key},timeout=160,allow_redirects=False,**kwargs)
if __name__=='__main__':
    r=api('GET','/openapi.json')
    print(r.status_code)
    if r.ok:
        paths=r.json()['paths']
        for term in ['mcp/servers','/skills','/projects','/assistants','/memory','/chat/completions','instructions']:
            print(' '.join(p for p in paths if term in p)[:380])
    print('profile',status().get('active_model'))
