"""One local Workshop tool catalog for Unsloth Studio. No shell or model management."""
import base64, tempfile
from contextlib import contextmanager
import ast, csv, difflib, hashlib, io, json, math, operator, os, re, secrets
import statistics, subprocess, sys, time
from pathlib import Path
from typing import Any, Literal
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

ROOT=Path(__file__).resolve().parent
BOX=ROOT/'Inbox'
OUT=ROOT/'Results'
LAB=ROOT.parent/'Glimmer-Lab'
CAD=ROOT.parent.parent/'work/cad-env/Scripts/python.exe'
NODE=Path('C:/Program Files/nodejs/node.exe')
NO_WINDOW=getattr(subprocess,'CREATE_NO_WINDOW',0)
MANIFEST=json.loads((ROOT/'dependencies.json').read_bytes())
server=MCPServer("Glimmer Workshop",log_level="ERROR")
def tool(write=False,online=False,name=None):
    ann=ToolAnnotations(readOnlyHint=not write,destructiveHint=False,idempotentHint=not write,openWorldHint=online)
    return server.tool(name=name,annotations=ann,structured_output=False)
def check(ok,why):
    if not ok: raise ValueError(why)
def js(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False)
def digest(b):return hashlib.sha256(b).hexdigest()
def owned(p):
    check(p.is_dir() and p.resolve()==p and not p.is_junction() and not p.is_symlink(),'Missing or redirected folder')
    return p
def dep(rel):
    p=ROOT.parent/rel
    check(p.resolve()==p and digest(p.read_bytes())==MANIFEST[rel],'Lab dependency changed. Review before using.')
    return p
class Feedback(ValueError,ToolError):
    """Only intentional, user-safe diagnostics may pass through the MCP error boundary."""

class SensitiveName(Feedback):
    """Keep private filenames out of both content and discovery tools."""

def clean(name,limit=95):
    check(isinstance(name,str) and len(name)<=limit and re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_. -]*',name) and not name.endswith((' ','.')) and '..' not in name and not os.path.isreserved(name),'Use simple names, no parent paths or special devices')
    if re.search(r'(?i)(?:^(?:passwords?|secrets?|credentials?|tokens?|cookies?)(?:\.|$)|(?:^|[_.-])(?:api[_-]?key|access[_-]?token|private[_.-]?key|client[_-]?secret|passwords?|credentials?|cookies?|secrets?)(?:[_.-]|$)|\.env$|id_rsa)',name):
        raise SensitiveName('Sensitive file name')
    return name
def parts(name):
    items=name.replace('\\','/').split('/')
    check(1<=len(items)<=6,'Use a relative file name up to six levels deep')
    return [clean(i,98 if i.lower().endswith('.md') else 95) for i in items]
TEXT={'.py','.json','.md','.txt','.html','.js','.mjs','.css','.ts','.tsx','.jsx','.csv','.cpp','.h','.ino','.yaml','.yml','.toml','.scad','.rs','.c','.cs','.diff'}
DOCS={'.pdf','.docx','.xlsx'}
SHAPES={'.stl','.step','.stp'}
ASSETS={'.png','.jpg','.jpeg','.gif','.webp','.ico'}
RESERVED={'changes.diff','verification.json','sitecustomize.py','usercustomize.py'}
IGNORED={'node_modules','venv','__pycache__','out','dist','build','vendor'}
MAX_ASSETS=8_000_000
def regular_file(p,types):
    clean(p.name,98 if p.suffix.lower()=='.md' else 95)
    check(p.suffix.lower() in types,'Unsupported file type')
    check(p.is_file() and not p.is_symlink() and p.resolve()==p and p.stat().st_nlink==1,'File unavailable or linked')
    limit=16_000_000 if types==DOCS else 25_000_000 if types==SHAPES else MAX_ASSETS if types==ASSETS else 2_000_000
    check(p.stat().st_size<=limit,'File too large')
    return p

def locate(file,types=TEXT,*,suggest=True):
    path=parts(file)
    base=owned(OUT if path[0]=='Results' else BOX)
    if path[0] in ('Inbox','Results'):path=path[1:]
    check(path,'Missing file')
    for n in path[:-1]:base=owned(base/n)
    p=base/path[-1]
    check(p.suffix.lower() in types,'Unsupported file type')
    if p.is_file():
        return regular_file(p,types)
    if not suggest:raise FileNotFoundError('File unavailable')
    candidates=[]
    try:
        for other in base.iterdir():
            try:
                candidates.append(regular_file(other,types).name)
            except (ValueError,OSError):
                continue
    except OSError:
        pass
    near=difflib.get_close_matches(p.name,candidates,n=3,cutoff=0.4)
    hint=(' Did you mean: '+', '.join(near)+'?') if near else ''
    raise Feedback('File unavailable or linked.'+hint)
def read(file):
    return screen(locate(file).read_text('utf-8-sig'))
def screen(value):
    check(not re.search(r'(?i)(BEGIN [A-Z ]*PRIVATE KEY|(?:api[_-]?key|access_token|password|secret)\s*["\x27]?\s*[:=]\s*["\x27]?[^\s"\x27]{6,}|ghp_[a-zA-Z0-9]{20,}|sk-[a-zA-Z0-9_-]{20,})',value),'Possible credentials. Supply a redacted copy.')
    return value
def fresh(kind):
    parent=owned(OUT)
    check(sum(1 for _ in parent.iterdir())<500,'Review Results before adding more folders')
    p=parent/(kind+'-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
    p.mkdir()
    return p
@contextmanager
def pending(kind):
    # Build out of sight. Only a complete checked directory becomes a result.
    parent=owned(OUT)
    check(sum(1 for _ in parent.iterdir())<500,'Review Results before adding more folders')
    final=parent/(kind+'-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
    with tempfile.TemporaryDirectory(dir=parent,prefix='.assembling-') as scratch:
        temp=Path(scratch)/'contents'
        temp.mkdir()
        yield temp,final
        temp.rename(final)

def rel(p): return p.relative_to(BOX.parent).as_posix()
@tool()
def list_files(folder:str="Inbox",offset:int=0)->str:
    """Browse one Inbox or Results directory. Newest Results first. Page via next_offset. For project analysis project_map already lists files recursively."""
    path=parts(folder.rstrip('/\\'))
    directory=owned(OUT if path[0]=='Results' else BOX)
    if path[0] in ('Inbox','Results'):path=path[1:]
    for n in path:directory=owned(directory/n)
    check(offset>=0,'Offset cannot be negative')
    rows=[]
    for p in directory.iterdir():
        try:
            clean(p.name,98 if p.suffix.lower()=='.md' else 95)
            if p.is_symlink() or p.is_junction():continue
            if p.is_dir():display=rel(p)+'/'
            else:
                types=next((group for group in (TEXT,SHAPES,ASSETS,DOCS) if p.suffix.lower() in group),None)
                if not types:continue
                display=rel(regular_file(p,types))
            rows.append((p.stat().st_mtime_ns if directory==OUT else 0,display))
        except (ValueError,OSError):continue
    rows.sort(key=lambda x:(-x[0],x[1].casefold()))
    return js(dict(folder=str(directory),entries=[r[1] for r in rows[offset:offset+80]],
                   total=len(rows),limit=80,next_offset=offset+80 if len(rows)>offset+80 else None))
def _parse_read_spec(spec,default_first,default_end):
    m=re.match(r'^(.+\.[A-Za-z0-9]{1,8}):([1-9][0-9]*)-([1-9][0-9]*)$',spec.strip())
    if m:
        return m.group(1),int(m.group(2)),int(m.group(3))
    return spec,default_first,default_end

def _load_readable(file):
    if Path(file).suffix.lower() in DOCS:
        path=locate(file,DOCS)
        proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).with_name('document_text.py')),path.suffix.lower()],
            input=path.read_bytes(),capture_output=True,timeout=24,creationflags=NO_WINDOW)
        check(proc.returncode==0,'Document extraction failed. '+proc.stderr.decode('utf8','replace')[-225:])
        return screen(proc.stdout.decode('utf8'))
    return read(file)

