"""Shared project text and discovery rules. Never use an ignore rule as a privacy boundary."""
import codecs
import fnmatch
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time

GENERATED = {'build', 'dist', 'target', 'out', 'vendor', 'coverage'}
DOT_NAMES = {'.gitignore', '.github'}


def lines(text, keepends=False):
    """Python physical lines. Preserve form feeds, NEL and Unicode separators within a line."""
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if not text:
        return []
    parts = text.split('\n')
    if keepends:
        return [p+'\n' for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
    return parts[:-1] if not parts[-1] else parts


def decode(data):
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        endian = 'utf-16-le' if data.startswith(codecs.BOM_UTF16_LE) else 'utf-16-be'
        text, encoding = data[2:].decode(endian), endian
    else:
        try:
            text = data.decode('utf-8-sig')
            encoding = 'utf-8-sig' if data.startswith(codecs.BOM_UTF8) else 'utf-8'
        except UnicodeDecodeError:
            text, encoding = data.decode('cp1252'), 'cp1252'
    if '\0' in text:
        raise ValueError('Binary or text without a supported encoding marker')
    return text, encoding


def normalized(data):
    return decode(data)[0].replace('\r\n', '\n').replace('\r', '\n')


def encoded(text, before=None, name=''):
    """Preserve original bytes, including mixed endings, whenever text is unchanged."""
    old, encoding = decode(before) if before is not None else ('', 'utf-8')
    if before is not None and normalized(before) == text.replace('\r\n', '\n').replace('\r', '\n'):
        return before
    if old.count('\r\n') > old.count('\n')/2 or (not old and name.lower().endswith(('.cmd', '.bat'))):
        text = text.replace('\r\n', '\n').replace('\n', '\r\n')
    elif old and '\r' in old and '\n' not in old:
        text = text.replace('\r\n', '\n').replace('\n','\r')
    bom = {'utf-16-le': codecs.BOM_UTF16_LE, 'utf-16-be': codecs.BOM_UTF16_BE}.get(encoding, b'')
    try:
        return bom+text.encode(encoding)
    except UnicodeEncodeError as exc:
        raise ValueError(f'{name} cannot represent this edit in {encoding}. Convert the file to UTF-8 first') from exc


def ignore_rules(directory):
    source = directory/'.gitignore'
    try:
        if not (source.is_file() and source.resolve() == source and source.stat().st_nlink == 1
                and source.stat().st_size <= 128000):
            return None
        lines = source.read_text('utf-8-sig').splitlines()
    except (OSError, ValueError):
        return None
    try:
        from pathspec import GitIgnoreSpec
        return GitIgnoreSpec.from_lines(lines).match_file
    except (ImportError, ValueError):
        # A portable checkout may lack pathspec. Recognize common folder globs.
        def match(path):
            ignore = False
            for line in lines:
                pattern = line.strip()
                if not pattern or pattern.startswith('#'):
                    continue
                glob = pattern.lstrip('!').rstrip('/')
                rel = path.rstrip('/')
                if fnmatch.fnmatchcase(rel if '/' in glob else rel.split('/')[-1], glob.lstrip('/')):
                    ignore = not pattern.startswith('!')
            return ignore
        return match


def generated_skip(directory, rules, source_extensions, bare_names):
    """Only auto-skip ambiguous directory names. Explicitly mapping that directory bypasses this."""
    if directory.name.lower() not in GENERATED or not directory.is_dir():
        return ''
    for parent, matches in reversed(rules):
        if matches and matches(directory.relative_to(parent).as_posix()+'/'):
            return 'listed in .gitignore'
    # Don't follow links or scan endlessly to classify a directory. If uncertain, show it.
    pending = [directory]
    budget = 6000
    while pending:
        for p in pending.pop().iterdir():
            budget -= 1
            if budget < 0:
                return ''
            if p.is_symlink() or p.is_junction():
                continue
            if p.is_dir():
                if not p.name.startswith('.') and p.name.lower() not in ('node_modules','venv','__pycache__','site-packages'):
                    pending.append(p)
            elif p.suffix.lower() in source_extensions or p.name.lower() in bare_names:
                return ''
    return 'no source detected'


def introduced_names(parsed, originals):
    """Optional Pyflakes diagnostics via the host's Ruff. No project config, plugins or execution."""
    ruff = Path(sys.executable).with_name('ruff.exe' if sys.platform=='win32' else 'ruff')
    if not ruff.is_file():
        return []
    deadline = time.monotonic()+3
    warnings = []

    def check(text):
        if not text:
            return []
        left = deadline-time.monotonic()
        if left <= 0:
            raise TimeoutError()
        proc = subprocess.run([str(ruff),'check','--isolated','--no-cache','--select','F821,F823',
                               '--output-format','json','--stdin-filename','source.py','-'],
                              input=text.encode(),capture_output=True,timeout=left,
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if proc.returncode not in (0,1):
            raise ValueError('Ruff check unavailable')
        return [(item['code'],item['message'],item['location']['row']) for item in json.loads(proc.stdout)
                if item.get('code') in ('F821','F823')]

    for path,(text,_) in parsed.items():
        name = path.as_posix()
        old = originals.get(name)
        if text==old or path.suffix.lower() not in ('.py','.pyw'):
            continue
        try:
            new = check(text)
            if not new:
                continue
            previous = Counter((code,message) for code,message,_ in check(old))
            for code,message,line in new:
                if previous[code,message]:
                    previous[code,message] -= 1
                    continue
                warnings.append(f'{name} line {line} {code} {message}')
                if len(warnings)>=8:
                    return warnings
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
            warnings.append('Optional Ruff name check incomplete. Run project tests.')
            break
    return warnings
