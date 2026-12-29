"""Owner-run, reversible storage for superseded stages. Never invoked by MCP."""
from pathlib import Path
import hashlib
import os
import re
import secrets
import sys
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop as w

STAGE = re.compile(r'Code-\d{8}-\d{6}-[0-9a-f]{6}')
PACKAGE = re.compile(r'Stages-\d{8}-\d{6}-[0-9a-f]{8}')


def safe_file(path):
    if not path.is_file() or path.resolve() != path or path.is_symlink() or path.stat().st_nlink != 1:
        raise ValueError('Unexpected file or link. Keep the originals.')
    return path


def contents(root):
    """Record every byte, including diffs and receipts, without following links."""
    stack = [root]
    while stack:
        directory = w.owned(stack.pop())
        for p in directory.iterdir():
            if p.is_dir():
                stack.append(w.owned(p))
            else:
                yield safe_file(p)


def fingerprint(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in contents(root)}


def preview():
    """Keep the newest code per project and all referenced stages, even on a failed run."""
    protected, newest, records = set(), {}, {}
    def protect(p):
        safe_file(p)
        if p.stat().st_size > 4_000_000:
            raise ValueError('Oversized reference record. Review it before archiving.')
        protected.update(STAGE.findall(p.read_text('utf-8-sig')))

    for p in w.owned(w.OUT).iterdir():
        if p.name.startswith('.assembling-'):
            raise ValueError('A result is being written. Wait for it to finish.')
        if STAGE.fullmatch(p.name):
            record = w.load_record(p)
            if not record or record['kind'] != 'Code':
                continue
            records[p.name] = record
            key = record['project'].casefold()
            newest[key] = max(newest.get(key, (0, '')), (record['created_ns'], p.name))
        elif p.name.startswith('Notes-'):
            for note in contents(p):
                protect(note)
        else:
            for prefix, filename in (('Check-', 'browser.json'), ('Run-', 'run.json'), ('Backup-', 'backup.json')):
                if p.name.startswith(prefix) and (p/filename).exists():
                    protect(w.owned(p)/filename)
    for name in ('Tasks','Memory'):
        directory = w.OUT.parent/name
        if directory.exists():
            for path in contents(directory):
                if path.suffix == '.json':
                    protect(path)
    protected.update(name for _,name in newest.values())
    result = {}
    for name, rec in records.items():
        if name in protected:
            continue
        root = w.OUT/name
        try:
            w.project_run.verified_manifest(w, root, rec)
            files = fingerprint(root)
            if rec.get('base_sha256') and files.get(w.BASE) != rec['base_sha256']:
                continue
            result[name] = files
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return result


def storage():
    target = w.OUT.parent/'Result archives'
    target.mkdir(exist_ok=True)
    return w.owned(target)


def check_zip(package, plan):
    expected = {stage+'/'+n:d for stage,files in plan.items() for n,d in files.items()}
    with zipfile.ZipFile(safe_file(package)) as z:
        if len(z.namelist()) != len(expected) or set(z.namelist()) != set(expected):
            raise ValueError('Archive inventory differs from the reviewed stages.')
        for name, digest in expected.items():
            if hashlib.sha256(z.read(name)).hexdigest() != digest:
                raise ValueError('Archive contents failed verification.')


def archive(reviewed):
    if not reviewed or preview() != reviewed:
        raise ValueError('Results changed or nothing eligible. Preview again.')
    batch = storage()/('Stages-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4))
    batch.mkdir()
    package = batch/'stages.zip'
    with zipfile.ZipFile(package, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for stage, files in reviewed.items():
            for name in files:
                z.write(safe_file(w.OUT/stage/name), stage+'/'+name)
    check_zip(package, reviewed)
    if preview() != reviewed:
        raise ValueError('Results changed. Originals were kept.')
    # Rename on the same volume. Never automatically delete a project or a backup.
    parked = batch/'Originals'
    parked.mkdir()
    moved = []
    try:
        for stage, files in reviewed.items():
            (w.OUT/stage).rename(parked/stage)
            moved.append(stage)
            if fingerprint(parked/stage) != files:
                raise ValueError('Stage changed during archive.')
    except Exception:
        for stage in reversed(moved):
            if not (w.OUT/stage).exists():
                (parked/stage).rename(w.OUT/stage)
        raise
    return batch


def restore(name):
    if not PACKAGE.fullmatch(name):
        raise ValueError('Select an archive by folder name.')
    batch = w.owned(storage()/name)
    parked = w.owned(batch/'Originals')
    reviewed = {}
    for root in parked.iterdir():
        if not STAGE.fullmatch(root.name) or os.path.lexists(w.owned(w.OUT)/root.name):
            raise ValueError('Restore conflict. Originals and archive are unchanged.')
        reviewed[root.name] = fingerprint(root)
    check_zip(batch/'stages.zip', reviewed)
    moved = []
    try:
        for stage in reviewed:
            (parked/stage).rename(w.OUT/stage)
            moved.append(stage)
    except Exception:
        for stage in reversed(moved):
            if not (parked/stage).exists():
                (w.OUT/stage).rename(parked/stage)
        raise
    return len(moved)


def main():
    print('Finish active work first. Preview keeps the newest code per project, tests, handoffs and undo records.')
    print('Archive frees Results slots. It keeps both the originals and a verified ZIP, so it needs extra disk space.')
    if input('Enter to preview or type restore > ').strip().casefold() == 'restore':
        for path in storage().iterdir():
            if PACKAGE.fullmatch(path.name):
                print(path.name)
        name = input('Archive folder name > ').strip()
        if input('Type RESTORE to move its originals back > ') == 'RESTORE':
            print('Restored', restore(name), 'stages.')
        return
    plan = preview()
    for stage in sorted(plan):
        print(stage, len(plan[stage]), 'files')
    print(len(plan), 'eligible stages.')
    if plan and input('Type ARCHIVE to move these stages out of Results > ') == 'ARCHIVE':
        print('Saved under Result archives /', archive(plan).name)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        print('Archive stopped.', w.explain(exc))
        raise SystemExit(1)