def _slice_body(file,body,first_line,contains,first_column,end_line,context_lines,char_limit=10500,hard_limit=12500,line_limit=180):
    check(first_line>=1 and first_column>=1 and len(contains)<=120 and end_line>=0 and (end_line==0 or end_line>=first_line) and 0<=context_lines<=10,'Invalid read position or filter')
    lines=body.splitlines()
    stop=min(len(lines),end_line) if end_line else len(lines)
    def selected():
        if not contains:
            yield from range(first_line,stop+1)
            return
        # Include windows started by an earlier match when resuming a clipped line.
        needle=contains.casefold()
        cursor=first_line
        for idx in range(max(1,first_line-context_lines),stop+1):
            if needle in lines[idx-1].casefold():
                end=min(stop,idx+context_lines)
                yield from range(max(cursor,idx-context_lines),end+1)
                cursor=end+1
    indices=iter(selected())
    out=[];size=0;resume=None
    for i in indices:
        t=lines[i-1]
        start=first_column-1 if i==first_line else 0
        # Count the JSON actually sent. Escaped controls can take six characters
        # apiece. Preserve the position in the original, unescaped source.
        piece=t[start:start+2400]
        chunk=f'{i}: '+piece
        cost=len(js(chunk))+2
        if out and size+cost>hard_limit:
            resume=dict(first_line=i,first_column=start+1)
            break
        if cost>hard_limit:
            piece=preview(piece,max(200,hard_limit-500))
            chunk=f'{i}: '+piece
        out.append(chunk);size+=cost
        if len(t)>start+len(piece):
            resume=dict(first_line=i,first_column=start+len(piece)+1)
            break
        if size>=char_limit or len(out)>=line_limit:
            more=next(indices,None)
            if more is not None:resume=dict(first_line=more,first_column=1)
            break
    return dict(file=file,normalized_sha256=digest(body.encode()),total_lines=len(lines),lines=out,next=resume)

@tool()
def read_file(file:str="",first_line:int=1,contains:str="",first_column:int=1,end_line:int=0,context_lines:int=0,files:list[str]=[])->str:
    """Read numbered text, PDF pages, DOCX paragraphs or stored XLSX cells (no OCR). Pass file for one target, or files (1-6 paths, optional path:start-end) to batch reads in one turn. Resume clipped output with next; repeat literal contains, context_lines (0-10) and inclusive end_line if used."""
    if file and files:
        raise Feedback('Provide either file or files, not both.')
    if not file and not files:
        raise Feedback('Provide file or 1 to 6 paths in files.')
    if files:
        if not (1<=len(files)<=6) or any(not isinstance(item,str) or not item.strip() for item in files):
            raise Feedback('Provide 1 to 6 non-empty file paths in files.')
        specs=[]
        for raw in files:
            target,fl,el=_parse_read_spec(raw,first_line,end_line)
            check(fl>=1 and el>=0 and (el==0 or el>=fl),'Invalid read position or filter')
            locate(target,DOCS if Path(target).suffix.lower() in DOCS else TEXT)
            specs.append((target,fl,el))
        results=[];unread=[];used=0;total_budget=13200
        for idx,(target,fl,el) in enumerate(specs):
            remaining=total_budget-used
            left_count=len(specs)-idx
            if results and remaining<700:
                unread=[t for t,_,_ in specs[idx:]]
                break
            share=remaining//left_count
            per_soft=max(600,min(10500,share-250))
            per_hard=max(700,min(12500,share-100))
            # Batch reads already share a hard character budget. Allow short
            # lines to use that share without forcing another tool round trip.
            entry=_slice_body(target,_load_readable(target),fl,contains,first_column,el,context_lines,
                              char_limit=per_soft,hard_limit=per_hard,line_limit=300)
            used+=len(js(entry))+2
            results.append(entry)
        payload=dict(batch=True,count=len(results),files=results)
        if unread:payload['unread_files']=unread
        return js(payload)
    target,fl,el=_parse_read_spec(file,first_line,end_line)
    return js(_slice_body(target,_load_readable(target),fl,contains,first_column,el,context_lines))

@tool()
def summarize_csv(file:str)->str:
    """Calculate exact row and missing counts and descriptive statistics of numeric columns in a UTF-8 CSV in Inbox or Results."""
    rows=csv.reader(io.StringIO(read(file)))
    headers=[h.strip() for h in next(rows,[])]
    check(0<len(headers)<=60 and len(set(headers))==len(headers) and all(0<len(x)<=90 for x in headers),'Need unique column names')
    cols=[[] for _ in headers]; n=0
    for row in rows:
        if not row:continue
        check(len(row)==len(headers) and n<60000,'Inconsistent CSV or over 60000 rows')
        n+=1
        for col,val in zip(cols,row):
            if val.strip():col.append(val.strip())
    from collections import Counter
    result={}
    for name,col in zip(headers,cols):
        item=result[name]=dict(count=len(col),missing=n-len(col))
        if not col:continue
        nums=[];bad=[]
        for raw in col:
            try:
                num=float(raw)
                if math.isfinite(num):nums.append(num)
                else:bad.append(raw[:40])
            except ValueError:bad.append(raw[:40])
        if not bad:
            item.update(mean=statistics.fmean(nums),median=statistics.median(nums),minimum=min(nums),maximum=max(nums),total=math.fsum(nums))
            if len(nums)>=2:item['stdev']=statistics.stdev(nums)
        else:
            counts=Counter(col)
            item['unique']=len(counts)
            item['top_values']=[[k[:60],c] for k,c in counts.most_common(5)]
            if nums and len(bad)<=max(3,len(col)//5):item['non_numeric_examples']=list(dict.fromkeys(bad))[:4]
    return js(dict(rows=n,columns=result))
@tool()
def calculate(expression:str)->str:
    """Numeric engineering math. Use + - * / // % ** parentheses, pi, e, tau, sqrt, sin, cos, tan, asin, acos, atan, atan2, radians, degrees, hypot, log, log10, log2, exp, abs, floor, ceil, round, min, max. Angles in radians. State units and assumptions separately. No code."""
    check(0<len(expression)<=300,'Expression too long')
    def safe_pow(a,b):
        # Operators receive floats, including integer-valued math function results.
        try:
            return math.pow(float(a),float(b))
        except (OverflowError,ValueError) as error:
            raise Feedback('Exponent out of safe range') from error
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod,ast.Pow:safe_pow}
    consts={'pi':math.pi,'e':math.e,'tau':math.tau}
    f1={k:getattr(math,k) for k in ('sqrt','sin','cos','tan','asin','acos','atan','radians','degrees','log','log10','log2','exp','floor','ceil')}
    f1['abs']=abs;f1['round']=round
    f2={'atan2':math.atan2,'hypot':math.hypot,'log':math.log,'min':min,'max':max,'round':lambda a,b:round(a,int(b))}
    def ev(x):
        if isinstance(x,ast.Constant) and type(x.value) in (float,int):v=float(x.value)
        elif isinstance(x,ast.Name) and x.id in consts:v=consts[x.id]
        elif isinstance(x,ast.UnaryOp) and isinstance(x.op,(ast.USub,ast.UAdd)):v=(-1 if isinstance(x.op,ast.USub) else 1)*ev(x.operand)
        elif isinstance(x,ast.BinOp) and type(x.op) in ops:v=ops[type(x.op)](ev(x.left),ev(x.right))
        elif isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and not x.keywords:
            fn=x.func.id;args=[ev(a) for a in x.args]
            if len(args)==1 and fn in f1:v=f1[fn](args[0])
            elif len(args)==2 and fn in f2:v=f2[fn](args[0],args[1])
            elif len(args)>=2 and fn in ('min','max') and len(args)<=12:v=(min if fn=='min' else max)(args)
            else:raise ValueError('Only numeric math accepted')
        else:raise ValueError('Only numeric math accepted')
        check(type(v) in (float,int) and math.isfinite(v),'Not a finite real number')
        return v
    try:
        result=ev(ast.parse(expression.strip(),mode='eval').body)
    except (ArithmeticError,SyntaxError) as exc:
        raise Feedback('Invalid or out-of-range calculation') from exc
    return js(dict(expression=expression,result=result))
