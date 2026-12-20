import sys,json
from pathlib import Path
W=Path(__file__).resolve().parent
sys.path.append(str(W))
if len(sys.argv)==1:sys.argv.append('scan')
import studio_admin as a
def inventory():
    rows=a.get(a.CHAR)['characters']
    servers=a.get(a.MCP)
    names=lambda x:any(n in str(x).lower() for n in ('glimmer','workshop'))
    print("Matching assistants",[(c['name'],c['id']==a.active()['id'],c.get('favorite')) for c in rows if names(c['name'])])
    print("Server count",len(servers),"Workshop connections",[(s['display_name'],s['is_enabled']) for s in servers if names(s['display_name'])])
    print("Saved defaults",{k:v for k,v in a.active()['assistant'].items() if k not in ('starters','mcpServers')})
    tools=a.get(a.MCP+a.read(a.T/'server.json')['id']+'/tools')
    print('Tool inventory',len(tools),len({t['name'] for t in tools}),list(tools[0]))
    print("Same resident profile",a.profile()==a.read(a.T/'baseline.json')['profile'])
if __name__=='__main__':inventory()
