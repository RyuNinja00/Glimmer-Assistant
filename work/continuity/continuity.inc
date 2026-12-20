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
        p=locate(path)
        text=read(path)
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
            check(0<len(manifest)<=72,'Invalid manifest')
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
    """First step for resuming work, locating a recent copy or recalling a project in a fresh chat. Give the project name without Inbox/. Returns the newest tracked build, actual paths, linked browser results, project notes and saved handoffs. Empty name lists recent choices."""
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
        return js(dict(recent_projects=sorted(names,key=names.get,reverse=True)[:10],action='Choose an exact project name before editing.'))
    records.sort(key=lambda x:x[0],reverse=True)
    inbox=owned(BOX)/query
    source=rel(owned(inbox)) if inbox.is_dir() and not inbox.is_symlink() and not inbox.is_junction() else None
    notes=json.loads(find_handoffs(query))
    answer=dict(project=query,inbox=source,latest=None,previous_folders=[rel(p) for _,p,_ in records[1:4]],
                handoffs=notes[:2],project_context=brief(source) if source else None)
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
    answer['found']=bool(notes or source or records)
    if not answer['found']:
        answer['status']='No exact project folder, tracked build or handoff. Stop lookup. Ask for the project name or file.'
    return js(answer)
