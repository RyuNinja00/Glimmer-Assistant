"""Exercise actual CAD geometry and both export formats in a disposable folder."""
from pathlib import Path
import sys, tempfile,json,math
U=Path(__file__).resolve().parent
sys.path.insert(0,str(U.parents[1]/'outputs/Glimmer-Studio'))
import workshop as w
if not __debug__:raise RuntimeError('Run with assertions enabled')
lid=json.loads(w.inspect_cad('tray_lid'))
assert lid['saved_comparison']['clearance_per_side_mm']>0
print('Lid',lid['measurements']['extents'])
with tempfile.TemporaryDirectory(dir=U) as t:
    p=Path(t);s=p/'sample.json'
    s.write_text(json.dumps(dict(width=60,depth=40,height=4,radius=3,holes=[[-20,0,5],[20,0,5]])))
    w.cad('plate',s,p/'parts')
    for fmt in ('step','stl'):
        f=next((p/'parts').glob('*.'+fmt))
        x=w.cad('inspect',f)
        if fmt=='step':assert x['valid'] and x['solids']==1
        else:assert x['watertight'] and x['consistent_winding'] and x['bodies']==1
        assert math.isclose(x['volume'],(60*40-(4-math.pi)*9-2*math.pi*2.5**2)*4,abs_tol=0.1)
        assert all(math.isclose(a,b,abs_tol=0.01) for a,b in zip(x['extents'],[60,40,4],strict=True))
        print(fmt,ascii(x)[:300])
