"""Build one CadQuery workplane chain from syntax. No exec, eval or model-selected Python attributes."""
import ast
import hashlib
import json
from pathlib import Path
import re
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

os.environ.setdefault('XDG_CACHE_HOME', str(Path(__file__).resolve().parents[2]/'work'/'cad-cache'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'Glimmer-Lab'))
from cad import check_part, cq, extent, require, trimesh


def scalar(node, dimensions):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        number = node.value
    elif isinstance(node, ast.Name) and node.id in dimensions:
        number = dimensions[node.id]
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        number = scalar(node.operand, dimensions) * (-1 if isinstance(node.op, ast.USub) else 1)
    elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        left, right = scalar(node.left, dimensions), scalar(node.right, dimensions)
        if isinstance(node.op, ast.Add):
            number = left+right
        elif isinstance(node.op, ast.Sub):
            number = left-right
        elif isinstance(node.op, ast.Mult):
            number = left*right
        else:
            require(right != 0, 'Check division by zero')
            number = left/right
    else:
        raise ValueError('Use numeric dimensions with +, -, * or /')
    require(-10000 <= number <= 10000, 'Dimension or intermediate out of range')
    return float(number)


def string(node):
    require(isinstance(node, ast.Constant) and type(node.value) is str, 'Expected a quoted selector')
    return node.value


def decode(script):
    require(isinstance(script, str) and 0 < len(script) <= 10000, 'Supply a short CadQuery workplane chain')
    try:
        tree = ast.parse(script.strip())
    except SyntaxError as exc:
        raise ValueError(f'Script line {exc.lineno}: {exc.msg}') from exc
    require(tree.body and sum(1 for _ in ast.walk(tree)) <= 1200, 'Use one chain and simple dimensions')
    dimensions = {}
    for row in tree.body[:-1]:
        if isinstance(row, ast.Import) and len(row.names)==1 and (row.names[0].name,row.names[0].asname)==('cadquery','cq'):
            continue  # Conventional header has no effect.
        require(isinstance(row, ast.Assign) and len(row.targets)==1 and isinstance(row.targets[0],ast.Name)
                and row.targets[0].id not in ('cq','result'), 'Before result, assign only numeric dimensions')
        dimensions[row.targets[0].id] = scalar(row.value, dimensions)
    last = tree.body[-1]
    require(isinstance(last, ast.Expr) or (isinstance(last,ast.Assign) and len(last.targets)==1
            and isinstance(last.targets[0],ast.Name) and last.targets[0].id=='result'),
            'End with result = cq.Workplane("XY").box(40,30,5)')
    node = last.value
    calls = []
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        require(not node.keywords and len(calls)<32, 'Use up to 32 calls with positional arguments')
        calls.append((node.func.attr, node.args))
        node = node.func.value
    require(isinstance(node,ast.Name) and node.id=='cq' and calls and calls[-1][0]=='Workplane',
            'Start with cq.Workplane("XY")')
    _, args = calls.pop()
    require(len(args)==1 and string(args[0])=='XY', 'Use XY for the starting workplane')
    steps = []
    counts = {'box':(3,), 'rect':(2,), 'circle':(1,), 'extrude':(1,), 'center':(2,),
              'slot2D':(2,3), 'cutBlind':(1,), 'cutThruAll':(0,), 'fillet':(1,), 'chamfer':(1,2),
              'hole':(1,2), 'cboreHole':(3,4), 'cskHole':(3,4), 'workplane':(0,1)}
    for name, args in reversed(calls):
        if name in ('faces','edges'):
            require(len(args)==1 and re.fullmatch(r'[<>|+-][XYZ]', string(args[0])),
                    'Use a single axis selector, e.g. ">Z" or "|Z"')
            values = [string(args[0])]
        elif name=='pushPoints':
            require(len(args)==1 and isinstance(args[0],(ast.List,ast.Tuple)) and 1<=len(args[0].elts)<=32,
                    'Use pushPoints with 1 to 32 pairs')
            points = []
            for pair in args[0].elts:
                require(isinstance(pair,(ast.List,ast.Tuple)) and len(pair.elts)==2,'Expected (x,y) positions')
                points.append(tuple(scalar(v,dimensions) for v in pair.elts))
            values = [points]
        else:
            require(name in counts and len(args) in counts[name], f'Unsupported operation or argument count for {name[:40]}')
            values = [scalar(v,dimensions) for v in args]
            require(all(abs(v)<=500 for v in values), 'Use dimensions within 500 mm')
        steps.append((name, values))
    return steps