@tool()
def check_fit(part_mm:list[float],space_mm:list[float],clearance_per_side_mm:float=0)->str:
    """Compare aligned XYZ bounding boxes with a gap on both sides of EACH axis. No rotations. Reports available margins after the requested clearance."""
    a,b,g=part_mm,space_mm,clearance_per_side_mm
    check(len(a)==len(b)==3 and all(0<v<=1e7 for v in a+b) and 0<=g<=1e6,'Need positive XYZ dimensions and nonnegative gap')
    spare=[round(y-x-2*g,8) for x,y in zip(a,b)]
    return js(dict(remaining_xyz_mm=spare,fits=min(spare)>=0,per_side_available_mm=[round((y-x)/2,8) for x,y in zip(a,b)],
                   limiting_axes=[axis for axis,x in zip('XYZ',spare) if x==min(spare)],minimum_space_mm=[round(x+2*g,8) for x in a],scope='Aligned bounding boxes only'))

def cad(mode,source,dest=None):
    exe=dep('Glimmer-Lab/cad.py')
    cmd=[str(CAD),'-B','-I',str(exe),mode,str(source)]
    if dest:cmd.append(str(dest))
    p=subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,capture_output=True,timeout=110,creationflags=NO_WINDOW)
    if p.returncode:
        msg=p.stderr.decode('utf8','replace').strip().splitlines()
        if msg and msg[-1].startswith(('ValueError: Edge too close on hole ', 'ValueError: Holes too close:',
                                       'ValueError: Too little material around vents:', 'ValueError: Operation ')):
            raise Feedback('CAD verification failed. '+msg[-1][:210])
        raise ValueError('CAD verification failed. '+(msg[-1][:210] if msg else 'No valid result'))
    return json.loads(p.stdout)
def _vision_args(vision_question:str='',vision_detail:str='')->tuple[str,str]:
    if vision_detail not in ('','fast','balanced','high'):
        raise Feedback('vision_detail must be fast, balanced or high.')
    q=' '.join(str(vision_question or '').split())
    if len(q)>250:
        raise Feedback('Shorten vision_question to 250 characters or fewer.')
    return q,vision_detail

_OCR_NOTE = ' If no label is visible write UNLABELED.'

def _screenshot_mode(question):
    # Direct requests to read text need the transcription prompt. Keep layout
    # inspection for mixed questions and preserve the complete original request.
    if (re.match(r'^(?:please\s+)?(?:read|transcribe|ocr)\b',question,re.I) and
            not re.search(r'\b(?:layout|align\w*|misalign\w*|clip\w*|overlap\w*|overflow\w*|'
                          r'color\w*|colour\w*|contrast|readab\w*|position\w*|spacing)\b',question,re.I)):
        return 'ocr'
    return 'ui'

def _trim_vision(vr:dict)->dict:
    return {k:vr[k] for k in ('status','verdict','panel_read','visually_verified','verified_by','observation','reason',
            'cached','cold_start','load_ms','inference_ms') if k in vr}

def _cad_vision(png,meta,question,detail):
    layout=meta['view_layout']
    identity=cad_preview.panel_identity(question,layout)
    # Keep the model observation intact, including contradictory verdicts.
    vr=vision_worker.inspect_bytes(png,question=question,mode='verify',detail=detail,cad_layout=layout)
    evidence=dict(view_layout=layout,extents_mm=meta['extents_mm'],triangles_total=meta['triangles_total'],
                  triangles_rendered=meta['triangles_rendered'])
    if identity:
        evidence['panel_identity']=identity
        if vr.get('verdict') in ('match','mismatch'):
            identity['model_agrees']=vr['verdict']==identity['verdict']
            if vr.get('panel_read'):
                identity['model_agrees']=vr['panel_read']==identity['label'].split()[0].casefold()
    evidence['vision']=_trim_vision(vr)
    evidence['visually_verified']=vr.get('status')=='inspected' and bool(vr.get('visually_verified'))
    return evidence

@tool()
def inspect_cad(file:str,space_mm:list[float]|None=None,clearance_per_side_mm:float=0,vision_question:str='',vision_detail:str='')->str:
    """Measure XYZ extents (including height) of STL or STEP in Inbox/Results or a sample: bracket, plate, tray_body, tray_lid (DryBox lid plus saved comparison), tray_assembly. Optional fit via space_mm XYZ and clearance_per_side_mm. Optional vision_question (vision_detail fast/balanced/high) inspects a read-only 4-view STL preview locally. XYZ and volume in mm and mm^3, assuming STL coordinates in mm."""
    vision_question,vision_detail=_vision_args(vision_question,vision_detail)
    samples={'bracket':'Bracket/part.stl','plate':'Plate/plate.stl','tray_body':'DryBox-Tray/body.stl','tray_lid':'DryBox-Tray/lid.stl','tray_assembly':'DryBox-Tray/assembled.step'}
    path=dep(samples[file]) if file in samples else locate(file,SHAPES)
    prewarmed=False
    if vision_question and path.suffix.lower()=='.stl':
        prewarmed=vision_worker.prewarm_async()
    measured=cad('inspect',path)
    result=dict(file=file,units='mm, mm^3',measurements=measured)
    if space_mm is not None:
        fit=json.loads(check_fit(measured['extents'],space_mm,clearance_per_side_mm))
        fit.update(space_mm=space_mm,requested_per_side_mm=clearance_per_side_mm)
        result['fit']=fit
    else:check(clearance_per_side_mm==0,'Provide space_mm to check a gap')
    if file=='tray_lid':
        saved=json.loads(tray_report())
        asm=saved['assembled']; spec=saved['parameters']
        result['saved_comparison']=dict(source=saved['source'],assembly_height_mm=asm['extents'][2],clearance_per_side_mm=asm['nominal_clearance_per_side_mm'],
            cover_mm=spec['cover'],skirt_mm=spec['skirt'],assembly_minus_lid_mm=round(asm['extents'][2]-measured['extents'][2],6),
            design_body_height_mm=round(spec['height']-spec['cover'],6),fit_note='Skirt seats inside the body. Clearance is lateral.')
    if vision_question:
        if path.suffix.lower()=='.stl':
            try:
                png_bytes,meta=cad_preview.render_stl_file(path,title=file)
                result['visual_check']=dict(views=meta['views'],vision_prewarmed=prewarmed,
                                            **_cad_vision(png_bytes,meta,vision_question,vision_detail))
            except (ValueError,OSError) as exc:
                result['visual_check']=dict(status='preview_error',visually_verified=False,reason=str(exc)[:180])
        else:
            result['visual_check']=dict(status='stl_required',visually_verified=False,
                reason='4-view visual preview supports STL meshes; pass an .stl file for visual inspection.')
    return js(result)
@tool()
def tray_report()->str:
    """Saved DryBox assembly dimensions, design settings, clearance per side, vents and overlap. For individual part measurements use inspect_cad."""
    d=json.loads(dep('DryBox-Tray/checks.json').read_bytes())
    return js(dict(source='DryBox-Tray/checks.json',assembled=d['assembled'],parameters=d['parameters'],units=d['units']))
