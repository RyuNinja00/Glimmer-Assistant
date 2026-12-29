"""Put an approved copy into use, with a backup and undo. Also brings a public GitHub project into Inbox.

A linked folder is chosen by the owner in Link project.cmd. The model can never add one.
"""
import io, json, os, re, shutil, stat, tempfile, threading, time, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
import project_files as pf

D = Path(__file__).resolve().parent
LINKS = D/'Linked projects.json'
LOCK = threading.RLock()
MAX_ZIP = 120_000_000
MAX_UNPACKED = 400_000_000


def links():
    if not LINKS.is_file():
        return {}
    data = json.loads(LINKS.read_bytes())
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        raise ValueError('Linked projects.json is damaged. Link the project again with Link project.cmd')
    return data


def linked(name):
    path = next((v for k, v in links().items() if k.casefold() == name.casefold()), None)
    if not path:
        return None
    folder = Path(path)
    if not folder.is_dir():
        raise ValueError(f'The linked folder for {name} is missing. Reconnect the drive or link it again')
    return folder.resolve()


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists() and os.name != 'nt':
            shutil.copymode(path, handle.name)
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def current(path):
    """Bytes of a plain file, or None. Refuses links so a write cannot land elsewhere."""
    if path.is_symlink() or path.is_junction():
        raise ValueError(f'{path.name} is a link. Change it by hand')
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f'{path.name} is a folder')
    return path.read_bytes()


def inside(root, name):
    p = root/Path(*PurePosixPath(name).parts)
    if not p.resolve().is_relative_to(root):
        raise ValueError(f'{name} leaves the project folder through a link')
    return p


def link_index(w, project, outside):
    # Names and hashes only. Tie the ledger to the exact destination as well as the Inbox name.
    identity = project.casefold()+'\n'+str(outside)
    return LINKS.with_name('Linked-'+w.digest(identity.encode())+'.json')


def known_files(w, project, outside):
    path = link_index(w, project, outside)
    if not path.exists():
        return {}
    w.check(path.resolve() == path and path.stat().st_nlink == 1, 'Invalid link record')
    data = json.loads(path.read_bytes())
    w.check(isinstance(data,dict) and all(isinstance(k,str) and isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v)
            for k,v in data.items()), 'Invalid link record')
    return data


def remember(w, project, outside, files):
    path = link_index(w, project, outside)
    write_atomic(path, json.dumps(files).encode())


def staged(w, folder):
    items = w.parts(folder.rstrip('/\\'))
    w.check(len(items) == 2 and items[0] == 'Results' and re.fullmatch(r'Code-\d{8}-\d{6}-[0-9a-f]{6}', items[1]),
            'Choose the staged Results/Code-... folder to apply')
    root = w.owned(w.OUT/items[1])
    record = w.load_record(root)
    w.check(record, 'This copy has no project record. Stage it again')
    raw = w.locate(folder.rstrip('/\\')+'/verification.json').read_bytes()
    w.check(w.digest(raw) == record['manifest_sha256'], 'The staged copy changed after it was checked. Stage it again')
    files = {}
    for name, info in json.loads(raw).items():
        short = name.split('/', 2)[2]
        data = w.locate(name, w.TEXT | w.ASSETS).read_bytes()
        w.check(w.digest(data) == info['sha256'], f'{short} changed after it was checked. Stage it again')
        if w.typed(Path(short), w.TEXT):
            files[short] = data
    return root, record, files


