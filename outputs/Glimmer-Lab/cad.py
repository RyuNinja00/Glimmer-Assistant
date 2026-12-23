"""Millimetre solid modeling, STEP round-trip and STL inspection. No generated code execution."""
from pathlib import Path
import os,json,math,sys,argparse,hashlib
os.environ.setdefault('XDG_CACHE_HOME',str(Path(__file__).resolve().parent.parent.parent/'work'/'cad-cache'))
import cadquery as cq
import trimesh
def require(ok,msg):
    if not ok:raise ValueError(msg)
def limits(d,keys):
    require(isinstance(d,dict) and set(d)==set(keys.split()),'Expected exactly '+keys)
    for k,v in d.items():
        # A plate may have square corners. Every other size must be positive.
        if k!='holes':require(type(v) in (float,int) and math.isfinite(v) and (0<v<=500 or v==0 and k=='radius'),f'Invalid {k} {v}. Use millimetres above 0 and up to 500')
def rounded(x,y,h,r,z=0):
    require(0<=2*r<min(x,y) and h>0,'Check radii and thicknesses')
    if not r:return cq.Workplane('XY',origin=(0,0,z)).box(x,y,h,centered=(True,True,False))
    return cq.Workplane('XY',origin=(0,0,z)).box(x,y,h,centered=(True,True,False)).edges('|Z').fillet(r)
def extent(s):
    b=s.BoundingBox()
    return [round(float(x),5) for x in (b.xlen,b.ylen,b.zlen)]
def meshinfo(path):
    m=trimesh.load_mesh(str(path),process=True)
    return dict(extents=[round(float(v),5) for v in m.extents],triangles=len(m.faces),bodies=int(m.body_count),watertight=bool(m.is_watertight),consistent_winding=bool(m.is_winding_consistent),positive_volume=bool(m.is_volume),volume=round(float(m.volume),4))
def solidinfo(s):
    return dict(extents=extent(s),solids=len(s.Solids()),valid=bool(s.isValid()),volume=round(s.Volume(),4))
def step(path):return cq.importers.importStep(str(path)).val()
def check_part(folder,name,part,expected):
    solid=part.val();a=solidinfo(solid)
    require(a['valid'] and a['solids']==1 and a['volume']>0,'Invalid '+name)
    stp=folder/(name+'.step');stl=folder/(name+'.stl')
    cq.exporters.export(part,str(stp))
    solid.exportStl(str(stl),tolerance=.025,angularTolerance=.08,relative=False)
    b=solidinfo(step(stp));m=meshinfo(stl)
    require(b['valid'] and b['solids']==1 and abs(a['volume']-b['volume'])<.01,'STEP round-trip error')
    require(m['watertight'] and m['consistent_winding'] and m['positive_volume'] and m['bodies']==1,'Mesh is not one closed oriented body')
    require(abs(m['volume']/a['volume']-1)<.002,'Mesh volume mismatch')
    for data in (a,b,m):require(all(abs(x-y)<.03 for x,y in zip(data['extents'],expected)),'Unexpected dimensions')
    return dict(step=b,stl=m)
def tray(d,folder):
    keys='width depth height wall floor radius cover skirt clearance slots slot_width slot_length'
    limits(d,keys)
    x,y,h,t,f,r,c,l,g,n,a,b=[d[k] for k in keys.split()]
    require(type(n)==int and 1<=n<=80 and min(t,f,c)>=1 and g<=2 and h-c>l+f and r>2*t+g and b>a,'Invalid tray dimensions')
    u=t+g
    space=x-2*(u+t+r)
    require(b+2*(u+t+r)<=y,f'Too little material around vents: slot_length {b} exceeds max {y-2*(u+t+r):.3f} mm')
    require(space>=n*a+max(n-1,0)*1.2,f'Too little material around vents: {n} slots need {n*a+max(n-1,0)*1.2:.3f} mm, available span is {space:.3f} mm')
    base=rounded(x,y,h-c,r).cut(rounded(x-2*t,y-2*t,h-c,r-t,f))
    # Model cover in print orientation, exterior face on the bed.
    flange=rounded(x-2*u,y-2*u,l,r-u,c).cut(rounded(x-2*(u+t),y-2*(u+t),l+1,r-u-t,c-.5))
    top=rounded(x,y,c,r).union(flange)
    pts=[((i-(n-1)/2)*(space-a)/max(1,n-1),0) for i in range(n)]
    vents=cq.Workplane('XY',origin=(0,0,-1)).pushPoints(pts).slot2D(b,a,90).extrude(c+2)
    top=top.cut(vents)
    seating=top.rotate((0,0,0),(1,0,0),180).translate((0,0,h))
    collision=base.val().intersect(seating.val()).Volume()
    require(abs(collision)<1e-5,'Lid interference')
    require(all(not top.val().isInside((px,0,c/2)) for px,_ in pts),'Blocked slot')
    result={'body':check_part(folder,'body',base,[x,y,h-c]),'lid':check_part(folder,'lid',top,[x,y,c+l])}
    asm=cq.Assembly(name='Tray')
    asm.add(base,name='Body',color=cq.Color(.12,.27,.36));asm.add(seating,name='Lid',color=cq.Color(.17,.66,.59))
    asm.export(str(folder/'assembled.step'))
    imported=step(folder/'assembled.step')
    require(len(imported.Solids())==2 and imported.isValid() and all(abs(v-k)<.01 for v,k in zip(extent(imported),(x,y,h))),'Assembly mismatch')
    result['assembled']=dict(solidinfo(imported),overlap_mm3=collision,nominal_clearance_per_side_mm=g,open_slots=n)
    return result
