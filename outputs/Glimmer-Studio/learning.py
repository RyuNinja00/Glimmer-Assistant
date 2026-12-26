"""Local learning from tool outcomes. Nothing here trains the model or reads a conversation.

Stored in a private Learning folder beside Inbox: which calls failed, what made them work, commands
that passed, and short recipes from finished tasks. Hints are returned inside tool results, so the
start of the chat never changes and prompt caching keeps working. A hint that does not help is retired.
"""
from collections import deque
from contextlib import contextmanager
import difflib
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
_ready = set()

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
  undone INTEGER DEFAULT 0, ts REAL);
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
        if str(path) not in _ready or not path.stat().st_size:
            db.executescript(SCHEMA)
            _ready.add(str(path))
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
                        _ready.discard(str(path))
                    except OSError:
                        pass
                return default() if callable(default) else default
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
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


@safe('')
def failed(tool, args, message, ms=0, repaired=0):
    """Log a failure. Returns text to add to the error, or nothing."""
    sig = signature(w.redact(message))
    now = time.time()
    frozen = json.dumps(args, sort_keys=True, default=str)
    same = sum(1 for r in _recent if r['tool'] == tool and r['frozen'] == frozen and not r['ok'] and now-r['ts'] < 1800)
    notes = []
    with database() as db:
        db.execute('INSERT INTO calls(ts,tool,ok,sig,ms,repaired) VALUES(?,?,0,?,?,?)', (now, tool, sig, ms, repaired))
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
            shown = _shown.pop(tool, None)
            if shown and shown[0] == previous['sig']:
                db.execute('UPDATE fixes SET helped=helped+1 WHERE tool=? AND sig=? AND hint=?', (tool, *shown))
            targets = _target(previous['args']), _target(args)
            hint = lesson_from(previous['args'], args) if targets[0] == targets[1] or not all(targets) else ''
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


def _changes(before, after):
    """What changed between two staged copies, as a short excerpt."""
    out = []
    try:
        a, b = (json.loads((x/'verification.json').read_bytes()) for x in (before, after))
        a, b = ({k.split('/', 2)[2]: v['sha256'] for k, v in x.items()} for x in (a, b))
        for name in sorted(a.keys() | b.keys()):
            if a.get(name) == b.get(name) or not w.typed(Path(name), w.TEXT):
                continue
            old, new = ((root/name).read_text('utf-8-sig').splitlines() if name in have else [] for root, have in ((before, a), (after, b)))
            lines = [x for x in difflib.unified_diff(old, new, lineterm='', n=0) if x[:1] in '+-' and x[:3] not in ('+++', '---') and x[1:].strip()]
            out.append(name+': '+' | '.join(x[0]+' '+x[1:].strip() for x in lines[:6]))
    except (OSError, ValueError, KeyError, IndexError):
        return ''
    return w.redact('; '.join(out))[:500]


def reusable(plan):
    """A masked or formerly unmasked private command cannot be replayed as a check."""
    return bool(plan) and all(w.HIDDEN not in c and w.project_run.public_command(w, c) == c for c in plan)