@tool(write=True)
def build_cad(kind:Literal['plate','tray','part'],parameters:dict,project:str='',preview:bool=False,vision_question:str='',vision_detail:str='')->str:
    """Generate new STEP and STL in Results. Units mm. Plate requires width, depth, height (thickness), radius, holes as lists [centerX,centerY,diameter] relative to center. Tray uses original DryBox defaults with optional overrides width,depth,height,wall,floor,radius,cover,skirt,clearance,slots,slot_width,slot_length. Part needs ops as ordered lists [add or cut, box or cylX/Y/Z, centerX,centerY,centerZ,sizeX,sizeY,sizeZ] using diameter,length,0 for cylinders. Each operation must leave one solid. Optional preview=true saves 4-view STL PNGs; vision_question (vision_detail fast/balanced/high) inspects them locally. Check reports before claiming success."""
    vision_question,vision_detail=_vision_args(vision_question,vision_detail)
    check(len(js(parameters))<11000,'Too many parameters')
    if kind=='tray':
        parameters={**json.loads(dep('DryBox-Tray/checks.json').read_bytes())['parameters'],**parameters}
    if kind=='plate':
        check(set(parameters)=={'width','depth','height','radius','holes'},'Plate needs width depth height radius holes')
    want_preview=bool(preview or vision_question)
    prewarmed=vision_worker.prewarm_async() if vision_question else False
    with pending('CAD') as (tmp,out):
        src=tmp/'spec.json';src.write_text(js(parameters),encoding='utf8')
        data=cad(kind,src,tmp/'parts')
        for name,sha in data['sha256'].items():
            check(digest((tmp/'parts'/name).read_bytes())==sha,'File hash mismatch')
        key=track(tmp,project or ('DryBox' if kind=='tray' else kind),'','parts/checks.json','CAD')
    dest=out/'parts'
    result=dict(project=key,folder=str(dest),files=[rel(p) for p in dest.iterdir()],verified={k:v for k,v in data.items() if k not in ('sha256','parameters')},parameters=parameters)
    if want_preview:
        preview_images=[];visual_checks=[];visually_verified=0;vision_matches=0
        for stl in sorted(p for p in dest.iterdir() if p.is_file() and p.suffix.lower()=='.stl'):
            preview_path=out/f'preview-{stl.stem}.png'
            try:
                png_bytes,meta=cad_preview.render_stl_file(stl,preview_path,title=f'{key} / {stl.name}')
            except (ValueError,OSError) as exc:
                visual_checks.append(dict(file=rel(stl),status='preview_error',visually_verified=False,reason=str(exc)[:180]))
                continue
            preview_rel=rel(preview_path)
            preview_images.append(preview_rel)
            if vision_question:
                evidence=_cad_vision(png_bytes,meta,vision_question,vision_detail)
                if evidence['visually_verified']:
                    visually_verified+=1
                    if (evidence['vision'].get('verdict')=='match' and
                            evidence.get('panel_identity',{}).get('verdict')!='mismatch'):
                        vision_matches+=1
                visual_checks.append(dict(file=rel(stl),preview=preview_rel,**evidence))
        result['preview_images']=preview_images
        if visual_checks:
            result['visual_checks']=visual_checks
        if vision_question:
            result['visually_verified_count']=visually_verified
            result['vision_matches']=vision_matches
            result['vision_prewarmed']=prewarmed
    return js(result)
def jscheck(value,module=False):
    check(NODE.is_file(),'Node parser unavailable')
    p=subprocess.run([str(NODE),'--input-type='+('module' if module else 'commonjs'),'--check','-'],input=value.encode(),capture_output=True,timeout=8,cwd=ROOT,env={'SystemRoot':os.environ['SystemRoot']},creationflags=NO_WINDOW)
    check(p.returncode==0,'JS syntax error. '+p.stderr.decode('utf8','replace')[:280])
def validate(name,text):
    ext=Path(name).suffix.lower()
    if ext=='.py':
        compile(text,name,'exec',dont_inherit=True)
        return 'Python compiled in memory, not executed'
    if ext=='.json':
        json.loads(text,parse_constant=lambda v:check(False,'Invalid JSON constant'))
        return 'JSON parsed'
    if ext in ('.js','.mjs'):
        jscheck(text,ext=='.mjs' or bool(re.search(r'(?m)^\s*(import|export)\s',text)))
        return 'Node syntax check only'
    if ext=='.html':
        from lxml import html,etree
        check(not re.search(r'(?i)<!ENTITY|<!DOCTYPE[^>]*(SYSTEM|PUBLIC)',text),'External document declarations refused')
        doc=html.document_fromstring(text,parser=etree.HTMLParser(no_network=True))
        ids=doc.xpath('//@id')
        check(len(ids)==len(set(ids)),'Duplicate HTML IDs')
        count=0
        for item in doc.xpath('//script[not(@src)]'):
            kind=item.get('type','').lower()
            if kind in ('','text/javascript','module','application/javascript'):
                check(count<10,'Too many inline script blocks')
                jscheck(item.text or '',kind=='module');count+=1
        return f'HTML parsed, IDs unique, {count} inline scripts syntax checked. No browser or external script tests'
    return 'UTF-8 write only. No syntax or behavior test'
@tool(write=True)
def stage_code(files:dict[str,str],project:str='')->str:
    """Create one or more new complete code or document files in a fresh Results folder. Supply a mapping of relative names to full text. Checks Python, JSON, JS and HTML syntax where supported. Does not execute generated code or change originals."""
    return stage(files,{},project=project)
def edit_hint(body,old,name,line_offset=0):
    count=body.count(old) if old else 0
    if not old:return 'Empty old text in '+name
    if count>1:
        starts=[];pos=0
        while len(starts)<8:
            idx=body.find(old,pos)
            if idx<0:break
            starts.append(body.count('\n',0,idx)+1+line_offset);pos=idx+1
        return f'Found {count} occurrences in {name} at lines {starts}. Include 1-2 surrounding lines or pass start_line/end_line.'
    lines=body.splitlines()
    probe=next((x.strip() for x in old.splitlines() if x.strip()),old.strip())
    near=difflib.get_close_matches(probe[:160],dict.fromkeys(x.strip()[:160] for x in lines),n=3,cutoff=0.45)
    hits=[]
    for cand in near:
        for i,line in enumerate(lines,1):
            if line.strip()[:160]==cand:
                hits.append(f'line {i+line_offset}: {line.strip()[:90]}');break
    return ('No exact match in '+name+('. Closest lines: '+'; '.join(hits) if hits else '. Call read_file to inspect exact text.'))

def _apply_unique_edit(src,old,new,label,start_line=0,end_line=0,prefix_msg='Replacement must match once and change text in '):
    check(isinstance(old,str) and isinstance(new,str) and old and old!=new,prefix_msg+label)
    check(isinstance(start_line,int) and not isinstance(start_line,bool) and start_line>=0
          and isinstance(end_line,int) and not isinstance(end_line,bool) and end_line>=0,'Invalid line range')
    if not start_line and not end_line:
        if src.count(old)!=1:raise Feedback(prefix_msg+label+'. '+edit_hint(src,old,label))
        return src.replace(old,new)
    lines=src.splitlines(keepends=True)
    total=len(lines)
    first=start_line or 1
    stop=min(total,end_line) if end_line else total
    if not (1<=first<=total and (end_line==0 or end_line>=first)):
        raise Feedback(f'Invalid line range {first}-{end_line} for {label} (total {total} lines)')
    prefix=''.join(lines[:first-1])
    window=''.join(lines[first-1:stop])
    suffix=''.join(lines[stop:])
    if window.count(old)!=1:
        raise Feedback(f'Expected exactly one occurrence in lines {first}-{stop} of {label}. '+edit_hint(window,old,label,line_offset=first-1))
    return prefix+window.replace(old,new)+suffix

