from pathlib import Path
import struct,json,math,base64
def viewer(geo):
    info=json.loads((geo/'checks.json').read_bytes())
    names=[n for n in ['part','plate','body','lid'] if n in info]
    data=[(geo/(n+'.stl')).read_bytes() for n in names]
    d=info['assembled']['extents'] if 'assembled' in info else info[names[0]]['stl']['extents']
    coords=[r[3:12] for r in struct.iter_unpack('<12fH',data[0][84:])]
    def mid(i):
        vs=[v for p in coords for v in p[i::3]]
        return (min(vs)+max(vs))/2
    spec=dict(parts=[base64.b64encode(b).decode() for b in data],cx=mid(0),cy=mid(1),z=d[2],span=math.hypot(*d),title='Vented tray' if len(names)>1 else names[0].title(),dims=' × '.join(f'{v:g}' for v in d))
    text=Path(__file__).with_name('viewer.html').read_text('utf8').replace('DATA_HERE',json.dumps(spec))
    (geo/'Preview.html').write_text(text,'utf8')