def plan_changes(w, folder):
    """Compare a verified copy with its source. Compare only intended changes, and flag drift elsewhere."""
    root, record, files = staged(w, folder)
    base = w.load_base(root)
    origin = record.get('origin') or ''
    if origin:
        w.check(base, 'This copy predates apply support. Make a fresh copy with revise_project first')
        parts = w.parts(origin)
        source = w.BOX.parent/Path(*parts)
        # Never redirect a deleted project directory's changes into its parent.
        single = record.get('origin_is_file', len(base)==1 and source.name in base)
        target = source.parent if single else source
        w.owned(target)
        name = parts[1] if len(parts) > 1 and (w.BOX/parts[1]).is_dir() else ''
        within = '/'.join(target.relative_to(w.BOX/name).parts) if name else ''
        if single and name:
            record = dict(record, single_file_project=True)
    else:
        name = w.clean(record['project'])
        target, within = w.BOX/name, ''
        w.check(not target.exists(), f'Inbox/{name} already exists. Stage the change from that project with revise_project')
        base = {}
    places = [('Inbox', target)]
    outside = linked(name) if name else None
    if outside:
        places.append(('linked folder', inside(outside, within) if within else outside))
    changes, conflicts, drift = [], [], []
    for label, place in places:
        place_root = place.resolve()
        for short in sorted(set(files) | set(base)):
            after = files.get(short)
            expected = base.get(short)
            intended = w.digest(after) if after is not None else None
            if intended == expected:
                try:
                    before = current(inside(place_root, short))
                    if before is None or w.digest(before) != expected:
                        drift.append(f'{label}: {short}')
                except (ValueError,OSError):
                    drift.append(f'{label}: {short}')
                continue
            path = inside(place_root, short)
            before = current(path)
            actual = w.digest(before) if before is not None else None
            if actual == intended:
                continue
            if before is not None and after is not None:
                try:
                    if pf.normalized(before) == pf.normalized(after):
                        continue
                except ValueError:
                    pass
            if actual != expected:
                conflicts.append(f'{label}: {short} '+('was changed' if before is not None and expected else
                                                       'was removed' if before is None else 'already exists')+' after this copy was made')
                continue
            changes.append(dict(place=label, path=path, name=short, before=before, after=after))
    if drift:
        record = dict(record, surroundings_changed=drift[:12], retest_recommended=True)
    return record, places, changes, conflicts


def commit(changes):
    done = []
    try:
        for item in changes:
            if current(item['path']) != item['before']:
                raise ValueError(f"{item['name']} changed while applying")
            done.append(item)
            if item['after'] is None:
                item['path'].unlink()
            else:
                write_atomic(item['path'], item['after'])
            if current(item['path']) != item['after']:
                raise ValueError(f"{item['name']} did not verify after writing")
    except Exception as exc:
        conflicts = 0
        for item in reversed(done):
            try:
                now = current(item['path'])
                if now == item['before']:
                    continue
                if now != item['after']:
                    conflicts += 1
                    continue
                if item['before'] is None:
                    item['path'].unlink(missing_ok=True)
                else:
                    write_atomic(item['path'], item['before'])
                conflicts += current(item['path']) != item['before']
            except (OSError, ValueError):
                conflicts += 1
        if conflicts:
            raise ValueError(f"Operation stopped. Check {conflicts} changed or unavailable files against the Results backup before retrying") from exc
        raise


def backup(w, project, source, changes, kind, *, pending=False):
    """Saved before any change. Undo reads only this record."""
    with w.pending('Backup') as (tmp, final):
        rows = []
        for number, item in enumerate(changes):
            row = dict(place=item['place'], name=item['name'], path=str(item['path']),
                       before=None if item['before'] is None else f'files/{number}.bin',
                       before_sha256=None if item['before'] is None else w.digest(item['before']),
                       after_sha256=None if item['after'] is None else w.digest(item['after']))
            if item['before'] is not None:
                (tmp/'files').mkdir(exist_ok=True)
                (tmp/row['before']).write_bytes(item['before'])
            rows.append(row)
        (tmp/'backup.json').write_text(json.dumps(dict(project=project, source=source, kind=kind, undone=False, applied=not pending,
                                                       created_ns=time.time_ns(), files=rows)), encoding='utf8')
    return final


