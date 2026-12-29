"""Local learning from tool outcomes. Nothing here trains the model or reads a conversation.

Stored in a private Learning folder beside Inbox: which calls failed, what made them work, commands
that passed, and short recipes from finished tasks. Hints are returned inside tool results, so the
start of the chat never changes and prompt caching keeps working. A hint that does not help is retired.
"""
import ast
from collections import deque
from contextlib import contextmanager
import json
import re
import sqlite3
import threading
import time
from pathlib import Path

D = Path(__file__).resolve().parent
SETTINGS = D/'Learning settings.json'
LOCK = threading.RLock()
KEEP_CALLS = 20000
w = None
_recent = deque(maxlen=60)
_shown = {}
_ready = {}
ALIAS_TARGETS = {'calculate': {'expression'}, 'check_fit': {'part_mm', 'space_mm'},
                 'summarize_csv': {'file'}, 'read_file': {'file', 'files'}, 'project_map': {'folder'}}

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, ts REAL, tool TEXT, ok INTEGER, sig TEXT, ms INTEGER, repaired INTEGER);
CREATE INDEX IF NOT EXISTS calls_ts ON calls(ts);
CREATE TABLE IF NOT EXISTS fixes(tool TEXT, sig TEXT, hint TEXT, wins INTEGER DEFAULT 0, helped INTEGER DEFAULT 0, failed INTEGER DEFAULT 0,
  ts REAL, PRIMARY KEY(tool, sig, hint));
CREATE TABLE IF NOT EXISTS commands(project TEXT, plan TEXT, passes INTEGER DEFAULT 0, fails INTEGER DEFAULT 0, ts REAL, PRIMARY KEY(project, plan));
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, project TEXT, folder TEXT, sig TEXT, error TEXT, passed INTEGER, plan TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS repairs(id INTEGER PRIMARY KEY, project TEXT, sig TEXT, error TEXT, kind TEXT, change TEXT, seen INTEGER DEFAULT 1,
  helped INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, ts REAL, UNIQUE(project, sig, change));