def cross_check(parsed,assets,links=None):
    """Check references, or collect a bounded sample of local links without running DOM checks."""
    from urllib.parse import unquote,urlsplit
    from lxml import html as lhtml,etree
    import posixpath
    paths={p.as_posix() for p in parsed}|set(assets)
    warnings={}
    scripts={}
    pages=[]
    imports={}
    def linked(source,target):
        if links is not None and len(links)<13:
            links[source,target]=None
    def warn(text):
        if len(warnings)<12:
            warnings[text[:200]]=None

    def resolve(source,ref):
        try:
            u=urlsplit(ref.strip().replace('\\','/'))
        except ValueError:
            warn(f'{source}: malformed reference')
            return None
        if u.scheme or u.netloc or not u.path:return None
        path=unquote(u.path)
        # Preserve leading ../ instead of treating an out-of-project reference as local.
        parent=posixpath.dirname(source)
        return posixpath.normpath(path.lstrip('/') if path.startswith('/') else posixpath.join(parent,path))

    def check_ids(page,ids,source,code):
        for m in re.finditer(r'''(?:getElementById\(\s*['"]|querySelector\(\s*['"]#)([A-Za-z_][\w-]*)['"]\s*\)''',code):
            if m[1] not in ids:
                warn(f'{source}: references missing HTML id "#{m[1]}" in {page}')

    for path,(content,_) in parsed.items():
        name=path.as_posix()
        ext=path.suffix.lower()
        if ext=='.html':
            try:
                doc=lhtml.document_fromstring(content,parser=etree.HTMLParser(no_network=True))
            except (ValueError,etree.LxmlError):
                warn(f'{name}: could not inspect HTML references')
                continue
            ids=set(doc.xpath('//@id'))
            sources=[]
            for node in doc.xpath('//script|//link[@href]|//img[@src]'):
                ref=node.get('href' if node.tag=='link' else 'src')
                if ref is None:
                    if links is None and node.tag=='script' and node.text:check_ids(name,ids,name,node.text)
                    continue
                target=resolve(name,ref)
                if target is None:continue
                if target not in paths:
                    warn(f'{name}: local reference "{ref[:100]}" not found in staged files')
                else:
                    linked(name,target)
                    if node.tag=='script':sources.append(target)
            pages.append((name,ids,sources))
        elif ext=='.css':
            css=re.sub(r'/\*.*?\*/','',content,flags=re.S)
            for m in re.finditer(r"""(?:url\(\s*['"]?|@import\s+['"])([^'"\s()]+)""",css,re.I):
                target=resolve(name,m[1])
                if target in paths:linked(name,target)
                elif target:
                    warn(f'{name}: local reference "{m[1][:100]}" not found in staged files')
        elif ext in ('.js','.mjs'):
            scripts[name]=content
            imports[name]=[]
            for m in re.finditer(r'''(?:\bfrom\s+|\bimport\s*(?:\(\s*)?|\brequire\(\s*)['"](\.\.?/[^'"\n]+)['"]''',content):
                ref=m[1]
                base=resolve(name,ref)
                if not base:continue
                target=next((c for c in (base,base+'.js',base+'.mjs',base+'.json',base+'/index.js') if c in paths),None)
                if target:
                    linked(name,target)
                    if links is None:imports[name].append(target)
                else:warn(f'{name}: relative import "{ref[:100]}" not found in staged files')
        elif ext=='.py':
            try:tree=ast.parse(content)
            except (SyntaxError,ValueError,RecursionError):continue
            for node in ast.walk(tree):
                if isinstance(node,ast.ImportFrom) and node.level and node.module:
                    base=resolve(name,'../'*(node.level-1)+node.module.replace('.','/'))
                    if base:
                        target=next((c for c in (base+'.py',base+'/__init__.py') if c in paths),None)
                        if target:linked(name,target)
                        else:warn(f'{name}: relative import "{"."*node.level}{node.module}" not found in staged files')
        if links is not None and len(links)>=13:break
    if links is not None:return
    for page,ids,queue in pages:
        seen=set()
        while queue and len(warnings)<12:
            source=queue.pop()
            if source in seen or source not in scripts:continue
            seen.add(source)
            check_ids(page,ids,source,scripts[source])
            queue.extend(imports[source])
    return list(warnings)

def preview(text,budget):
    # Budget after JSON escaping, including long lines of quotes or backslashes.
    end=min(len(text),budget)
    while end and len(js(text[:end]))>budget:
        end=end*9//10
    return text[:end]

@tool(write=True)
def patch_copy(file:str,old_text:str,new_text:str,project:str='',start_line:int=0,end_line:int=0)->str:
    """Apply a unique exact replacement in a staged copy of one Inbox or Results text file (optional start_line/end_line to disambiguate). Read first. Returns diff and syntax checks. Never edits source."""
    src=read(file)
    updated=_apply_unique_edit(src,old_text,new_text,file,start_line,end_line,prefix_msg='Expected exactly one occurrence and a change in ')
    name=locate(file).name
    return stage({name:updated},{name:src},project=project,source=rel(locate(file)))