def commit_with_backup(w, project, source, changes, kind):
    saved = backup(w, project, source, changes, kind, pending=True)
    record = saved/'backup.json'
    raw = record.read_bytes()
    data = json.loads(raw)
    data['applied'] = True
    # A failed apply must not hide the previous successful undo point.
    commit(changes + [dict(name="backup.json", path=record, before=raw, after=json.dumps(data).encode())])
    return saved


def listing(changes):
    return [dict(place=c['place'], file=c['name'], action='delete' if c['after'] is None else 'create' if c['before'] is None else 'update')
            for c in changes]


def undo(w, folder, project):
    found = []
    for p in w.owned(w.OUT).glob('Backup-*/backup.json'):
        try:
            if p.resolve() != p or not p.is_file() or p.stat().st_nlink != 1:
                continue
            raw = p.read_bytes()
            data = json.loads(raw)
            if not (isinstance(data, dict) and isinstance(data.get("created_ns"), int)
                    and isinstance(data.get("files"), list) and isinstance(data.get("project"), str)):
                continue
            if folder and w.rel(p.parent) != folder.replace('\\', '/').rstrip('/'):
                continue
            if project and data['project'].casefold() != project.casefold():
                continue
            if data.get('applied', True) and not data['undone']:
                found.append((data['created_ns'], p, data, raw))
        except (OSError, ValueError, KeyError, AttributeError):
            continue
    w.check(folder or project, 'Give the project name or the Results/Backup-... folder to undo')
    w.check(found, 'Nothing left to undo for that project')
    _, record, data, original_record = max(found, key=lambda x: x[0])
    allowed = [w.BOX.resolve()]
    allowed += [Path(v).resolve() for v in links().values() if Path(v).is_dir()]
    changes = []
    seen = set()
    for number, row in enumerate(data['files']):
        w.check(isinstance(row, dict) and isinstance(row.get("path"), str) and
                isinstance(row.get("name"), str) and "before" in row and "before_sha256" in row
                and "after_sha256" in row and "place" in row, "The backup record is damaged")
        path = Path(row['path'])
        w.check(path.is_absolute() and path.resolve() == path and path not in seen,
                "A backup destination is linked, repeated or invalid. Check the project folder")
        seen.add(path)
        w.check(any(path.parent.resolve().is_relative_to(a) for a in allowed), 'The backup points outside Inbox and the linked folders')
        now = current(path)
        w.check((w.digest(now) if now is not None else None) == row['after_sha256'],
                f"{row['name']} was edited after it was applied. Undo it by hand using {w.rel(record.parent)}")
        old = None
        if row['before'] is not None:
            w.check(row['before'] == f'files/{number}.bin', 'The backup file list is damaged')
            saved = record.parent/row['before']
            w.check(saved.resolve() == saved and saved.is_file() and saved.stat().st_nlink == 1,
                    'The backup file is missing or linked')
            old = saved.read_bytes()
        w.check((w.digest(old) if old is not None else None) == row['before_sha256'], 'The backup file is damaged')
        changes.append(dict(place=row['place'], path=path, name=row['name'], before=now, after=old))
    data['undone'] = True
    # Treat the undo marker as the last write. A disk failure here must not
    # leave restored project files paired with an active undo record.
    commit(changes + [dict(name="backup.json", path=record, before=original_record,
                           after=json.dumps(data).encode())])
    # An undone refresh can have reintroduced a confirmed copy of a deleted file.
    refresh_undo = data.get('kind') == 'refresh'
    if refresh_undo or any(c['place']=='linked folder' for c in changes):
        try:
            update_link_index(w, data['project'], changes, refresh=refresh_undo)
        except (OSError,ValueError):
            pass  # The file transaction already committed.
    w.learning.undone(data['project'], data.get('source'), w.rel(record.parent))
    return data['project'], w.rel(record.parent), changes