@safe(dict)
def ran(project, folder, plan, output, passed):
    """Learn from one project run. Returns a past repair when the same problem is back."""
    key, error = project.casefold(), '' if passed else problem_in(output)
    plan_text, now = json.dumps(plan if reusable(plan) else []), time.time()
    sig = _error_key(error) if _specific(error) else ''
    answer = {}
    with database() as db:
        last = db.execute('SELECT folder,sig,error,passed,plan,id FROM runs WHERE project=? ORDER BY id DESC LIMIT 1', (key,)).fetchone()
        db.execute('INSERT INTO runs(project,folder,sig,error,passed,plan,ts) VALUES(?,?,?,?,?,?,?)', (key, folder, sig, w.redact(error), int(passed), plan_text, now))
        db.execute('DELETE FROM runs WHERE project=? AND id NOT IN (SELECT id FROM runs WHERE project=? ORDER BY id DESC LIMIT 60)', (key, key))
        if plan_text != '[]':
            db.execute('INSERT INTO commands(project,plan,passes,fails,ts) VALUES(?,?,?,?,?) ON CONFLICT DO UPDATE SET passes=passes+excluded.passes, fails=fails+excluded.fails, ts=excluded.ts',
                       (key, plan_text, int(passed), int(not passed), now))
        hinted = _shown.pop('run:'+key, None)
        if hinted:
            better = passed or sig != hinted[0]
            db.execute(f"UPDATE repairs SET {'helped=helped+1' if better else 'failed=failed+1'} WHERE id=?", (hinted[1],))
        if last and not last[3] and last[1] and (passed or sig != last[1]):
            # The previous problem is gone. Remember what was different this time.
            before = json.loads(last[4])
            extra = [c for c in plan if c not in before]
            if extra and reusable(before) and reusable(plan) and folder == last[0] and all(c in plan for c in before):
                change, kind = 'run '+', '.join(extra)+' first', 'setup'
            else:
                change, kind = _changes(w.BOX.parent/last[0], w.BOX.parent/folder), 'code'
            if change:
                db.execute('INSERT INTO repairs(project,sig,error,kind,change,ts) VALUES(?,?,?,?,?,?) ON CONFLICT DO UPDATE SET seen=seen+1, ts=excluded.ts',
                           (key, last[1], last[2], kind, w.redact(change), now))
        if sig:
            # Code from one project is never shown in another. A setup step can help anywhere.
            row = db.execute("SELECT id,change,project FROM repairs WHERE sig=? AND failed<=helped+1 AND (project=? OR kind='setup') "
                             'ORDER BY project=? DESC, helped-failed DESC, seen DESC, ts DESC LIMIT 1', (sig, key, key)).fetchone()
            if row:
                answer['seen_before'] = 'The same error was fixed earlier by this change. Check that it applies here. '+row[1]
                _shown['run:'+key] = (sig, row[0])
    return answer


@safe(list)
def known_checks(project):
    """Command plans that passed for this project, most reliable first."""
    with database() as db:
        rows = db.execute('SELECT plan FROM commands WHERE project=? AND passes>0 AND passes>=fails/3 ORDER BY passes DESC, ts DESC LIMIT 12', (project.casefold(),)).fetchall()
    plans = [json.loads(r[0]) for r in rows]
    # One-off snippets are poor tests. Keep commands that name a tool or a file.
    return [p for p in plans if reusable(p) and not any(re.search(r'\s-(?:c|e)\s', c) for c in p)][:2]


STOP = set('the a an and or to of in on for with from by is it this that all my our into add make fix use using change project file files so then at as be'.split())


def _words(text):
    return {x[:7] for x in re.findall(r'[^\W\d_]{3,}', str(text).casefold()) if x not in STOP}


@safe()
def finished(project, goal, steps, lesson, started=None):
    """Only attach a run recorded during this plan. Legacy tasks lack a start time."""
    key = project.casefold()
    lesson = ' '.join(str(lesson).split())[:300]
    if re.search(r'(?i)https?://|\bwww\.', lesson):
        lesson = ''
    with database() as db:
        last = db.execute('SELECT passed,plan FROM runs WHERE project=? AND ts>=? ORDER BY id DESC LIMIT 1',
                          (key, started)).fetchone()
        plan = last[1] if last and last[0] and reusable(json.loads(last[1])) else '[]'
        db.execute('DELETE FROM recipes WHERE project=? AND goal=?', (key, goal))
        db.execute('INSERT INTO recipes(project,goal,steps,plan,lesson,verified,ts) VALUES(?,?,?,?,?,?,?)',
                   (key, goal, json.dumps(steps), plan, w.redact(lesson), int(bool(last and last[0])), time.time()))
        db.execute('DELETE FROM recipes WHERE id NOT IN (SELECT id FROM recipes ORDER BY id DESC LIMIT 400)')