def plate(d,folder):
    limits(d,'width depth height radius holes')
    x,y,h,r,holes=[d[k] for k in ('width','depth','height','radius','holes')]
    require(type(holes)==list and len(holes)<=100,'Expected holes array')
    p=rounded(x,y,h,r)
    for i,row in enumerate(holes):
        require(isinstance(row,list) and len(row)==3 and all(type(v) in (float,int) and math.isfinite(v) for v in row),'Hole [x,y,diameter] required')
        q,w,a=row
        require(a>0,f'Hole {i} needs a positive diameter')
        # Material left between the hole and the real outline, including the rounded corners.
        u=abs(q)-(x/2-r);v=abs(w)-(y/2-r)
        wall=r-(min(max(u,v),0)+math.hypot(max(u,0),max(v,0)))-a/2
        require(wall>=1-1e-9,f'Edge too close on hole {i} at ({q},{w}) d={a}: {wall:.3f} mm of material left, minimum is 1.000 mm')
        for j_idx,(e,j,b) in enumerate(holes[:i]):
            dist=math.hypot(q-e,w-j);need=(a+b)/2+1
            require(dist>=need,f'Holes too close: hole {i} and hole {j_idx} are {dist:.3f} mm apart, minimum is {need:.3f} mm')
        p=p.cut(cq.Workplane('XY',origin=(q,w,-1)).circle(a/2).extrude(h+2))
    return {'plate':check_part(folder,'plate',p,[x,y,h])}
def part(d,folder):
    require(set(d)=={'ops'} and isinstance(d['ops'],list) and 1<=len(d['ops'])<=60,'Use 1 to 60 ordered operations')
    result=None
    for i,row in enumerate(d['ops']):
        require(isinstance(row,list) and len(row)==8,'Each operation needs eight items')
        action,shape,x,y,z,a,b,c=row
        require(action in ('add','cut') and shape in ('box','cylX','cylY','cylZ'),'Unknown action or primitive')
        require(all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=500 for v in row[2:]),'Invalid measurements')
        if shape=='box':
            require(min(a,b,c)>=.1,'Invalid box')
            body=cq.Solid.makeBox(a,b,c,cq.Vector(x-a/2,y-b/2,z-c/2))
        else:
            require(min(a,b)>=.1 and c==0,'Cylinder expects diameter, length, zero')
            direction={'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[shape[-1]]
            body=cq.Solid.makeCylinder(a/2,b,cq.Vector(x,y,z)-cq.Vector(*direction).multiply(b/2),cq.Vector(*direction))
        if result is None:
            require(action=='add','Start with solid material')
            result=body
        else:
            prev=result.Volume()
            result=(result.fuse(body) if action=='add' else result.cut(body)).clean()
            require(abs(result.Volume()-prev)>1e-5,f'Operation {i+1} ({action} {shape} at {x},{y},{z}) had no effect')
        require(result.isValid() and len(result.Solids())==1,f'Operation {i+1} ({action} {shape} at {x},{y},{z}) must leave a single valid solid (found {len(result.Solids())})')
    result=result.translate((0,0,-result.BoundingBox().zmin))
    return {'part':check_part(folder,'part',cq.Workplane('XY').newObject([result]),extent(result))}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['tray','plate','part','inspect']);parser.add_argument('source',type=Path);parser.add_argument('output',type=Path,nargs='?')
    args=parser.parse_args()
    if args.mode=='inspect':
        ext=args.source.suffix.lower()
        require(ext in ('.step','.stp','.stl'),'Expected STL or STEP')
        print(json.dumps(meshinfo(args.source) if ext=='.stl' else solidinfo(step(args.source)),indent=2));return
    require(args.output is not None,'Supply a new output folder')
    d=json.loads(args.source.read_bytes())
    args.output.mkdir(parents=True,exist_ok=False)
    data={'tray':tray,'plate':plate,'part':part}[args.mode](d,args.output)
    data['units']='mm, mm^3';data['parameters']=d
    data['sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.output.iterdir() if p.is_file()}
    (args.output/'checks.json').write_text(json.dumps(data,indent=2))
    print(json.dumps(data,indent=2))
if __name__=='__main__':main()