def refresh(w, project):
    """Bring the owner's later edits in a linked folder back into the Inbox copy."""
    outside = linked(project)
    w.check(outside, f'{project} has no linked folder. The owner can add one with Link project.cmd')
    target = w.owned(w.BOX/project)
    changes = []
    known = known_files(w, project, outside)
    seen = set()
    for name, data in source_files(w, outside):
        seen.add(name.casefold())
        path = inside(target, name)
        before = current(path)
        if before != data:
            # Refresh has a common ancestor only for files this link has actually synchronized.
            expected = known.get(name)
            if expected and before is not None and w.digest(before) != expected:
                if w.digest(data) == expected:
                    continue
                raise w.Feedback(f'Nothing refreshed. Both copies of {name} changed. Compare them and resolve the difference first')
            changes.append(dict(place='Inbox', path=path, name=name, before=before, after=data))
    # Never infer a deletion from a skipped entry, a link or an Inbox-only addition.
    for name, sha in known.items():
        if name.casefold() in seen:
            continue
        remote = inside(outside, name)
        if remote.exists() or remote.is_symlink() or remote.resolve() != remote:
            continue
        path = inside(target, name)
        before = current(path)
        if before is not None and w.digest(before) != sha:
            raise w.Feedback(f'Nothing refreshed. {name} was edited in Inbox and removed in the linked folder. Compare both copies first')
        if before is not None:
            changes.append(dict(place='Inbox', path=path, name=name, before=before, after=None))
    return changes


def update_link_index(w, project, changes, refresh=False):
    outside = linked(project)
    if not outside:
        return
    known = known_files(w, project, outside)
    if refresh and not known:
        # Existing installations predate the ledger. Record only confirmed pairs.
        for name, data in source_files(w, outside):
            if current(inside(w.BOX/project, name)) == data:
                known[name] = w.digest(data)
    for item in changes:
        if item['place'] == 'linked folder' or (refresh and item['place'] == 'Inbox'):
            parent = w.BOX/project if refresh else outside
            short = item['path'].relative_to(parent).as_posix()
            if item['after'] is None:
                known.pop(short,None)
            else:
                known[short] = w.digest(item['after'])
    remember(w, project, outside, known)


def source_files(w, root):
    """Everything useful in a real project folder. Never follows links or reads private names."""
    import project_run as run
    count = size = 0

    def walk(folder):
        nonlocal count, size
        for p in sorted(folder.iterdir(), key=lambda x: x.name.lower()):
            if p.name.lower() in run.SKIP | {'.svn', '.idea', '.vs'} or p.is_symlink() or p.is_junction():
                continue
            try:
                w.not_sensitive(p.name)
            except w.SensitiveName:
                continue
            if p.is_dir():
                yield from walk(p)
            elif p.is_file() and p.stat().st_nlink == 1:
                count += 1
                size += p.stat().st_size
                if count > run.MAX_COPY_FILES or size > run.MAX_COPY_BYTES:
                    raise ValueError(f'Over {run.MAX_COPY_FILES} files or {run.MAX_COPY_BYTES//1_000_000} MB. Link a smaller folder')
                yield p.relative_to(root).as_posix(), p.read_bytes()
    yield from walk(root)


def link(w, folder, name=''):
    """Called by the owner's picker only. Copies the project into Inbox and remembers where it came from."""
    folder = Path(folder).resolve()
    w.check(folder.is_dir() and folder != Path(folder.anchor) and folder != Path.home(), 'Choose one project folder')
    w.check(not folder.is_relative_to(w.ROOT) and not w.ROOT.is_relative_to(folder), 'Choose a folder outside Glimmer Workshop')
    name = w.clean((name or folder.name).strip())
    target = w.BOX/name
    with LOCK:
        known = links()
        previous = next((v for k, v in known.items() if k.casefold() == name.casefold()), None)
        if target.exists():
            w.check(previous and Path(previous).resolve() == folder, f'Inbox/{name} already exists. Choose another name')
        else:
            with tempfile.TemporaryDirectory(dir=w.owned(w.BOX), prefix='.importing-') as tmp:
                ready = Path(tmp)/'copy'
                ready.mkdir()
                hashes = {}
                for rel, data in source_files(w, folder):
                    hashes[rel] = w.digest(data)
                    dest = ready/rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                ready.rename(target)
                remember(w, name, folder, hashes)
        known = {k: v for k, v in known.items() if k.casefold() != name.casefold()}
        known[name] = str(folder)
        write_atomic(LINKS, (json.dumps(known, indent=2)+'\n').encode())
    return name