def build(script):
    steps = decode(script)
    wp = cq.Workplane
    methods = dict(box=wp.box, rect=wp.rect, circle=wp.circle, extrude=wp.extrude, faces=wp.faces,
                   workplane=wp.workplane, center=wp.center, edges=wp.edges, fillet=wp.fillet,
                   chamfer=wp.chamfer, pushPoints=wp.pushPoints, hole=wp.hole, cboreHole=wp.cboreHole,
                   cskHole=wp.cskHole, slot2D=wp.slot2D, cutBlind=wp.cutBlind, cutThruAll=wp.cutThruAll)
    result = wp('XY')
    for i, (name, values) in enumerate(steps, 1):
        try:
            if name=='pushPoints':
                require(i<len(steps) and steps[i][0] in ('hole','cskHole','cboreHole'),
                        'Follow pushPoints with a drilling operation')
            if name in ('hole','cboreHole','cskHole','cutBlind','cutThruAll'):
                before = result.findSolid().Volume()
            if name in ('hole','cboreHole','cskHole') and result.size()>1:
                require(result.size()<=32,'Use at most 32 drilling points')
                for point in result.vals():
                    probe = methods[name](result.newObject([point]), *values)
                    require(probe.findSolid().Volume()<before-1e-6, 'A drilling point missed the part')
            result = methods[name](result, *values)
            if name in ('hole','cboreHole','cskHole','cutBlind','cutThruAll'):
                require(result.findSolid().Volume() < before-1e-6, 'Cut did not remove material')
        except Exception as exc:
            raise ValueError(f'Step {i} {name}: {str(exc)[:140]}') from exc
    require(result.size()==1 and isinstance(result.val(), (cq.Solid,cq.Compound))
            and len(result.val().Solids())==1, 'End with one solid')
    solid = result.val()
    require(all(0 < v <= 500 for v in extent(solid)), 'Check the final dimensions in mm')
    return result.translate((0,0,-solid.BoundingBox().zmin))


def export_mesh(part, path, report):
    cq.exporters.export(part,str(path),tolerance=.025,angularTolerance=.08)
    with zipfile.ZipFile(path) as package:
        require(package.testzip() is None, 'Damaged 3MF')
        model = ET.fromstring(package.read('3D/3dmodel.model'))
    require(model.get('unit')=='millimeter' and len(model.findall('.//{*}mesh'))==1,'Expected one 3MF mesh in mm')
    vertices = [[float(v.get(k)) for k in ('x','y','z')] for v in model.iterfind('.//{*}vertex')]
    faces = [[int(t.get(k)) for k in ('v1','v2','v3')] for t in model.iterfind('.//{*}triangle')]
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    require(mesh.is_volume and mesh.body_count==1 and abs(mesh.volume/report['step']['volume']-1)<.002
            and all(abs(x-y)<.03 for x,y in zip(mesh.extents,report['step']['extents'])), '3MF mesh validation failed')
    down = (mesh.face_normals[:,2] < -.70711) & (mesh.triangles_center[:,2] > mesh.bounds[0,2]+.02)
    return dict(triangles=len(faces), watertight=bool(mesh.is_watertight), volume=round(float(mesh.volume),4),
                downward_area_over_45_deg_above_bed_mm2=round(float(mesh.area_faces[down].sum()),3))


def create(spec, folder):
    require(set(spec) in ({'script'},{'script','bed_mm'}), 'Use script and optionally bed_mm=[x,y,z]')
    bed = spec.get('bed_mm')
    if 'bed_mm' in spec:
        require(isinstance(bed,list) and len(bed)==3 and all(type(v) in (int,float) and 0<v<=10000 for v in bed),
                'Use bed_mm=[positive X,Y,Z] in millimetres')
    part = build(spec['script'])
    folder.mkdir()
    report = check_part(folder,'part',part,extent(part.val()))
    report['3mf'] = export_mesh(part, folder/'part.3mf',report)
    if bed:
        gap = [round(limit-actual,5) for limit,actual in zip(bed, report['step']['extents'])]
        report['bed'] = dict(space_left_mm=gap,fits_as_oriented=min(gap)>=0)
    data = dict(part=report,units='mm, mm^3',parameters=spec,
                sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()})
    (folder/'checks.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    return data


if __name__=='__main__':
    print(json.dumps(create(json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2]))))
