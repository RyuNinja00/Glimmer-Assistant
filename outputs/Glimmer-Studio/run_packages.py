"""Opt-in dependency isolation and reuse. Stored only in the installation's private work directory."""
import csv
import hashlib
import importlib.metadata
import os
from pathlib import Path
import shutil
import sys
import tempfile


def key(project):
    return hashlib.sha256(project.casefold().encode()).hexdigest()[:32]


def seed_pytest(folder):
    """Seed just the installed pure-Python pytest packages, offline. No site-packages path sharing."""
    site = folder/('Lib/site-packages' if os.name=='nt' else f'lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages')
    names = ['pytest','pluggy','iniconfig','packaging','pygments']
    if os.name=='nt':
        names.append('colorama')
    try:
        distributions = [importlib.metadata.distribution(name) for name in names]
    except importlib.metadata.PackageNotFoundError:
        return False
    for dist in distributions:
        copied = []
        record = None
        for item in dist.files or []:
            # Exclude generated launchers, caches and metadata for files outside the environment.
            if item.is_absolute() or '..' in item.parts or '__pycache__' in item.parts or item.suffix=='.pyc':
                continue
            if item.parts[0] not in names+['_pytest','py.py'] and not item.parts[0].endswith('.dist-info'):
                continue
            if item.name=='RECORD':
                # The original wheel RECORD may point to scripts outside site-packages.
                record = site/item
                continue
            src = Path(dist.locate_file(item))
            if src.is_file():
                dest = site/item
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,dest)
                copied.append((item.as_posix(),'',''))
        if record:
            with record.open('w',encoding='utf8',newline='') as stream:
                csv.writer(stream).writerows(copied+[(record.relative_to(site).as_posix(),'','')])
    return (site/'pytest/__init__.py').is_file()


def cache_path(work, project, root, node):
    """Only lockfile-backed root installs qualify. Separate projects, platforms and Node versions."""
    lock = root/'package-lock.json'
    package = root/'package.json'
    if not node or not lock.is_file() or not package.is_file() or (root/'npm-shrinkwrap.json').exists():
        return None
    binary = Path(node)
    digest = hashlib.sha256(f'{sys.platform}:{binary}:{binary.stat().st_mtime_ns}'.encode())
    for p in (package,lock):
        if p.resolve()!=p or p.stat().st_size>12_000_000:
            return None
        digest.update(hashlib.sha256(p.read_bytes()).digest())
    return work/'run-cache'/'modules'/key(project)/digest.hexdigest()[:32]


def copy_modules(source, dest):
    """A real copy, never a writable link to cached packages. Skip workspace installs with links."""
    total = count = 0
    if not source.is_dir() or source.resolve()!=source:
        raise ValueError('Unavailable dependency directory')
    pending = [(source,dest)]
    while pending:
        folder, target = pending.pop()
        target.mkdir()
        for path in folder.iterdir():
            count += 1
            if count>50000 or path.is_symlink() or path.is_junction():
                raise ValueError('Large or linked install')
            if path.is_dir():
                pending.append((path,target/path.name))
            elif path.is_file() and path.stat().st_nlink==1:
                total += path.stat().st_size
                if total>300_000_000:
                    raise ValueError('Large install')
                shutil.copy2(path,target/path.name)
            else:
                raise ValueError('Unusual dependency file')


def modules(work, project, root, node, *, save=False):
    """Publish a complete tree in one rename. A cache failure cannot turn a command into a pass."""
    try:
        cache = cache_path(work,project,root,node)
        if cache is None:
            return None
        source, dest = cache, root/'node_modules'
        if save:
            source, dest = dest, source
        if dest.exists() or not source.is_dir():
            return None
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.parent.resolve()!=dest.parent:
            return 'Skipped linked cache path'
        with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.modules-',ignore_cleanup_errors=True) as tmp:
            tree = Path(tmp)/'tree'
            copy_modules(source,tree)
            tree.rename(dest)
        return 'Saved dependencies for this project and lockfile' if save else 'Reused dependencies for this project and lockfile'
    except (OSError, ValueError):
        return 'Dependency cache unavailable. Run npm ci for a clean install.'