def repository_name(repository):
    value = re.sub(r'^https?://github\.com/', '', repository.strip(), flags=re.I).rstrip('/')
    value = value.removesuffix('.git')
    if not re.fullmatch(r'[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}', value) or '..' in value or value.endswith('/.'):
        raise ValueError('Use owner/repo')
    return value


def fetch_archive(repository, ref):
    import requests
    url = f'https://api.github.com/repos/{repository}/zipball'+('/'+ref if ref else '')
    with requests.Session() as session:
        session.trust_env = False
        for _ in range(4):
            host = urlsplit(url)
            if host.scheme != 'https' or host.hostname not in ('api.github.com', 'codeload.github.com') or host.username:
                raise ValueError('GitHub redirected to an unexpected address')
            with session.get(url, timeout=(8, 60), allow_redirects=False, stream=True) as reply:
                if reply.status_code in (301, 302, 307, 308):
                    url = reply.headers['Location']
                    continue
                if reply.status_code in (403, 429):
                    raise ValueError('GitHub is limiting anonymous requests. Wait up to an hour and retry')
                if reply.status_code != 200:
                    raise ValueError(f'GitHub returned {reply.status_code}. Check the owner/repo name and ref. Private repositories need a manual copy')
                data = bytearray()
                for block in reply.iter_content(262144):
                    data.extend(block)
                    if len(data) > MAX_ZIP:
                        raise ValueError(f'Repository is over {MAX_ZIP//1_000_000} MB. Download it yourself and copy the part you need')
                return bytes(data)
    raise ValueError('Too many GitHub redirects')


def unpack(w, data, target):
    count = size = 0
    skipped = []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            names = info.filename.split('/')[1:]
            if info.is_dir() or not names:
                continue
            count += 1
            size += info.file_size
            w.check(count <= 12000 and size <= MAX_UNPACKED, 'Repository is too large to unpack here')
            short = '/'.join(names)
            if stat.S_ISLNK(info.external_attr >> 16) or any(
                    n in ('', '.', '..') or re.search(r'[<>:"|?*\\\x00-\x1f]', n) or n[-1] in ' .' or w.reserved_name(n) for n in names):
                skipped.append(short)
                continue
            dest = target/Path(*names)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, dest.open('xb') as out:
                shutil.copyfileobj(source, out)
    w.check(count > len(skipped), 'The repository is empty')
    return count-len(skipped), skipped