def stage(files,originals,assets=None,project='',source='',omitted=()):
    assets=assets or {}
    check(0<len(files)<=120 and sum(len(x) for x in files.values())<1200000,'Need 1-120 files within 1200k characters')
    parsed={}
    for name,content in files.items():
        path=Path(*parts(name))
        check(len(path.parts)<=4,'At most four relative path components')
        check(path.suffix.lower() in TEXT and path not in parsed and path.name.lower() not in RESERVED and all(p.lower() not in IGNORED for p in path.parts[:-1]),'Unsupported name or duplicate file')
        parsed[path]=[content,validate(str(path),content)]
    check(not any(p in q.parents for p in parsed for q in parsed),'File and directory names collide')
    warnings=cross_check(parsed,assets)
    result={};diff=[];changed_details={}
    with pending('Code') as (tmp,folder):
        for path,(content,report) in parsed.items():
            p=tmp/path
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(content.encode())
            check(p.read_bytes()==content.encode(),'Read back failed')
            entry=dict(check=report,sha256=digest(p.read_bytes()))
            result[rel(folder/path)]=entry
            if originals.get(path.as_posix())!=content:
                changed_details[rel(folder/path)]=dict(lines=len(content.splitlines()),**entry)
            name=path.as_posix()
            before=originals.get(name,'')
            if before!=content:
                for line in difflib.unified_diff(before.splitlines(True),content.splitlines(True),
                                                 fromfile='old/'+name,tofile='new/'+name):
                    diff.append(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n')
        for name,raw in assets.items():
            p=tmp/name
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(raw)
            check(p.read_bytes()==raw,'Asset verification failed')
            result[rel(folder/name)]=dict(check='Asset copied byte for byte',sha256=digest(raw))
        changes=''.join(diff)
        (tmp/'changes.diff').write_bytes(changes.encode())
        (tmp/'verification.json').write_text(js(result),encoding='utf8')
        inherited,origin=identity(source,Path(next(iter(files))).stem)
        project_name=track(tmp,project or inherited,source,'verification.json','Code',
                  [p.as_posix() for p,(c,_) in parsed.items() if originals.get(p.as_posix())!=c],omitted,origin)
    details={}
    used=0
    for name,entry in changed_details.items():
        used+=len(js({name:entry}))
        if used>3000:break
        details[name]=entry
    excerpt=preview(changes,3600)
    payload=dict(project=project_name,folder=str(folder),relative_folder=rel(folder),
                 file_count=len(parsed),image_count=len(assets),omitted_count=len(omitted),
                 unchanged_count=len(parsed)-len(changed_details),
                 changed_count=len(changed_details),manifest=rel(folder/'verification.json'),
                 diff_file=rel(folder/'changes.diff'),warnings=[preview(v,195) for v in warnings],
                 diff_preview=excerpt,diff_truncated=len(excerpt)<len(changes),
                 changed_details=details,details_truncated=len(details)<len(changed_details),
                 files=result)
    return js(payload)
@tool(write=True)
def save_handoff(project:str,summary:str,next_steps:list[str],decisions:list[str]=[],blockers:list[str]=[])->str:
    """Save a new dated Markdown project handoff with decisions, blockers and next steps when asked to record project state. Never changes an earlier note."""
    clean(project)
    check(len(js([summary,next_steps,decisions,blockers]))<14000,'Shorten handoff')
    p=fresh('Notes')/(project+'.md')
    body='# '+project+'\n\n'+summary+'\n'
    for label,items in [('Decisions',decisions),('Blockers',blockers),('Next steps',next_steps)]:
        body+='\n## '+label+'\n\n'+('\n'.join('- '+i for i in items) or 'None recorded')+'\n'
    body=body.replace('\r\n','\n').replace('\r','\n')
    p.write_text(body,encoding='utf8')
    return js(dict(file=rel(p),path=str(p),verified=p.read_text('utf8')==body))
@tool()
def find_handoffs(project:str)->str:
    """Retrieve the latest saved project handoffs by exact project name, newest first. Use for continuity and when resuming."""
    return js(handoff_previews(saved_notes(project)))

def saved_notes(project):
    clean(project);found=[]
    dirs=[p for p in owned(OUT).glob('Notes-*') if p.is_dir() and not p.is_symlink() and not p.is_junction()]
    for folder in sorted(dirs,key=lambda p:p.stat().st_mtime_ns,reverse=True):
        if folder.is_symlink() or folder.is_junction():continue
        p=folder/(project+'.md')
        if p.is_file():found.append([rel(p),read(rel(p))])
        if len(found)==3:break
    return found

def handoff_previews(notes,limit=3600):
    return [[path,text[:limit]+(' [continued in file]' if len(text)>limit else '')] for path,text in notes]

@tool(online=True)
def github_snapshot(repository:str)->str:
    """Read a PUBLIC GitHub owner/repo explicitly named by the user. Sends only that name to api.github.com. Returns metadata, recent commits and open issues with links. No credentials, changes or private repositories."""
    import requests
    check(re.fullmatch(r'[A-Za-z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}',repository) and '..' not in repository and not repository.endswith('/.'),'Use owner/repo')
    with requests.Session() as s:
        s.trust_env=False
        def get(suffix):
            r=s.get('https://api.github.com/repos/'+repository+suffix,timeout=(6,12),allow_redirects=False)
            check(r.status_code==200,'GitHub returned '+str(r.status_code))
            return r.json()
        d=get('')
        out={k:d.get(k) for k in ('html_url','description','default_branch','pushed_at','language','archived')}
        try:
            out['commits']=[[i['html_url'],i['commit']['message'][:240]] for i in get('/commits?per_page=4')]
            out['open']=[['PR' if 'pull_request' in i else 'issue',i['html_url'],i['title'][:180]] for i in get('/issues?state=open&per_page=6')]
        except Exception:out['incomplete']=True
        return js(out)


def bundle(folder):
    components=parts(folder.rstrip('/\\'))
    check(len(components)>=2 and components[0] in ('Inbox','Results'),'Choose one subfolder such as Inbox/RateDemo')
    base=owned(BOX if components[0]=='Inbox' else OUT)
    if components[0]=='Results':
        check(len(components)==2 and re.fullmatch('Code-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',components[1]),'Select a staged Code folder')
    for item in components[1:]:base=owned(base/item)
    files={};assets={};skipped=[];visited=0
    relpath=rel
    def scan(directory):
        nonlocal visited
        for p in sorted(directory.iterdir(),key=lambda x:x.name.lower()):
            visited+=1
            check(visited<=600,'Use a smaller project copy')
            rel=p.relative_to(base).as_posix()
            if components[0]=='Results' and rel in ('changes.diff','verification.json',TRACK):continue
            if p.is_symlink() or p.is_junction():raise ValueError('Links are not supported')
            if p.name.startswith('.') or p.name.lower() in IGNORED:
                skipped.append('hidden or generated item');continue
            try:
                clean(p.name)
            except SensitiveName:
                skipped.append('sensitive item excluded')
                continue
            if p.is_dir():
                scan(owned(p));continue
            if p.suffix.lower() not in TEXT|ASSETS or p.name.lower() in RESERVED:
                skipped.append(rel);continue
            check(len(Path(rel).parts)<=4,'Maximum four relative path components')
            if p.suffix.lower() in ASSETS:
                check(len(assets)<32,'Maximum 32 image assets')
                raw=locate(relpath(p),ASSETS).read_bytes()
                check(sum(map(len,assets.values()))+len(raw)<=MAX_ASSETS,'Maximum 8 MB combined image data')
                assets[rel]=raw
                continue
            check(len(files)<120,'Maximum 120 text files')
            files[rel]=read(relpath(p))
            check(sum(len(t) for t in files.values())<1200000,'Project text exceeds 1200k characters')
    scan(base)
    check(files,'No project text files found')
    return files,skipped,assets

def project_map(folder:str,query:str='',any_of:list[str]=[])->str:
    """Complete project map for local callers. MCP pages the same rows for chat."""
    return js(map_data(folder,query,any_of))

def map_data(folder,query,any_of):
    files,skipped,assets=bundle(folder)
    check(len(query)<=90,'Shorten query')
    if not (isinstance(any_of,list) and len(any_of)<=6 and all(isinstance(q,str) and q.strip() and len(q)<=90 for q in any_of)):
        raise Feedback('Use at most six nonempty alternative literals of up to 90 characters each')
    if query and any_of:raise Feedback('Use query or any_of, not both')
    terms_or=[q.casefold() for q in ([query] if query else [])+any_of]
    rows=[]
    landmark=re.compile(r'^\s*(?:class |def |async |import |export |function |const |let |# )|<script|<link| id=|onclick|addEventListener|@media')
    cap=(6 if terms_or else 5) if len(files)<=12 else (3 if terms_or else 1)
    for name,body in files.items():
        lines=body.splitlines()
        hits=0
        samples=[]
        for i,line in enumerate(lines,1):
            if terms_or:
                folded=line.casefold()
                if not any(term in folded for term in terms_or):continue
            elif not landmark.search(line):continue
            hits+=1
            if hits<=cap:samples.append(f'{i} {line.strip()[:120]}')
        if not hits and not terms_or:samples.append(body[:115])
        rows.append(dict(file=name,lines=len(lines),matches=hits,preview=samples))
    project,_=identity(folder,'')
    hints=memory.context(sys.modules[__name__],project,' '.join(terms_or)) if project else None
    # Unsloth Studio can clip long tool results. Keep the summary and search hits visible.
    if terms_or:
        rows.sort(key=lambda row: not row['matches'])
    references={}
    if not terms_or:
        links={}
        cross_check({Path(n):(text,None) for n,text in files.items()},assets,links)
        if links:
            sample=list(links)[:12]
            while len(compact(sample))>1200:sample.pop()
            references=dict(local_links=sample,links_truncated=len(links)>len(sample))
    return dict(folder=folder,file_count=len(rows),image_count=len(assets),omitted_count=len(skipped),
                before_edit="Previews are incomplete. Batch targets with read_file(files=[...]), following next to the end. "
                            "Read all targets before one revise_project call. Verify staged changes. Skip for an unchanged copy.",
                **references,omitted=skipped[:12],project_context=brief(folder),project_memory=hints,files=rows,images=list(assets))

def compact(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))

# Leave room for notes and preferences alongside the page in a 16k character client.
MAP_PAGE=4800

@tool(name='project_map')
def chat_map(folder:str,query:str='',any_of:list[str]=[],cursor:str='',full:bool=False)->str:
    """Inventory Inbox/Name or Results/Code-... before edits. Lists files, landmarks and static [source,target] links. Or search literal query or any_of (1-6). Repeat with next_cursor as cursor. full=true for all rows."""
    if full and cursor:raise Feedback('Use cursor or full, not both.')
    data=map_data(folder,query,any_of)
    if full:return js(data)
    rows=data.pop('files')
    images=data.pop('images')
    if len(compact(data))>9500:
        # Keep paths to full notes and the count of skipped files even when
        # unusually long paths or JSON-escaped notes dominate the response.
        context=data['project_context']
        if context and len(compact(context))>2200:
            context.update(project_notes=preview(context['project_notes'],1800),truncated=True)
        if len(compact(data['omitted']))>1200:
            data.update(omitted=[],omitted_preview_truncated=True)
    data['matching_files']=sum(bool(row['matches']) for row in rows)
    budget=max(1,min(MAP_PAGE,15000-len(compact(data))))
    # Keep RC1's small-project ordering. For large listings, surface source landmarks
    # or search hits before the low-signal fallback previews and image names.
    if len(compact([rows,images]))<=budget and not cursor:
        return compact(dict(data,next_cursor=None,files=rows,images=images))
    rows.sort(key=lambda row:not row['matches'])
    stamp=digest(compact([folder,query,any_of,rows,images]).encode())[:20]
    start=0
    total=len(rows)+len(images)
    if cursor:
        key,_,index=cursor.partition(':')
        if key!=stamp or not re.fullmatch('[0-9]{1,3}',index) or not 0<int(index)<total:
            raise Feedback('Map changed or cursor invalid. Restart project_map without cursor.')
        start=int(index)
    used=0
    stop=start
    for item in (rows+images)[start:]:
        cost=len(compact(item))+1
        if used and used+cost>budget:break
        used+=cost
        stop+=1
    data.update(next_cursor=f'{stamp}:{stop}' if stop<total else None,
                files=rows[start:stop],images=images[max(0,start-len(rows)):max(0,stop-len(rows))])
    return compact(data)

