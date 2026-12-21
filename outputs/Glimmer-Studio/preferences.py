"""Owner controls. This is a local command, never exposed as an MCP tool."""
from pathlib import Path
import argparse,json,os,sys,tempfile
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import controls,requests
from unsloth_cli.commands import start as studio
settings=D/'Research settings.json'
def apply_choices(cfg,choices):
    opts=dict(cfg)
    for name in ('webFetch','deepResearch','codeTools','webSearch'):
        if choices.get(name) in ('on','off'):opts[name]=choices[name]=='on'
    return opts
def save_search(value):
    if value not in ('on','moderate','off'):raise ValueError('Choose on, moderate or off')
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',delete=False,dir=D,encoding='utf8') as handle:
            tmp=Path(handle.name)
            json.dump({'safe_search':value},handle,indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp,settings)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--filter',choices=['on','moderate','off'])
    parser.add_argument('--interactive',action='store_true')
    for k in ('webFetch','deepResearch','codeTools','webSearch'):parser.add_argument('--'+k,choices=['on','off'])
    a=parser.parse_args()
    if a.filter and not any([a.webFetch,a.deepResearch,a.codeTools,a.webSearch,a.interactive]):
        save_search(a.filter);print('Workshop search filter request saved:',a.filter);return
    session=requests.Session();session.trust_env=False
    session.headers['Authorization']='Bearer '+studio._agent_api_key(controls.base,None)
    url=controls.base+'/api/characters/'+controls.read('character.json')['id']
    def card():
        res=session.get(url,timeout=12,allow_redirects=False);res.raise_for_status()
        data=res.json()
        if data.get('name')!='Glimmer Workshop' or data['assistant']['mcpServers']!=[controls.read('server.json')['id']]:
            raise RuntimeError('Unexpected assistant or connector. No changes.')
        return data['assistant']
    before=card()
    opts=vars(a)
    mode=json.loads(settings.read_bytes())['safe_search']
    print('Workshop search filter request:',mode)
    labels={'webFetch':'Unsloth Studio public web fetch','deepResearch':'Unsloth Studio full research workflow','codeTools':'Unsloth Studio code tools','webSearch':'Unsloth Studio native search'}
    for key,label in labels.items():print(label,'on' if before.get(key) else 'off')
    if a.interactive:
        print('Press Enter to keep any setting. The search request only affects Workshop search providers. Local code runs use Unsloth Studio permissions.')
        opts['filter']=input('Search filter request [on/moderate/off] ').strip().lower()
        for k,v in labels.items():opts[k]=input(v+' [on/off] ').strip().lower()
    for k in labels:
        if opts[k] and opts[k] not in ('on','off'):raise ValueError('Unknown setting')
    if a.filter and a.filter not in ('on','moderate','off'):raise ValueError('Unknown search filter')
    after=apply_choices(before,opts)
    if after!=before:
        if card()!=before:raise RuntimeError('Settings changed concurrently. Try again.')
        res=session.patch(url,json={'assistant':after},timeout=15,allow_redirects=False)
        res.raise_for_status()
        if card()!=after:raise RuntimeError('Unsloth Studio settings did not match. Check the saved assistant.')
        print('Unsloth Studio settings verified. Start a fresh chat.')
    if a.filter:save_search(a.filter);print('Workshop search preference saved.')
if __name__=='__main__':main()