@safe(list)
def similar(project, goal):
    """Up to two earlier finished tasks with a similar goal. Same project first."""
    want = _words(goal)
    if not want:
        return []
    key, found = project.casefold(), []
    with database() as db:
        for name, old, steps, plan, lesson, verified, ts in db.execute(
                'SELECT project,goal,steps,plan,lesson,verified,ts FROM recipes WHERE undone=0 ORDER BY id DESC'):
            have = _words(old+' '+lesson)
            shared = len(want & have)
            score = shared/max(1, len(want | _words(old)))+(.15 if name == key else 0)+(.05 if verified else 0)
            if shared >= 2 and score >= .25 or name == key and shared >= 1 and lesson and score >= .3:
                item = dict(goal=old[:200], steps=json.loads(steps)[:8], ended='commands passed' if verified else 'no passing run recorded')
                if lesson:
                    item['lesson'] = lesson
                if name == key and reusable(json.loads(plan)):
                    item['checks'] = json.loads(plan)
                found.append((score, ts, item))
    return [x[2] for x in sorted(found, key=lambda x: (-x[0], -x[1]))[:2]]


@safe()
def undone(project):
    """The owner reversed the result, so stop offering it as an example."""
    with database() as db:
        db.execute('UPDATE recipes SET undone=1 WHERE id=(SELECT id FROM recipes WHERE project=? AND undone=0 ORDER BY id DESC LIMIT 1)', (project.casefold(),))


def report():
    """Numbers and lessons for the owner screen."""
    if not location().is_file():
        return dict(calls=0)
    with LOCK, database() as db:
        one = lambda q, *a: db.execute(q, a).fetchone()[0]
        weeks = db.execute("SELECT CAST((? - ts)/604800 AS INT) wk, COUNT(*), SUM(ok=0), SUM(repaired>0) FROM calls GROUP BY wk ORDER BY wk DESC LIMIT 8", (time.time(),)).fetchall()
        return dict(
            calls=one('SELECT COUNT(*) FROM calls'), failed=one('SELECT COUNT(*) FROM calls WHERE ok=0'),
            repaired=one('SELECT COUNT(*) FROM calls WHERE repaired>0'),
            by_week=[dict(weeks_ago=a, calls=b, failed_percent=round(100*c/b, 1), repaired=d) for a, b, c, d in weeks],
            common_failures=[dict(tool=a, problem=b, times=c) for a, b, c in db.execute(
                'SELECT tool,sig,COUNT(*) n FROM calls WHERE ok=0 GROUP BY tool,sig ORDER BY n DESC LIMIT 10')],
            slowest=[dict(tool=a, average_ms=round(b), calls=c) for a, b, c in db.execute(
                'SELECT tool,AVG(ms) m,COUNT(*) FROM calls WHERE ok=1 GROUP BY tool ORDER BY m DESC LIMIT 5')],
            hints=[dict(id=f'fix:{r[0]}', tool=r[1], problem=r[2], hint=r[3], helped=r[4], failed=r[5], active=r[5] <= r[4]+1) for r in db.execute(
                'SELECT rowid,tool,sig,hint,helped,failed FROM fixes ORDER BY ts DESC LIMIT 40')],
            repairs=[dict(id=f'repair:{r[0]}', project=r[1], error=r[2], change=r[3], helped=r[4], failed=r[5], active=r[5] <= r[4]+1) for r in db.execute(
                'SELECT id,project,error,change,helped,failed FROM repairs ORDER BY ts DESC LIMIT 40')],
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
            _ready.discard(str(location()))
            return 1
        kind, _, number = item.partition(':')
        table = {'fix': 'fixes', 'repair': 'repairs', 'recipe': 'recipes'}[kind]
        with database() as db:
            return db.execute(f'DELETE FROM {table} WHERE rowid=?', (int(number),)).rowcount


def register(workshop):
    global w
    w = workshop