CREATE TABLE IF NOT EXISTS recipes(id INTEGER PRIMARY KEY, project TEXT, goal TEXT, steps TEXT, plan TEXT, lesson TEXT, verified INTEGER,
  undone INTEGER DEFAULT 0, ts REAL, backups TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS aliases(tool TEXT, alias TEXT, target TEXT, examples INTEGER DEFAULT 0, used INTEGER DEFAULT 0,
  failed INTEGER DEFAULT 0, ts REAL, PRIMARY KEY(tool, alias, target));
"""


def enabled():
    try:
        return json.loads(SETTINGS.read_bytes()).get('enabled', 'on') == 'on' if SETTINGS.is_file() else True
    except (OSError, ValueError, AttributeError):
        return False


def location():
    return w.OUT.parent/'Learning'/'experience.sqlite3'


@contextmanager
def database():
    path = location()
    if path.parent.exists() or path.parent.is_symlink():
        w.owned(path.parent)
    path.parent.mkdir(exist_ok=True)
    w.check(not path.is_symlink(), 'The learning file is a link')
    db = sqlite3.connect(path, timeout=3)
    try:
        # Reuse the empty rollback journal across calls. Avoid a create/delete cycle for
        # every tool result without buffering calls or reducing SQLite's sync setting.
        db.execute('PRAGMA journal_mode=TRUNCATE')
        # A restore can replace a nonempty database under a running helper.
        # A path alone cannot establish that this schema was migrated.
        info = path.stat()
        identity = (info.st_dev, info.st_ino)
        version = db.execute('PRAGMA schema_version').fetchone()[0]
        if _ready.get(str(path)) != (identity, version) or not info.st_size:
            # executescript commits any preceding transaction. Start inside
            # the script so creation and additive migrations share one sync
            # and roll back together. Publish readiness only after commit.
            with db:
                db.executescript('BEGIN IMMEDIATE;\n' + SCHEMA)
                for table in ('runs', 'repairs'):
                    if 'evidence' not in {r[1] for r in db.execute(f'PRAGMA table_info({table})')}:
                        db.execute(f"ALTER TABLE {table} ADD COLUMN evidence TEXT DEFAULT '{{}}'")
                if 'backups' not in {r[1] for r in db.execute('PRAGMA table_info(recipes)')}:
                    db.execute("ALTER TABLE recipes ADD COLUMN backups TEXT DEFAULT '[]'")
                version = db.execute('PRAGMA schema_version').fetchone()[0]
            _ready[str(path)] = (identity, version)
        with db:
            yield db
    finally:
        db.close()


def safe(default=None):
    """Learning is a bonus. A damaged file or a bug here must never break real work."""
    def wrap(fn):
        def run(*args, **kwargs):
            if w is None or not enabled():
                return default() if callable(default) else default
            try:
                with LOCK:
                    return fn(*args, **kwargs)
            except sqlite3.DatabaseError as exc:
                if 'not a database' in str(exc) or 'malformed' in str(exc):
                    # Keep the damaged file for the owner and start a new one, or learning would stay off.
                    try:
                        path = location()
                        path.replace(path.with_name(f'damaged-{int(time.time())}.sqlite3'))
                        _ready.pop(str(path), None)
                    except OSError:
                        pass
                return default() if callable(default) else default
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
                return default() if callable(default) else default
        run.__name__, run.__doc__ = fn.__name__, fn.__doc__
        return run
    return wrap


def signature(text):
    """The kind of problem, without names, numbers or quoted values."""
    text = str(text).split('\n')[0] if 'syntax error' not in str(text).casefold() else str(text)
    text = re.sub(r"""(["'`]).{1,200}?\1""", '*', text)
    text = re.sub(r'(?:[\w.-]+[/\\])+[\w.-]*|\b[\w-]+\.[A-Za-z]\w{0,5}\b', '*', text)
    text = re.sub(r'\d+(?:\.\d+)?', '#', text)
    return re.sub(r'\s+', ' ', text).strip().casefold()[:160]


def _kind(value):
    return {str: 'text', bool: 'true/false', int: 'number', float: 'number', list: 'a list', dict: 'an object'}.get(type(value), 'null')


def lesson_from(before, after):
    """Describe how the shape of a working call differs from the failed one. Values stay private."""
    notes = []
    for key in sorted(after.keys()-before.keys()):
        value = after[key]
        if value in ('', None, [], {}):
            continue
        plain = type(value) is bool
        notes.append(f'add {key}'+(f'={value}' if plain else f' ({_kind(value)})'))
    for key in sorted(before.keys()-after.keys()):
        if before[key] not in ('', None, [], {}):
            notes.append(f'leave out {key}')
    for key in sorted(before.keys() & after.keys()):
        old, new = before[key], after[key]
        if old == new:
            continue
        if type(old) is not type(new) and {type(old), type(new)} != {int, float}:
            notes.append(f'pass {key} as {_kind(new)}')
        elif isinstance(old, str) and key in ('folder', 'file', 'source'):
            for start in ('Inbox/', 'Results/'):
                if new.startswith(start) and not old.startswith(start):
                    notes.append(f'start {key} with {start}')
        elif isinstance(old, list) and old and new and isinstance(old[0], dict) and isinstance(new[0], dict):
            keys = [set().union(*(x.keys() for x in v if isinstance(x, dict))) for v in (old, new)]
            if keys[0] != keys[1]:
                notes.append(f'use {", ".join(sorted(keys[1]))} in each {key.rstrip("s")}')
    return '; '.join(notes[:4])[:240]


def _target(args):
    for key in ('folder', 'file', 'project', 'repository'):
        value = args.get(key)
        if isinstance(value, str) and value:
            return value.replace('\\', '/').rstrip('/').rpartition('/')[2].casefold()
    return ''


def learn_alias(db, tool, before, after, now):
    """A corrected call must only rename one key. Never persist argument values."""
    if tool not in ALIAS_TARGETS or len(before.keys()-after.keys()) != 1 or len(after.keys()-before.keys()) != 1:
        return
    old, new = next(iter(before.keys()-after.keys())), next(iter(after.keys()-before.keys()))
    fields = w.server._tool_manager.get_tool(tool).parameters['properties']
    if new not in ALIAS_TARGETS[tool] or old in fields or not re.fullmatch('[a-zA-Z][a-zA-Z_]{1,31}', old):
        return
    if before[old] != after[new] or not before[old] or any(before[k] != after[k] for k in before.keys() & after.keys()):
        return
    db.execute('INSERT INTO aliases(tool,alias,target,examples,ts) VALUES(?,?,?,1,?) '
               'ON CONFLICT DO UPDATE SET examples=examples+1, ts=excluded.ts', (tool, old, new, now))


@safe()
def alias_for(tool, args, fields):
    """Existing names and built-in repairs always win. Conflicting examples stay manual."""
    if tool not in ALIAS_TARGETS or not isinstance(args, dict) or len(args.keys()-fields.keys()) != 1:
        return
    unknown = next(iter(args.keys()-fields.keys()))
    with database() as db:
        rows = db.execute('SELECT target,examples,failed FROM aliases WHERE tool=? AND alias=?', (tool, unknown)).fetchall()
    if len(rows) != 1:
        return
    target, examples, failures = rows[0]
    if (target not in ALIAS_TARGETS[tool] or target not in fields or target in args or examples < 2 or failures >= 2
            or (tool == 'read_file' and ('file' in args or 'files' in args))):
        return
    return unknown, target


@safe()
def alias_result(tool, alias, ok):
    column = 'used' if ok else 'failed'
    with database() as db:
        db.execute(f'UPDATE aliases SET {column}={column}+1 WHERE tool=? AND alias=? AND target=?', (tool, *alias))


@safe('')
def failed(tool, args, message, ms=0, repaired=0):
    """Log a failure. Returns text to add to the error, or nothing."""
    sig = signature(w.redact(message))
    now = time.time()
    frozen = json.dumps(args, sort_keys=True, default=str)
    same = sum(1 for r in _recent if r['tool'] == tool and r['sig'] == sig and r['frozen'] == frozen and not r['ok'] and now-r['ts'] < 1800)
    notes = []
    with database() as db:
        db.execute('INSERT INTO calls(ts,tool,ok,sig,ms,repaired) VALUES(?,?,0,?,?,?)', (now, tool, sig, ms, repaired))
        if db.execute('SELECT last_insert_rowid()').fetchone()[0] % 500 == 0:
            db.execute('DELETE FROM calls WHERE id<=(SELECT MAX(id) FROM calls)-?', (KEEP_CALLS,))
        # A hint shown for this very problem did not prevent it from happening again.
        earlier = _shown.pop(tool, None)
        if earlier and earlier[0] == sig:
            db.execute('UPDATE fixes SET failed=failed+1 WHERE tool=? AND sig=? AND hint=?', (tool, sig, earlier[1]))
        row = db.execute('SELECT hint FROM fixes WHERE tool=? AND sig=? AND failed<=helped+1 ORDER BY helped-failed DESC, wins DESC, ts DESC LIMIT 1',
                         (tool, sig)).fetchone()
        if row:
            notes.append('This worked before: '+row[0]+'.')
            _shown[tool] = (sig, row[0])
    if same:
        notes.insert(0, f'You already made this exact call {same} time{"s" if same > 1 else ""} with the same result. Change it or take another approach.')
    _recent.append(dict(tool=tool, args=args, frozen=frozen, sig=sig, ok=False, ts=now))
    return ' '.join(notes)


@safe()
def succeeded(tool, args, ms=0, repaired=0):
    now = time.time()
    with database() as db:
        cursor = db.execute('INSERT INTO calls(ts,tool,ok,sig,ms,repaired) VALUES(?,?,1,?,?,?)', (now, tool, '', ms, repaired))
        if cursor.lastrowid % 500 == 0:
            db.execute('DELETE FROM calls WHERE id<=?', (cursor.lastrowid-KEEP_CALLS,))
        previous = next((r for r in reversed(_recent) if r['tool'] == tool), None)
        if previous and not previous['ok'] and now-previous['ts'] < 900:
            if not repaired:
                learn_alias(db, tool, previous['args'], args, now)
            shown = _shown.pop(tool, None)
            targets = _target(previous['args']), _target(args)
            related = targets[0] == targets[1] or not all(targets)
            hint = lesson_from(previous['args'], args) if related else ''
            if shown and shown[0] == previous['sig'] and shown[1] == hint:
                db.execute('UPDATE fixes SET helped=helped+1 WHERE tool=? AND sig=? AND hint=?', (tool, *shown))
            if hint:
                db.execute('INSERT INTO fixes(tool,sig,hint,wins,ts) VALUES(?,?,?,1,?) ON CONFLICT DO UPDATE SET wins=wins+1, ts=excluded.ts',
                           (tool, previous['sig'], w.redact(hint), now))
    _recent.append(dict(tool=tool, args={}, frozen='', sig='', ok=True, ts=now))


ERROR_LINE = re.compile(r'^(?:E\s+)?((?:[\w.]*(?:Error|Exception|Warning)|error(?:\[\w+\])?|fatal|npm (?:ERR!|error)|panic)\b.*)$', re.M)


def problem_in(output):
    """The most useful error line of a failed run, or nothing when it is too vague to learn from."""
    found = [m.strip() for m in ERROR_LINE.findall(output) if m.strip()]
    line = next((x for x in reversed(found) if not re.match(r'npm (?:ERR!|error)', x)), found[-1] if found else '')
    return line[:300]


def _specific(error):
    # "AssertionError: 3 != 12" says a test failed, not what kind of mistake caused it.
    return bool(error) and not re.match(r'(?:AssertionError|AssertionError \[ERR_ASSERTION\]|Error|Exception)\b', error)


def _error_key(error):
    # Unlike a tool error, the quoted name matters here: which module, attribute or key.
    return re.sub(r'\s+', ' ', re.sub(r'\d+', '#', error)).casefold()[:200]


def fingerprint(files):
    # Hash normalized text, including file names, so CRLF and LF copies agree.
    return w.digest(json.dumps([(n, w.digest(files[n].encode())) for n in sorted(files)]).encode())


@safe('')
def snapshot(folder):
    """Identify the project text before execution. No new source snapshot is saved."""
    return fingerprint(w.bundle(folder)[0])


def _test_files(files):
    return {n: text for n, text in files.items() if w.project_run.TEST_FILE.search(n)}


def _one_edit(name, before, after):
    """A short unique line replacement suitable for review with the existing edit tool."""
    old, new = w.pf.lines(before, True), w.pf.lines(after, True)
    start = 0
    while start < min(len(old), len(new)) and old[start] == new[start]:
        start += 1
    while len(old) > start and len(new) > start and old[-1] == new[-1]:
        old.pop()
        new.pop()
    left, right = ''.join(old[start:]), ''.join(new[start:])
    if (not left.strip() or not right.strip() or len(left)+len(right) > 500 or before.count(left) != 1
            or before.replace(left, right) != after or w.HIDDEN in left+right):
        return
    for value in (left, right):
        if w.redact(value) != value or re.search(r'(?i)https?://|PRIVATE KEY|authorization:|bearer\s+', value):
            return
    return dict(file=name, old=left, new=right)


def _working_files(files):
    # A README can be a contract too. Never treat its change as proof: require the
    # same failing test and command before surfacing a non-exact suggestion.
    return fingerprint({n:t for n,t in files.items() if Path(n).name.casefold() not in
                        ('readme','readme.txt','readme.md','readme.rst')})


def _function_scope(files, edit):
    # An unrelated implementation may move. Keep the failing function, tests and
    # non-code requirements fixed. This weaker match can only produce advice.
    name = edit['file']
    text = files.get(name, '')
    if not name.endswith('.py') or text.count(edit['old']) != 1:
        return None
    try:
        tree = ast.parse(text)
    except (ValueError, SyntaxError, RecursionError):
        return None
    start = text.index(edit['old'])
    first = text.count('\n', 0, start)+1
    last = first + edit['old'].rstrip('\n').count('\n')
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and node.lineno <= first <= last <= node.end_lineno]
    if not functions:
        return None
    fn = max(functions, key=lambda n:n.lineno)
    requirements = {n:t for n,t in files.items() if Path(n).suffix.lower() != '.py'
                    or w.project_run.TEST_FILE.search(n) or Path(n).name in ('setup.py','conftest.py')}
    return dict(function=fn.name, body=w.digest(ast.dump(fn).encode()), contract=fingerprint(requirements))


def _advice(db, project, folder, sig, plan):
    if not sig.startswith('test:') or not plan or not reusable(plan):
        return None
    matches = {}
    files = None
    for ident, raw, failure in db.execute(
            "SELECT id,evidence,error FROM repairs WHERE project=? AND sig=? AND kind='code' "
            "AND failed<=helped+1 ORDER BY ts DESC LIMIT 32", (project,sig)):
        info = json.loads(raw)
        scope = info.get('function_scope')
        if not scope or info.get('commands') != plan:
            continue
        if files is None:
            files = w.bundle(folder)[0]
        edit = info['edits'][0]
        if _function_scope(files,edit) != scope:
            continue
        if w.digest(files[edit['file']].encode()) != info['target_sha']:
            continue
        matches[json.dumps(edit,sort_keys=True)] = dict(id=f'repair:{ident}',failure=failure,
            file=edit['file'],function=scope['function'],retest_required=True,
            lesson=w.redact('Earlier passing revision changed '+edit['old'].strip()+' to '+edit['new'].strip())[:500],
            note='Other code changed. This is a clue only. Check dependencies and requirements and retest.')
    if len(matches)==1:
        return next(iter(matches.values()))


def _repair(parent, folder, previous, current, plan):
    """Tie a fix to a direct revision, unchanged tests and a passing repeat of the same checks."""
    if not folder.startswith('Results/') or not previous.get('snapshot') or not current['snapshot']:
        return
    record = w.load_record(w.OUT.parent/folder)
    if not record or record.get('source') != parent:
        return
    if (not previous.get('failed_test') or previous['checks'] != current['checks']
            or not current['active'] or current['proof'] is False):
        return
    old, new = w.bundle(parent)[0], w.bundle(folder)[0]
    if (old.keys() != new.keys() or fingerprint(old) != previous['snapshot']
            or fingerprint(new) != current['snapshot']):
        return
    tests = _test_files(old)
    if not tests or tests != _test_files(new):
        return
    changed = [n for n in old if old[n] != new[n]]
    if len(changed) != 1:
        return
    name = changed[0]
    edit = _one_edit(name, old[name], new[name])
    if not edit or len(json.dumps(plan)) > 600 or any(re.search(r'\s-(?:c|e)\s', c) for c in plan):
        return
    return dict(edits=[edit], commands=plan, project_sha=previous['snapshot'],
                working_sha=_working_files(old), target_sha=w.digest(old[name].encode()),
                fixed_folder=folder, proof=current['proof'], function_scope=_function_scope(old, edit))


def _candidate(db, project, files=None, folder='', sig='', plan=None):
    rows = db.execute("SELECT id,sig,error,evidence,seen FROM repairs WHERE project=? AND kind='code' "
                      "AND evidence!='{}' AND failed<=helped+1 AND (?='' OR sig=?) "
                      "ORDER BY helped-failed DESC, seen DESC, ts DESC, id DESC", (project, sig, sig))
    # Rank only after checking the written contract. Even an old row can conflict.
    current = best = working = None
    for ident, _, failure, raw, seen in rows:
        if current is None:
            if files is None:
                files = w.bundle(folder)[0]
            current = fingerprint(files)
        info = json.loads(raw)
        if not reusable(info['commands']):
            continue
        match = 'exact_project'
        if info.get('project_sha') != current:
            if not sig or not sig.startswith('test:') or plan != info['commands']:
                continue
            edit = info['edits'][0]
            target = files.get(edit['file'])
            if target is None or w.digest(target.encode()) != info.get('target_sha'):
                continue
            if working is None:
                working = _working_files(files)
            if info.get('working_sha') != working:
                continue
            match = 'same_failure_after_readme_change'
        if best and info['edits'] != best['edits']:
            return
        if not best:
            best = dict(id=f'repair:{ident}', failure=failure, edits=info['edits'], commands=info['commands'],
                        passing_runs=seen, tests_caught_bug=info['proof'],
                        match=match, retest_required=True,
                        note=('Past fix for matching project text. ' if match=='exact_project' else
                              'README changed. Recheck its requirements before using this older fix. ')+
                             'Check the current goal, read the target and retest. No edit applied.')
    return best


@safe()
def candidate(project, files=None, folder=''):
    """Suggest one project-local repair, even before repeating the failed run."""
    with database() as db:
        return _candidate(db, project.casefold(), files, folder)


def reusable(plan):
    """A masked or formerly unmasked private command cannot be replayed as a check."""
    return bool(plan) and all(w.HIDDEN not in c and w.project_run.public_command(w, c) == c for c in plan)


def _setup(before, plan):
    if not before or len(plan) <= len(before) or plan[-len(before):] != before:
        return ''
    extra = plan[:-len(before)]
    return 'run '+', '.join(extra)+' first'


@safe(dict)
def ran(project, folder, plan, output, passed, tests=(), snapshot='', proof=None):
    """Learn from a completed run. A different failure never counts as recovery."""
    key, now = project.casefold(), time.time()
    error = '' if passed else w.redact(problem_in(output))
    failure = next((t['failure'] for t in tests if t.get('failure')), '')
    if failure and not passed:
        error = w.redact(failure+' | '+error)[:260]
        sig = 'test:'+w.redact(failure).casefold()
    else:
        sig = _error_key(error) if _specific(error) else ''
    if not reusable(plan):
        plan = []
    plan_text = json.dumps(plan)
    active = bool(tests) and all(t['passed'] > 0 and not t['failed'] for t in tests)
    evidence = dict(snapshot=snapshot, checks=[[t['step'], t['runner'], t['total'], t['skipped']] for t in tests],
                    failed_test=any(t['failed'] for t in tests), active=active, proof=proof)
    answer = {}
    with database() as db:
        last = db.execute('SELECT folder,sig,error,passed,plan,evidence FROM runs WHERE project=? ORDER BY id DESC LIMIT 1', (key,)).fetchone()
        # A diagnostic on another plan is neither a fix nor evidence against it.
        # Keep setup learning tied to adjacent runs. Code repairs require the direct parent.
        parent_run = None
        if passed and plan and active and folder.startswith('Results/'):
            parent = (w.load_record(w.OUT.parent/folder) or {}).get('source')
            if parent:
                parent_run = db.execute('SELECT folder,sig,error,passed,plan,evidence FROM runs '
                                        'WHERE project=? AND folder=? AND plan=? ORDER BY id DESC LIMIT 1',
                                        (key, parent, plan_text)).fetchone()
        db.execute('INSERT INTO runs(project,folder,sig,error,passed,plan,ts,evidence) VALUES(?,?,?,?,?,?,?,?)',
                   (key, folder, sig, error, int(passed), plan_text, now, json.dumps(evidence)))
        db.execute('DELETE FROM runs WHERE project=? AND id NOT IN (SELECT id FROM runs WHERE project=? ORDER BY id DESC LIMIT 60)', (key, key))
        if plan:
            db.execute('INSERT INTO commands(project,plan,passes,fails,ts) VALUES(?,?,?,?,?) ON CONFLICT DO UPDATE SET passes=passes+excluded.passes, fails=fails+excluded.fails, ts=excluded.ts',
                       (key, plan_text, int(passed), int(not passed), now))
        hinted = _shown.pop('run:'+key, None)
        if passed and plan:
            change, kind, info = '', 'setup', {}
            if last and not last[3] and last[1] and folder == last[0]:
                before = json.loads(last[4])
                if reusable(before):
                    change = _setup(before, plan)
            if parent_run and not parent_run[3] and parent_run[1]:
                info = _repair(parent_run[0], folder, json.loads(parent_run[5]), evidence, plan) or {}
                if info:
                    last = parent_run
                    edit = info['edits'][0]
                    kind = 'code'
                    change = edit['file']+': - '+edit['old'].strip()+' | + '+edit['new'].strip()
            if change:
                db.execute('INSERT INTO repairs(project,sig,error,kind,change,ts,evidence) VALUES(?,?,?,?,?,?,?) '
                           'ON CONFLICT DO UPDATE SET seen=seen+1, ts=excluded.ts, evidence=excluded.evidence',
                           (key, last[1], last[2], kind, w.redact(change), now, json.dumps(info)))
                if hinted and hinted[0] == last[1]:
                    db.execute('UPDATE repairs SET helped=helped+1 WHERE id=? AND change=?', (hinted[1], change))
        if (hinted and not passed and sig == hinted[0] and last and last[4] == plan_text
                and snapshot and snapshot != json.loads(last[5]).get('snapshot')):
            db.execute('UPDATE repairs SET failed=failed+1 WHERE id=?', (hinted[1],))
        if sig:
            hit = _candidate(db, key, folder=folder, sig=sig, plan=plan)
            if hit:
                answer['repair_candidate'] = hit
                edit = hit['edits'][0]
                answer['seen_before'] = 'Earlier passing change to review: '+edit['file']+' | + '+edit['new'].strip()
                _shown['run:'+key] = (sig, int(hit['id'].split(':')[1]))
            elif (advice := _advice(db, key, folder, sig, plan)):
                answer['repair_advice'] = advice
                _shown['run:'+key] = (sig, int(advice['id'].split(':')[1]))
            else:
                rows = db.execute("SELECT id,change,project,kind FROM repairs WHERE sig=? AND failed<=helped+1 AND evidence='{}' "
                                  "AND (project=? OR kind='setup') ORDER BY project=? DESC, helped-failed DESC, seen DESC, ts DESC LIMIT 8",
                                  (sig, key, key)).fetchall()
                for ident, change, owner, kind in rows:
                    # Only generic dependency installs can transfer. Keep paths, URLs and project code local.
                    if owner != key and not re.fullmatch(r'run (?:pip|npm) install [\w.-]+ first', change):
                        continue
                    if kind == 'setup' and not reusable([change]):
                        continue
                    answer['seen_before'] = 'Earlier suggestion, verify before use: '+w.redact(change)[:500]
                    _shown['run:'+key] = (sig, ident)
                    break
    return answer


@safe(list)
def known_checks(project):
    """Rank proven tests first. A frequent version query should not crowd them out."""
    key = project.casefold()
    with database() as db:
        rows = db.execute('SELECT plan,passes,fails,COALESCE(ts,0) FROM commands WHERE project=? AND passes>0 AND passes>=fails/3 '
                          'ORDER BY ts DESC LIMIT 100', (key,)).fetchall()
        tested = {plan for plan, evidence in db.execute('SELECT plan,evidence FROM runs WHERE project=? AND passed=1', (key,))
                  if json.loads(evidence).get('active')}
    rows.sort(key=lambda r: (r[0] in tested, (r[1]+1)/(r[1]+r[2]+2), r[3]), reverse=True)
    plans = [json.loads(r[0]) for r in rows]
    return [p for p in plans if reusable(p) and not any(re.search(r'\s-(?:c|e)\s', c) for c in p)][:2]


STOP = set('the a an and or to of in on for with from by is it this that all my our into add make fix use using change project file files so then at as be'.split())


# Only use these as an extra signal when independent concepts agree.
_TASK_TERMS = {
    word: group for group in (
        'export exports exporting download downloads',
        'spreadsheet spreadsheets csv xlsx',
        'bill bills billing invoice invoices invoicing',
        'filter filtering filters subset',
        'sum sums totals total aggregate',
        'convert conversion transform',
        'validate validation verify verification',
        'prices price cost costs',
        'dimensions measurements sizes',
        'remove delete deleting removal',
    ) for word in group.split()
}


def _concepts(text):
    return {_TASK_TERMS[word] for word in re.findall(r'[^\W\d_]{3,}', text.casefold()) if word in _TASK_TERMS}


def _words(text):
    return {x[:7] for x in re.findall(r'[^\W\d_]{3,}', str(text).casefold()) if x not in STOP}


@safe()
def finished(project, goal, steps, lesson, started=None, backups=None, stage=None):
    """Only attach a run recorded during this plan. Legacy tasks lack a start time."""
    key = project.casefold()
    receipts = [r['backup'] for r in (backups or [])]
    reversed_result = any(r.get('undone') for r in (backups or []))
    lesson = ' '.join(str(lesson).split())[:300]
    if re.search(r'(?i)https?://|\bwww\.', lesson):
        lesson = ''
    with database() as db:
        last = db.execute('SELECT passed,plan,folder FROM runs WHERE project=? AND ts>=? ORDER BY id DESC LIMIT 1',
                          (key, started)).fetchone()
        # A later passing command on an older folder cannot certify the delivered stage.
        # A suite-only retry proves that suite. It cannot verify the whole
        # task while its receipt still names an incomplete extra command.
        if stage is not None and (not last or last[2] != stage.get('folder') or not stage.get('last_command_passed')
                                  or stage.get('verification') == 'suite_only'
                                  or stage.get('test_run_passed') is False or stage.get('browser_check_passed') is False):
            last = None
        plan = last[1] if last and last[0] and reusable(json.loads(last[1])) else '[]'
        db.execute('DELETE FROM recipes WHERE project=? AND goal=?', (key, goal))
        db.execute('INSERT INTO recipes(project,goal,steps,plan,lesson,verified,ts,backups,undone) VALUES(?,?,?,?,?,?,?,?,?)',
                   (key, goal, json.dumps(steps), plan, w.redact(lesson), int(bool(last and last[0])), time.time(),
                    json.dumps(receipts), int(reversed_result)))
        db.execute('DELETE FROM recipes WHERE id NOT IN (SELECT id FROM recipes ORDER BY id DESC LIMIT 400)')


@safe(list)
def similar(project, goal):
    """Up to two earlier finished tasks with a similar goal. Same project first."""
    want = _words(goal)
    concepts = _concepts(goal)
    if not want:
        return []
    key, found = project.casefold(), []
    with database() as db:
        for name, old, steps, plan, lesson, verified, ts in db.execute(
                'SELECT project,goal,steps,plan,lesson,verified,ts FROM recipes WHERE undone=0 ORDER BY id DESC'):
            parts = json.loads(steps)
            title = _words(old)
            details = _words(' '.join(parts)+' '+lesson)
            shared = len(want & (title | details))
            # Matching a distinctive procedure can matter more than one word in the title.
            weight = len(want & title) + .85*len((want & details)-title)
            score = weight/max(1, len(want | title)) + (.15 if name == key else 0) + (.05 if verified else 0)
            related = len(concepts & _concepts(old)) if len(concepts) >= 2 else 0
            # Keep literal similarity ahead of hints based on vocabulary alone.
            if related >= 2 and lesson:
                score = max(score, min(.45, .12 * related + .05))
                shared = max(2,shared)
            if shared >= 2 and score >= .25 or name == key and shared >= 1 and lesson and score >= .3:
                item = dict(goal=old[:200], steps=parts[:8], ended='commands passed' if verified else 'no passing run recorded')
                item['scope'] = ('Earlier task here. Recheck current requirements.' if name == key else
                                 'Different project. Reuse the method only, not its values or paths.')
                if lesson:
                    item['lesson'] = lesson
                if name == key and reusable(json.loads(plan)):
                    item['checks'] = json.loads(plan)
                found.append((score, ts, item))
    return [x[2] for x in sorted(found, key=lambda x: (-x[0], -x[1]))[:2]]


@safe()
def undone(project, folder='', backup=''):
    """The owner reversed the result, so stop offering it as an example."""
    with database() as db:
        # Legacy recipes have no receipt. Do not guess which task an undo reversed.
        if backup:
            for ident, receipts in db.execute('SELECT id,backups FROM recipes WHERE project=? AND undone=0', (project.casefold(),)):
                if backup in json.loads(receipts or '[]'):
                    db.execute('UPDATE recipes SET undone=1 WHERE id=?', (ident,))
        if folder:
            for ident, evidence in db.execute('SELECT id,evidence FROM repairs WHERE project=?', (project.casefold(),)):
                if json.loads(evidence).get('fixed_folder') == folder:
                    db.execute('UPDATE repairs SET failed=helped+2 WHERE id=?', (ident,))


def report():
    """Numbers and lessons for the owner screen."""
    if not location().is_file():
        return dict(calls=0)
    with LOCK, database() as db:
        one = lambda q, *a: db.execute(q, a).fetchone()[0]
        weeks = db.execute("SELECT CAST((? - ts)/604800 AS INT) wk, COUNT(*), SUM(ok=0), SUM(repaired>0) FROM calls GROUP BY wk ORDER BY wk LIMIT 8", (time.time(),)).fetchall()[::-1]
        return dict(
            calls=one('SELECT COUNT(*) FROM calls'), failed=one('SELECT COUNT(*) FROM calls WHERE ok=0'),
            repaired=one('SELECT COUNT(*) FROM calls WHERE repaired>0'),
            run_outcomes=dict(total=one('SELECT COUNT(*) FROM runs'), failed=one('SELECT COUNT(*) FROM runs WHERE passed=0'),
                              with_passing_tests=sum(bool(json.loads(r[0]).get('active')) for r in db.execute('SELECT evidence FROM runs WHERE passed=1'))),
            aliases=[dict(id=f'alias:{ident}', tool=tool, alias=alias, target=target, examples=n, used=used, failed=failed,
                          active=n>=2 and failed<2 and variants==1 and target in ALIAS_TARGETS.get(tool, ()))
                     for ident, tool, alias, target, n, used, failed, variants in db.execute(
                         'SELECT rowid,tool,alias,target,examples,used,failed,COUNT(*) OVER(PARTITION BY tool,alias) FROM aliases ORDER BY ts DESC LIMIT 40')],
            by_week=[dict(weeks_ago=a, calls=b, failed_percent=round(100*c/b, 1), repaired=d) for a, b, c, d in weeks],
            common_failures=[dict(tool=a, problem=b, times=c) for a, b, c in db.execute(
                'SELECT tool,sig,COUNT(*) n FROM calls WHERE ok=0 GROUP BY tool,sig ORDER BY n DESC LIMIT 10')],
            slowest=[dict(tool=a, average_ms=round(b), calls=c) for a, b, c in db.execute(
                'SELECT tool,AVG(ms) m,COUNT(*) FROM calls WHERE ok=1 GROUP BY tool ORDER BY m DESC LIMIT 5')],
            hints=[dict(id=f'fix:{r[0]}', tool=r[1], problem=r[2], hint=r[3], helped=r[4], failed=r[5], active=r[5] <= r[4]+1) for r in db.execute(
                'SELECT rowid,tool,sig,hint,helped,failed FROM fixes ORDER BY ts DESC LIMIT 40')],
            repairs=[dict(id=f'repair:{r[0]}', project=r[1], error=r[2], change=r[3], helped=r[4], failed=r[5],
                          active=r[5] <= r[4]+1, tested=r[6]!='{}', seen=r[7]) for r in db.execute(
                'SELECT id,project,error,change,helped,failed,evidence,seen FROM repairs ORDER BY ts DESC LIMIT 40')],
            recipes=[dict(id=f'recipe:{r[0]}', project=r[1], goal=r[2], lesson=r[3], verified=bool(r[4]), active=not r[5]) for r in db.execute(
                'SELECT id,project,goal,lesson,verified,undone FROM recipes ORDER BY id DESC LIMIT 40')])


def forget(item):
    """Delete one learned entry, or everything."""
    with LOCK:
        if item == 'all':
            _recent.clear()
            _shown.clear()
            for suffix in ('', '-journal', '-wal', '-shm'):
                Path(str(location())+suffix).unlink(missing_ok=True)
            _ready.pop(str(location()), None)
            return 1
        kind, _, number = item.partition(':')
        table = {'fix': 'fixes', 'repair': 'repairs', 'recipe': 'recipes', 'alias': 'aliases'}[kind]
        with database() as db:
            return db.execute(f'DELETE FROM {table} WHERE rowid=?', (int(number),)).rowcount


def register(workshop):
    global w
    w = workshop
