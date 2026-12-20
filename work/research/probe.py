from pathlib import Path
import sys,time,json
u=Path(__file__).parent
sys.path.insert(0,str(u.parent.parent/'outputs/Glimmer-Studio'))
import research_tools as r
cases=dict(amazon=('digital caliper 6 inch stainless steel',[],['amazon.com'],[],True,4),demo=('', ['https://books.toscrape.com/'],[],[],True,4),deep=('Bambu Lab PLA Basic nozzle temperature',[],[],[],False,6),direct=('', ['https://docs.python.org/3/library/statistics.html','https://docs.python.org/3/library/math.html'],[],[],False,2),voron=('Voron 2.4 350 frame kit',['https://west3d.com/'],['west3d.com','fabreeko.com'],[],True,5))
for name in sys.argv[1:]:
    t=time.monotonic()
    result=r.discover(*cases[name])
    (u/(name+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
    print(name,round(time.monotonic()-t,1),result['searches'],len(result['leads']),[x.get('asin') for x in result['leads'][:3]],flush=True)
    for p in result['pages']:print(r.host(p['url']),p['status'],p.get('reason'),len(p.get('offers',[])),ascii(p.get('evidence',[''])[0][:85] if p.get('evidence') else ''),flush=True)