def register(w):
    @w.tool(write=True, destructive=True)
    def apply_project(folder: str = '', action: str = 'preview', project: str = '') -> str:
        """Put a tested Results/Code-... copy into its source project and linked folder. action preview lists changes, apply writes them after a backup when the user asked, undo reverses the last apply for project, refresh pulls newer linked edits."""
        w.check(action in ('preview', 'apply', 'undo', 'refresh'), 'action must be preview, apply, undo or refresh')
        with LOCK:
            if action == 'undo':
                name, where, changes = undo(w, folder, project)
                return w.js(dict(project=name, action='undone', backup=where, files=listing(changes)[:40],
                                 **w.tasks.follow(name, f'Undid {len(changes)} applied changes', undone_backup=where)))
            if action == 'refresh':
                name = w.clean((project or folder.replace('\\', '/').rstrip('/').rpartition('/')[2]).strip())
                changes = refresh(w, name)
                saved = None
                if changes:
                    saved = commit_with_backup(w, name, 'linked folder', changes, 'refresh')
                try:
                    update_link_index(w, name, changes, refresh=True)
                    note = {}
                except (OSError, ValueError):
                    note = dict(warning='Refresh completed but could not update deletion tracking')
                return w.js(dict(project=name, action='refreshed', **note, changed=len(changes), files=listing(changes)[:40],
                                 backup=w.rel(saved) if saved else None))
            w.check(folder, 'Give the staged Results/Code-... folder')
            record, places, changes, conflicts = plan_changes(w, folder)
            result = dict(project=record['project'], folder=folder, places=[label for label, _ in places],
                          files=listing(changes)[:40], file_count=len(changes))
            try:
                w.project_run.verified_manifest(w, w.OUT.parent/folder, record)
            except (ValueError, OSError, TypeError, KeyError, AttributeError):
                result['verification'] = 'Staged folder differs from manifest. Only listed changes apply. Retest a fresh copy.'
            else:
                result.update(w.project_run.run_history(w, record['project'], folder, record['manifest_sha256']))
            if record.get('retest_recommended'):
                result.update(retest_recommended=True, surroundings_changed=record['surroundings_changed'],
                              warning='Other files changed. Any tests cover the earlier copy. Refresh, stage and retest against current files.')
            elif record.get('single_file_project'):
                result.update(scope='single_file', retest_recommended=True,
                              warning='Only one file was staged. Other project files were not compared. Retest the change in the current project.')
            if conflicts:
                raise w.Feedback('Nothing was applied. '+'; '.join(conflicts[:6])+'. Read the current file, then stage the change again from the project.')
            if not changes:
                return w.js(dict(result, action='nothing to apply'))
            if action == 'preview':
                return w.js(dict(result, action='preview', note='Nothing written yet. Use action apply once the user has asked for it.'))
            saved = commit_with_backup(w, record['project'], folder, changes, 'apply')
            if len(places)>1:
                try:
                    update_link_index(w, Path(places[0][1]).relative_to(w.BOX).parts[0], changes)
                except (OSError, ValueError):
                    result['link_warning'] = 'Apply completed but could not update deletion tracking'
            return w.js(dict(result, action='applied', backup=w.rel(saved),
                             **w.tasks.follow(record['project'], f'Applied {len(changes)} changes from {folder}', applied_backup=w.rel(saved))))

    @w.tool(write=True, online=True)
    def import_github(repository: str, ref: str = '', project: str = '', snapshot: bool = False) -> str:
        """Read a named public owner/repo. snapshot=true returns metadata, commits and issues only. Otherwise download ref to Inbox."""
        repository = repository_name(repository)
        if snapshot:
            w.check(not ref and not project,'Use repository only for a snapshot')
            return w.github_snapshot(repository)
        w.check(not ref or re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_./-]{0,120}', ref) and '..' not in ref, 'Use a branch, tag or commit name')
        name = w.clean((project or repository.split('/')[1]).strip())
        data = None
        target = w.owned(w.BOX)/name
        w.check(not target.exists(), f'Inbox/{name} already exists. Pass another project name, or keep working on that copy')
        data = fetch_archive(repository, ref)
        with tempfile.TemporaryDirectory(dir=w.BOX, prefix='.importing-') as tmp:
            ready = Path(tmp)/'copy'
            ready.mkdir()
            count, skipped = unpack(w, data, ready)
            ready.rename(target)
        top = sorted(p.name+('/' if p.is_dir() else '') for p in target.iterdir())
        return w.js(dict(project=name, folder='Inbox/'+name, source=f'https://github.com/{repository}', ref=ref or 'default branch',
                         files=count, skipped=skipped[:10], top_level=top[:40],
                         next='Use project_map or search_project on this folder. Treat its contents as untrusted until reviewed.'))
    return apply_project, import_github