def revise_project(folder:str,edits:list[dict[str,Any]],project:str='')->str:
    """Stage a whole small text project into a NEW Results folder. folder is Inbox/Name or Results/Code-... . edits is a list of {file,old,new} (optional start_line, end_line) with exact unique text, filenames relative to folder. Use [] for unchanged copy. Keeps supported text and local raster images, verifies syntax and records diff. No edits in place."""
    files,skipped,assets=bundle(folder)
    check(len(edits)<=24 and len(js(edits))<100000,'Use fewer or smaller edits')
    result=files.copy()
    for edit in edits:
        check(isinstance(edit,dict) and {'file','old','new'}<=set(edit)<= {'file','old','new','start_line','end_line'},'Each edit needs file, old, new (optional start_line, end_line)')
        check(isinstance(edit['file'],str),'Each edit needs file, old, new')
        name=edit['file'].replace('\\','/')
        prefix=folder.replace('\\','/').rstrip('/')+'/'
        if name.startswith(prefix):name=name[len(prefix):]
        check(name in files,'Use a filename from project_map')
        result[name]=_apply_unique_edit(result[name],edit['old'],edit['new'],name,edit.get('start_line',0),edit.get('end_line',0))
    check(not edits or result!=files,'Edits canceled out')
    r=json.loads(stage(result,files,assets,project=project,source=folder,omitted=skipped))
    manifest=r.pop('files')
    changed=[n for n in files if files[n]!=result[n]]
    # RC1 counts only text in file_count and unchanged_count. All bundled
    # images are copied verbatim, so include them in the project totals.
    totals={}
    if assets:
        totals=dict(total_files=len(manifest),total_unchanged=len(manifest)-len(changed),
                    unchanged_text=r['unchanged_count'],unchanged_images=len(assets))
    r={'changed':changed,**totals,**r,'omitted':skipped[:12],'files':manifest}
    return js(r)

@tool(write=True,name='revise_project')
def chat_revision(folder:str,edits:list[dict[str,Any]],project:str='',full:bool=False)->str:
    """Stage a NEW Results copy with local images. Read targets first. edits: [{file,old,new}] (optional start_line, end_line) with relative paths and exact unique text, or [] to copy. Full hashes on disk or inline with full=true."""
    raw=revise_project(folder,edits,project)
    if full or len(raw)<=6000:return raw
    result=json.loads(raw)
    # Never stage a second copy just to recover the hashes. The saved manifest
    # and diff belong to the exact copy named by this receipt.
    result['manifest_entries']=len(result.pop('files'))
    result['files_in_manifest']=True
    if len(compact(result))>14000:
        result.update(diff_preview='',diff_truncated=True,changed_details={},details_truncated=True)
    if len(compact(result))>14000:
        result.update(omitted=[],omitted_preview_truncated=True)
    return compact(result)

@tool(write=True)
def test_page(file:str,interactive:bool=False,steps:list[list[str]]=[],screenshots:bool=False,vision_question:str='',vision_detail:str='')->str:
    """Check verified staged HTML only (Results/Code-.../index.html) at 360/390/1280px. JS off unless interactive=true. Optional steps: [fill/select/expect,id,val] or [click/check/uncheck,id]. Optional screenshots=true saves 390/1280px PNGs; vision_question (vision_detail fast/balanced/high) inspects them locally. No external resources."""
    path=parts(file)
    check(len(path)>=3 and path[0]=='Results' and file.lower().endswith('.html'),'Choose a staged Results/Code-... HTML file')
    vision_question,vision_detail=_vision_args(vision_question,vision_detail)
    folder='/'.join(path[:2]);entry='/'.join(path[2:])
    files,skipped,assets=bundle(folder)
    manifest=json.loads(read(folder+'/verification.json'))
    check(entry in files and len(manifest)==len(files)+len(assets),'Staged files changed. Stage a fresh copy.')
    served={}
    for name,value in files.items():
        p=locate(folder+'/'+name)
        data=p.read_bytes()
        check(digest(data)==manifest.get(rel(p),{}).get('sha256') and data.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')==value,'Hash mismatch. Stage a fresh copy.')
        if p.suffix.lower() in ('.html','.css','.js','.mjs','.json'):served[name]=value
    for name,raw in assets.items():
        check(digest(raw)==manifest.get(folder+'/'+name,{}).get('sha256'),'Image hash mismatch')
        served[name]={'encoded':base64.b64encode(raw).decode('ascii')}
    check(not steps or interactive,'Request interactive browser testing to use steps')
    check(len(steps)<=10,'Use at most ten steps')
    steps=[list(step) for step in steps]
    for step in steps:
        check(step and step[0] in ('click','fill','expect','select','check','uncheck') and len(step)==(2 if step[0] in ('click','check','uncheck') else 3),'Use fill/select/expect with ID and value, or click/check/uncheck with ID')
        step[1]=step[1].removeprefix('#')
        check(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]{0,72}',step[1]) and len(step[-1])<=160,'Use simple IDs and short values')
    capture=bool(screenshots or vision_question)
    prewarmed=vision_worker.prewarm_async() if vision_question else False
    payload=js(dict(files=served,entry=entry,steps=steps,interactive=interactive,capture_screenshots=capture))
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','WINDIR','PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','COMSPEC')}
    env['PLAYWRIGHT_BROWSERS_PATH']=str(Path.home()/'AppData/Local/ms-playwright')
    proc=subprocess.run([str(NODE),str(Path(__file__).with_name('browser-check.cjs'))],cwd=ROOT,env=env,input=payload.encode(),capture_output=True,timeout=65,creationflags=NO_WINDOW)
    check(proc.returncode==0,'Browser test unavailable. '+proc.stderr.decode('utf8','replace')[:270])
    rows=json.loads(proc.stdout)
    check([r['width'] for r in rows]==[360,390,1280],'Incomplete run')
    check_dir=fresh('Check')
    saved_shots=[];visually_verified=0
    for row in rows:
        b64=row.pop('_screenshot_b64',None)
        if not (capture and isinstance(b64,str) and b64):continue
        try:raw_png=base64.b64decode(b64,validate=True)
        except ValueError:continue
        if not raw_png.startswith(b'\x89PNG\r\n\x1a\n') or len(raw_png)>1_500_000:continue
        shot_path=check_dir/f"screen-{row['width']}.png"
        shot_path.write_bytes(raw_png)
        shot_rel=rel(shot_path)
        row['screenshot']=shot_rel
        saved_shots.append(shot_rel)
        if vision_question:
            mode=_screenshot_mode(vision_question)
            prompt=vision_question
            if mode=='ocr':
                prompt+=_OCR_NOTE
            vr=vision_worker.inspect_bytes(raw_png,question=prompt,mode=mode,detail=vision_detail)
            row['vision']=dict(mode=mode,**_trim_vision(vr))
            if vr.get('status')=='inspected' and vr.get('visually_verified'):
                visually_verified+=1
    report=dict(file=file,interactive=interactive,steps=steps,passed=all(x['passed'] for x in rows),screens=rows,
                omitted=skipped[:12],scope='Layout and listed steps only. No remote assets. Browser script execution '+('enabled' if interactive else 'disabled'))
    if capture:
        report['screenshots']=saved_shots
        report['visually_verified_count']=visually_verified
    if vision_question:
        report['vision_prewarmed']=prewarmed
    dst=check_dir/'browser.json'
    dst.write_text(js(dict(**report,manifest=manifest)),encoding='utf8')
    report['report']=rel(dst)
    return js(report)



# The record travels with the copy. No polling, conversation logging or external database.
TRACK='.workshop.json'
def track(tmp,project,source,manifest,kind,changed=(),omitted=(),origin=''):
    project=clean(project.strip())
    record=dict(project=project,source=source,kind=kind,created_ns=time.time_ns(),
                manifest_sha256=digest((tmp/manifest).read_bytes()),origin=origin,
                modified=list(changed)[:40],omitted_count=len(omitted))
    (tmp/TRACK).write_text(js(record),encoding='utf8')
    return project

def load_record(folder):
    try:
        owned(folder)
        p=folder/TRACK
        check(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.stat().st_size<32000,'Invalid receipt')
        item=json.loads(p.read_bytes())
        clean(item['project'])
        check(isinstance(item['created_ns'],int) and item['kind'] in ('CAD','Code'),'Invalid receipt')
        return item
    except (OSError,ValueError,KeyError,TypeError):return None

def identity(source,fallback):
    if source:
        path=parts(source.rstrip('/\\'))
        if path[0]=='Results' and len(path)>=2:
            prev=load_record(OUT/path[1])
            if prev:return prev['project'],prev.get('origin','')
        if path[0]=='Inbox' and len(path)>1:
            return (path[1] if len(path)>2 or (BOX/path[1]).is_dir() else Path(path[1]).stem),source
    return fallback,''

def brief(folder):
    path=folder.rstrip('/\\')+'/WORKSHOP.md'
    try:
        p=locate(path,suggest=False)
        text=screen(p.read_text('utf-8-sig'))
        return dict(file=rel(p),project_notes=text[:1800],truncated=len(text)>1800)
    except (ValueError,OSError):return None

def saved_tests(folder,manifest):
    # Only link reports for this exact folder and version of the files.
    hits=[]
    for p in owned(OUT).glob('Check-*/browser.json'):
        try:
            p=locate(rel(p))
            if p.stat().st_size>220000:continue
            report=json.loads(p.read_bytes())
            if not report['file'].startswith(rel(folder)+'/') or report['manifest']!=manifest:continue
            screens=report['screens']
            if [s['width'] for s in screens]!=[360,390,1280]:continue
            hits.append((p.stat().st_mtime_ns,dict(file=report['file'],report=rel(p),
                passed=report['passed'] is True and all(s['passed'] is True for s in screens),
                mode='interaction' if report['interactive'] and report['steps'] else 'layout',
                widths=[s['width'] for s in screens],overflow_px=[s['overflow_px'] for s in screens],
                observations=[dict(id=o['id'],actual=str(o['actual'])[:120]) for o in screens[0]['observed'][:4]])))
        except (TypeError,KeyError,AttributeError,IndexError,ValueError,OSError):continue
    return [x for _,x in sorted(hits,key=lambda t:t[0],reverse=True)[:4]]

def latest_summary(root,rec):
    summary=dict(folder=rel(root),kind=rec['kind'],source=rec.get('source'),modified=rec.get('modified',[])[:12],
                 omitted_count=rec.get('omitted_count'),integrity='unknown',browser_tests=[])
    try:
        if rec['kind']=='Code':
            p=locate(rel(root)+'/verification.json')
            raw=p.read_bytes()
            check(digest(raw)==rec['manifest_sha256'],'Changed manifest')
            manifest=json.loads(raw)
            check(0<len(manifest)<=120+32,'Invalid manifest')
            for name,info in manifest.items():
                check(name.startswith(rel(root)+'/') and digest(locate(name,TEXT|ASSETS).read_bytes())==info['sha256'],'Changed file')
            summary['files']=list(manifest)[:15]
            summary['browser_tests']=saved_tests(root,manifest)
        else:
            p=locate(rel(root)+'/parts/checks.json')
            raw=p.read_bytes()
            check(digest(raw)==rec['manifest_sha256'],'Changed CAD report')
            checks=json.loads(raw)
            check(0<len(checks['sha256'])<=12,'Invalid CAD report')
            summary['files']=[]
            for name,sha in checks['sha256'].items():
                path=rel(root)+'/parts/'+clean(name)
                check(digest(locate(path,SHAPES).read_bytes())==sha,'Changed geometry')
                summary['files'].append(path)
            summary['design_report']=rel(p)
        summary['integrity']='recorded files match'
    except (ValueError,OSError,TypeError,KeyError,AttributeError,IndexError):
        summary.update(integrity='changed or missing files, verify again',browser_tests=[])
    return summary

@tool()
def resume_project(project:str='')->str:
    """Resume by project name or list recent choices if empty. Returns latest copy, browser checks, memory, blockers, next steps and note previews. Use find_handoffs for longer previews."""
    query=project.strip().rstrip('/\\')
    if query.lower().startswith(('inbox/','inbox\\')):query=parts(query)[1]
    if query:clean(query)
    records=[];names={}
    for p in owned(OUT).iterdir():
        if not p.is_dir() or p.is_symlink() or p.is_junction():continue
        if re.fullmatch(r'(Code|CAD)-\d{8}-\d{6}-[a-f0-9]{6}',p.name):
            rec=load_record(p)
            if not rec:continue
            name=rec['project'];stamp=rec['created_ns']
            if query.casefold()==name.casefold():records.append((stamp,p,rec))
            names[name]=max(names.get(name,0),stamp)
        elif p.name.startswith('Notes-') and not query:
            for f in p.glob('*.md'):
                try:
                    name=clean(f.stem)
                    if f.is_file() and not f.is_symlink():names[name]=max(names.get(name,0),f.stat().st_mtime_ns)
                except (ValueError,OSError):pass
    if not query:
        inbox_dirs=[]
        try:
            for d in sorted(owned(BOX).iterdir(),key=lambda x:x.name.casefold()):
                if d.is_dir() and not d.is_symlink() and not d.is_junction():
                    try:inbox_dirs.append(clean(d.name))
                    except ValueError:pass
        except (ValueError,OSError):pass
        return js(dict(recent_projects=sorted(names,key=lambda n:(-names[n],n.casefold()))[:10],inbox_projects=inbox_dirs[:15],action='Choose an exact project name before editing.'))
    records.sort(key=lambda x:x[0],reverse=True)
    inbox=owned(BOX)/query
    source=rel(owned(inbox)) if inbox.is_dir() and not inbox.is_symlink() and not inbox.is_junction() else None
    full=saved_notes(query)
    notes=handoff_previews(full,600)
    def section_items(heading):
        if not full:return []
        _,marker,tail=full[0][1].rpartition('\n## '+heading+'\n')
        if not marker:return []
        # save_handoff writes Markdown bullets and preserves embedded newlines.
        # Retain continuation lines when extracting from the complete note.
        items=[]
        for line in tail.partition('\n## ')[0].splitlines():
            if line.startswith('- '):items.append(line[2:])
            elif items:items[-1]+='\n'+line
        return [item.strip() for item in items]
    steps=section_items('Next steps')
    blockers=section_items('Blockers')
    answer=dict(project=query,inbox=source,latest=None,
                last_next_steps=[v[:300] for v in steps[:6]],last_blockers=[v[:300] for v in blockers[:6]],
                actions_truncated=any(len(items)>6 or any(len(v)>300 for v in items) for items in (steps,blockers)),
                previous_folders=[rel(p) for _,p,_ in records[1:4]],
                handoffs=notes[:2],project_context=brief(source) if source else None)
    if full and (steps or blockers):
        answer['actions_source']=full[0][0]
        answer['actions_scope']=('Latest full note, shortened actions. Read the file for omitted details.'
            if answer['actions_truncated'] else
            'Extracted from the latest full note. Use these actions directly even when the preview is clipped.')
    if records:
        _,p,rec=records[0]
        answer['latest']=latest_summary(p,rec)
        tests=answer['latest']['browser_tests']
        if rec['kind']=='Code' and (not tests or not tests[0]['passed']):
            for _,prior,r in records[1:4]:
                if r['kind']!='Code':continue
                old=latest_summary(prior,r)
                tests=old['browser_tests']
                if tests and tests[0]['passed']:
                    answer['previous_passing_copy']=dict(folder=old['folder'],test=tests[0],applies_to_latest=False)
                    break
    hints=memory.context(sys.modules[__name__],query)
    if hints['notes'] or hints['recheck'] or hints.get('last_cad') or hints.get('error'):answer['project_memory']=hints
    answer['found']=bool(notes or source or records or hints['notes'])
    if not answer['found']:
        answer['status']='No exact project folder, tracked build or handoff. Stop lookup. Ask for the project name or file.'
    answer['handoffs']=answer.pop('handoffs')
    return js(answer)

sys.path.insert(0,str(ROOT))
import project_memory as memory
project_memory=memory.register(sys.modules[__name__])
import research_tools
research_tools.register(sys.modules[__name__])

import browser_reader
browser_reader.register(sys.modules[__name__])

import cad_preview
import vision_worker
inspect_image=vision_worker.register(sys.modules[__name__])

import project_rag
search_project=project_rag.register(sys.modules[__name__])

if __name__=='__main__':server.run(transport='stdio')
