"""Run a project's own commands in a throwaway copy and report what happened.

This runs real programs as the signed-in Windows user. The copy protects project files from
the run. It is not a security sandbox. The owner can turn it off in Run settings.json, and
Unsloth Studio's own tool approval still applies.
"""
import hashlib, json, os, re, shlex, shutil, subprocess, sys, tempfile, threading, time
from contextlib import contextmanager
from pathlib import Path
from typing import Any
import test_results
import run_packages
import workshop_activity

D = Path(__file__).resolve().parent
SETTINGS = D/'Run settings.json'
WORK = D.parent.parent/'work'
ENV_LOCK = threading.Lock()
SKIP = {'node_modules', 'venv', '.venv', '__pycache__', '.git', '.hg', '.svn', 'site-packages',
        '.pytest_cache', '.mypy_cache', '.ruff_cache', '.glimmer-home'}
TEST_FILE = re.compile(r'(?i)(?:^|/)(?:tests?/|__tests__/|test_[^/]*$|[^/]*[._-](?:test|spec)\.[a-z]+$)')
MAX_COPY_FILES = 6000
MAX_COPY_BYTES = 400_000_000
MAX_LOG = 20_000_000
SHOWN = 7000
# Only used to suggest a previously observed standalone suite. Never execute
# text from a log, replay a setup step, or change what run_project accepts.
SUITE_CHECKS = ('python -m unittest', 'python -m unittest -v', 'python -m pytest',
                'python -m pytest -q', 'pytest', 'pytest -q', 'npm test',
                'node --test', 'cargo test', 'go test ./...')
RETRY_SCOPE = ('In the final answer, mention the extra check that could not start. '
               'Only the suite ran in this retry.')
KEEP_ENV = {'PATH', 'PATHEXT', 'SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'PROGRAMDATA', 'PROGRAMFILES',
            'PROGRAMFILES(X86)', 'PROGRAMW6432', 'COMMONPROGRAMFILES', 'NUMBER_OF_PROCESSORS', 'OS',
            'PROCESSOR_ARCHITECTURE', 'LANG', 'LC_ALL', 'TZ', 'JAVA_HOME', 'GOROOT', 'DOTNET_ROOT',
            'HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS', 'REQUESTS_CA_BUNDLE'}


def settings():
    # Unsloth Studio gives up on a tool after 300 seconds and would lose the output.
    cfg = dict(enabled='on', max_seconds=280, python_environment='shared', node_modules_cache='off')
    if SETTINGS.is_file():
        try:
            saved = json.loads(SETTINGS.read_bytes())
            if not isinstance(saved, dict):
                raise ValueError('expected a JSON object')
        except (OSError,ValueError,RecursionError) as exc:
            # Never silently re-enable commands if the owner's switch cannot be decoded.
            raise ValueError('Cannot read Run settings.json. Repair the JSON object before running commands. '
                             'Check enabled and max_seconds.') from exc
        cfg.update({k: saved[k] for k in cfg if k in saved})
    if cfg['enabled'] not in ('on', 'off') or type(cfg['max_seconds']) is not int or not 10 <= cfg['max_seconds'] <= 3600:
        raise ValueError('Run settings.json needs enabled on or off and max_seconds from 10 to 3600')
    if cfg['python_environment'] not in ('shared', 'project') or cfg['node_modules_cache'] not in ('on','off'):
        raise ValueError('Run settings.json: use shared or project for python_environment and on or off for node_modules_cache')
    return cfg


def host_python():
    # The background helper is pythonw.exe, which has no console output of its own.
    console = Path(sys.executable).with_name('python.exe')
    return str(console if console.is_file() else sys.executable)


def environment_path(project=''):
    return WORK/'run-envs'/run_packages.key(project) if project else WORK/'run-env'


def project_python(project=''):
    """A separate environment, so installing a package never touches Unsloth Studio's own."""
    folder = environment_path(project)
    exe = folder/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    with ENV_LOCK:
        if not exe.is_file():
            if folder.resolve()!=folder:
                raise ValueError('Check the project Python directory for links')
            made = subprocess.run([host_python(), '-I', '-m', 'venv', str(folder)], stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=180, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if made.returncode or not exe.is_file():
                raise ValueError('Could not create the project Python environment. '
                                 + made.stderr.decode('utf8', 'replace').strip()[-240:])
            if project:
                run_packages.seed_pytest(folder)
    return str(exe)


def words(command):
    # Quotes group words. Backslashes stay literal so Windows paths survive.
    lexer = shlex.shlex(command, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = lexer.escape = ''
    return list(lexer)


# Keep the original argv for execution only. Match named environment assignments and CLI options,
# including quoted values with spaces, before Windows command-line formatting can obscure them.
PRIVATE_KEY = re.compile(r'(?i)(?:^|[_-])(?:password|passwd|secret|token|api[_-]?key|access[_-]?token|client[_-]?secret)$')


def private_values(args):
    for i, arg in enumerate(args):
        key, sep, value = arg.partition('=')
        if PRIVATE_KEY.search(key):
            if not sep and key.startswith('-') and i+1 < len(args):
                value = args[i+1]
            if value:
                yield value


def public_command(w, command):
    """Also screen older commands when reading run records and learned plans."""
    try:
        if any(private_values(words(command))):
            return w.HIDDEN
    except ValueError:
        # Windows-escaped quotes may not round trip through shlex.
        if re.search(r'(?i)password|passwd|secret|token|api[_-]?key', command):
            return w.HIDDEN
    return w.redact(command)


def display_command(w, args):
    return w.HIDDEN if any(private_values(args)) else public_command(w, subprocess.list2cmdline(args))


def steps_of(commands, notes=None):
    """Split only unquoted separators. Keep literal punctuation in scripts and Windows paths."""
    out = []
    for command in commands:
        chunks = []
        quote = ''
        start = i = 0
        while i < len(command):
            ch = command[i]
            if quote:
                if ch == quote:
                    quote = ''
            elif ch in "'\"":
                quote = ch
            elif ch == ';' or command.startswith('&&', i):
                chunks.append(command[start:i])
                i += int(ch == '&')
                start = i+1
            elif ch in '|<>' or command.startswith('2>&1', i):
                if command.startswith('2>&1', i) and (i==0 or command[i-1].isspace()) and (
                        i+4 == len(command) or command[i+4] in ' \t|;'):
                    command = command[:i] + ' ' + command[i+4:]
                    if notes is not None:
                        notes.append('Omitted 2>&1. Output already includes stderr.')
                elif ch == '|' and re.fullmatch(r'\|\s*head(?:\s+(-n\s*)?\d+)?\s*', command[i:]):
                    command = command[:i]
                    if notes is not None:
                        notes.append('Omitted display-only head. Captured the full command output.')
                    break
                else:
                    raise ValueError(f'Commands run without a shell, so {ch} is not available. Output is already captured. '
                                     'Pass separate commands, or put the logic in a script file')
            i += 1
        chunks.append(command[start:])
        for chunk in chunks:
            args = words(chunk)
            if '&' in args:
                raise ValueError('Commands run without a shell. Pass separate commands')
            if args:
                out.append(args)
    if not 1 <= len(out) <= 12:
        raise ValueError('Give 1 to 12 commands, such as "python -m unittest" or "npm test"')
    return out


def resolve(args, cwd, w, project=''):
    name = args[0]
    low = name.lower().removesuffix('.exe').removesuffix('.cmd')
    if low in ('python', 'python3', 'py'):
        rest = args[1:]
        while low == 'py' and rest and re.fullmatch(r'-3(\.\d+)?', rest[0]):
            rest = rest[1:]
        return [project_python(project), *rest]
    if low in ('pip', 'pip3'):
        return [project_python(project), '-m', 'pip', *args[1:]]
    if low == 'pytest':
        return [project_python(project), '-m', 'pytest', *args[1:]]
    node = w.node_exe()
    if low == 'node' and node:
        return [node, *args[1:]]
    if low in ('npm', 'npx') and node:
        script = Path(node).parent/f'node_modules/npm/bin/{low}-cli.js'
        if script.is_file():
            return [node, str(script), *args[1:]]
    if re.search(r'[/\\]', name):
        local = (cwd/name).resolve()
        if local.is_file():
            return [str(local), *args[1:]]
    # A script created in this project belongs to the project Python environment.
    beside = Path(project_python(project)).parent if environment_path(project).is_dir() else None
    for folder in filter(None, (beside,)):
        for suffix in ('.exe', ''):
            if (folder/(name+suffix)).is_file():
                return [str(folder/(name+suffix)), *args[1:]]
    found = shutil.which(name)
    if not found:
        raise ValueError(f'{name} is not installed on this PC, or is not on PATH')
    return [found, *args[1:]]


def environment(scratch, project=''):
    env = {k: v for k, v in os.environ.items() if k.upper() in KEEP_ENV}
    home = scratch/'.glimmer-home'
    for folder in (home, home/'tmp', home/'AppData/Roaming', home/'AppData/Local'):
        folder.mkdir(parents=True, exist_ok=True)
    cache = WORK/'run-cache'
    # Only pass through the toolchain. Package caches live under Workshop, away from personal config.
    rustup = Path(os.environ.get('RUSTUP_HOME') or Path.home()/'.rustup')
    if rustup.is_dir():
        env['RUSTUP_HOME'] = str(rustup)
    tools = cache/'projects'/run_packages.key(project)
    env.update(CARGO_HOME=str(tools/'cargo'), GOMODCACHE=str(tools/'go-mod'), GOCACHE=str(tools/'go-build'),
               NUGET_PACKAGES=str(tools/'nuget'), GRADLE_USER_HOME=str(tools/'gradle'),
               HOME=str(home), USERPROFILE=str(home), APPDATA=str(home/'AppData/Roaming'),
               LOCALAPPDATA=str(home/'AppData/Local'), TEMP=str(home/'tmp'), TMP=str(home/'tmp'), TMPDIR=str(home/'tmp'),
               PIP_CACHE_DIR=str(cache/'pip'), npm_config_cache=str(cache/'npm'),
               PLAYWRIGHT_BROWSERS_PATH=str(Path.home()/'AppData/Local/ms-playwright'),
               PYTHONUTF8='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
               MPLBACKEND='Agg', CI='1', NO_COLOR='1', npm_config_fund='false', npm_config_audit='false',
               npm_config_update_notifier='false')
    return env


def copy_tree(w, source, target, tally):
    for p in sorted(source.iterdir(), key=lambda x: x.name.lower()):
        if p.name.lower() in SKIP or p.name in (w.TRACK, w.BASE):
            continue
        if p.is_symlink() or p.is_junction():
            tally['skipped'].append(p.name+' (link)')
            continue
        try:
            w.not_sensitive(p.name)
        except w.SensitiveName:
            tally['skipped'].append('sensitive item excluded')
            continue
        dest = target/p.name
        if p.is_dir():
            dest.mkdir(exist_ok=True)
            copy_tree(w, p, dest, tally)
        elif p.is_file() and p.stat().st_nlink != 1:
            tally['skipped'].append(p.name+' (link)')
        elif p.is_file():
            tally['files'] += 1
            tally['bytes'] += p.stat().st_size
            if tally['files'] > MAX_COPY_FILES or tally['bytes'] > MAX_COPY_BYTES:
                raise ValueError(f'Over {MAX_COPY_FILES} files or {MAX_COPY_BYTES//1_000_000} MB to copy for a run. Choose a subfolder')
            shutil.copyfile(p, dest)
            if os.name != 'nt':
                shutil.copymode(p, dest)


def assemble(w, folder, scratch):
    """The full project, with the staged text laid over it. Returns its name and what was skipped."""
    items = w.parts(folder.rstrip('/\\'))
    w.check(len(items) >= 2 and items[0] in ('Inbox', 'Results'), 'Choose Inbox/Name or a staged Results/Code-... folder')
    root = w.owned(w.BOX if items[0] == 'Inbox' else w.OUT)
    for item in items[1:]:
        root = w.owned(root/item)
    tally = dict(files=0, bytes=0, skipped=[])
    if items[0] == 'Results':
        w.check(len(items) == 2 and re.fullmatch(r'Code-\d{8}-\d{6}-[0-9a-f]{6}', items[1]), 'Choose a staged Results/Code-... folder')
        record = w.load_record(root) or {}
        base = w.load_base(root)
        origin = record.get('origin') or ''
        source = w.BOX.parent/origin if origin else None
        if source and source.is_dir() and base:
            # Bring files a staged copy leaves out, such as fixtures and binaries.
            copy_tree(w, w.owned(source), scratch, tally)
            for name in base:
                (scratch/name).unlink(missing_ok=True)
        copy_tree(w, root, scratch, tally)
        for name in ('changes.diff', 'verification.json'):
            (scratch/name).unlink(missing_ok=True)
        return w.identity('/'.join(items), '')[0] or 'Run', tally
    copy_tree(w, root, scratch, tally)
    return items[1], tally


def stamp(scratch):
    found = {}
    for here, folders, names in os.walk(scratch):
        folders[:] = [f for f in folders if f.lower() not in SKIP]
        for name in names:
            p = Path(here)/name
            if not p.is_symlink():
                found[p.relative_to(scratch).as_posix()] = hashlib.sha256(p.read_bytes()).digest() if p.stat().st_size < 60_000_000 else p.stat().st_mtime_ns
    return found


def finish_tree(seen, process, grace=0):
    import psutil
    if grace:
        # The Windows python.exe launcher and its real process end a moment apart.
        try:
            psutil.wait_procs([p for p in seen if p.is_running()], timeout=grace)
        except psutil.Error:
            pass
    try:
        seen.update(psutil.Process(process.pid).children(recursive=True))
    except psutil.Error:
        pass
    if process.poll() is None:
        try:
            seen.add(psutil.Process(process.pid))
        except psutil.Error:
            pass
    alive = []
    for child in list(seen):
        try:
            if child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                child.kill()
                alive.append(child)
        except psutil.Error:
            continue
    psutil.wait_procs(alive, timeout=5)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    return len(alive)


def execute(args, cwd, env, text, seconds, log):
    """Run one program with a real deadline that also covers anything it started."""
    import psutil
    start = time.monotonic()
    offset = log.tell()
    if workshop_activity.cancelled():
        return dict(exit_code=None, seconds=0, stopped='cancelled'), offset
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
    with tempfile.TemporaryFile() as given:
        given.write(text.encode('utf8'))
        given.seek(0)
        process = subprocess.Popen(args, cwd=cwd, env=env, stdin=given, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=flags, start_new_session=os.name != 'nt')
    seen, reason = set(), ''
    try:
        while True:
            try:
                process.wait(timeout=0.1)
                break
            except subprocess.TimeoutExpired:
                pass
            try:
                seen.update(psutil.Process(process.pid).children(recursive=True))
            except psutil.Error:
                pass
            if workshop_activity.cancelled():
                reason = 'cancelled'
                break
            if time.monotonic()-start > seconds:
                reason = 'timeout'
                break
            if os.fstat(log.fileno()).st_size > MAX_LOG:
                reason = 'too much output'
                break
    finally:
        left = finish_tree(seen, process, 0 if reason else 1.0)
    log.seek(0, os.SEEK_END)
    row = dict(exit_code=None if reason else process.returncode, seconds=round(time.monotonic()-start, 2))
    if reason:
        row['stopped'] = reason
    elif left:
        row['background_processes_closed'] = left
    return row, offset


def clip(text, limit):
    text = test_results.plain(text).strip('\n')
    if len(text) <= limit:
        return text
    # Failures are usually summed up at the end. Keep a little of the start for context.
    head = limit//5
    return text[:head]+f'\n... {len(text)-limit} characters omitted, see log ...\n'+text[-(limit-head):]


def ran_no_tests(args, output, cwd):
    """A test file or runner can exit with 0 without running a single test. That is not a pass."""
    output = test_results.plain(output)
    if re.search(r'(?m)^(?:Ran 0 tests|NO TESTS RAN|(?:=+ )?no tests ran|(?:#|\u2139) tests 0$|No tests found)', output):
        return True
    if output.strip():
        return False
    script = next((a for a in args[1:] if a.endswith('.py')), None)
    if not script or '-m' in args or not (cwd/script).is_file():
        return False
    text = (cwd/script).read_text('utf8', 'replace')
    defines = re.search(r'(?m)^\s*(?:async\s+)?def test\w*\(', text)
    return bool(defines) and not re.search(r'__main__|unittest\.main\(|pytest\.main\(|(?m:^test\w*\()', text)


def from_inside(args, folder, cwd):
    """Commands start inside the project. Accept paths that repeat its own folder name."""
    start = folder.replace('\\', '/').rstrip('/')

    def local(word):
        plain = word.replace('\\', '/').removeprefix('./').rstrip('/')
        if plain == start:
            return '.'
        if plain.startswith(start+'/') and not (cwd/plain).exists():
            return plain[len(start)+1:]
        return word
    return [local(a) for a in args]


def advice(output, row):
    if row.get('stopped') == 'cancelled':
        return 'Stopped from Workshop activity. Leave the run interrupted until the user asks to continue.'
    if row['exit_code'] == 0 and row.get('tests', {}).get('failed'):
        return 'The command returned zero but its test summary reports failures. Check the test output and runner exit handling.'
    if row.get('stopped') == 'timeout':
        return 'Still running at the time limit. Raise timeout_seconds for slow work, or make sure it does not wait for input or serve forever.'
    if row.get('no_tests_ran'):
        if row.get('tests', {}).get('skipped'):
            return 'All tests were skipped. Check the skip conditions and run an active test before claiming a pass.'
        return ('No test was executed, so this proves nothing. Run "python -m unittest -v" or "pytest -q" from the project folder, '
                'and check that test files and functions start with test.')
    if row['exit_code'] == 0:
        return None
    missing = re.findall(r"ModuleNotFoundError: No module named '([\w.]+)'|No module named ([\w.]+)", output)
    if missing:
        name = next(x for x in missing[-1] if x).split('.')[0]
        return f'If {name} is a package rather than one of the project files, run "pip install {name}" first. Installed packages stay available.'
    if re.search(r"Cannot find (?:module|package) '(?![./])", output):
        return 'Put "npm install" before this command in the same call. Check the project lockfile.'
    return None


def run_steps(w, plan, folder, scratch, log_path, input_text, deadline, replay=None):
    """Run the commands in order in one prepared copy. Stops at the first failure."""
    rows = []
    cfg = settings()
    identity = w.identity(folder, '')[0]
    project = identity if cfg['python_environment']=='project' else ''
    use_cache = cfg['node_modules_cache']=='on' and identity
    cache_checked = False
    env = environment(scratch, identity)
    cwd = scratch
    with workshop_activity.project_commands(), log_path.open('w+b') as log:
        for args in plan:
            args = from_inside(args, folder, cwd)
            shown = display_command(w, args)
            if replay is not None:
                replay.append(shown)
            private_args = set(private_values(args))
            extra = {}
            while args and re.fullmatch(r'[A-Za-z_]\w*=.*', args[0]):
                key, _, value = args[0].partition('=')
                extra[key] = value
                args = args[1:]
            w.check(args, 'Put a command after '+shown)
            if args[0].lower() == 'cd':
                target = (cwd/(args[1] if len(args) > 1 else '.')).resolve()
                w.check(target.is_dir() and target.is_relative_to(scratch), f'{shown}: no such folder in this project')
                cwd = target
                continue
            log.write(f'$ {shown}\n'.encode())
            log.flush()
            npm = args[0].lower().removesuffix('.cmd') == 'npm'
            installing = npm and len(args)>1 and args[1] in ('install','ci','i')
            cache_note = None
            if use_cache and not cache_checked and cwd==scratch and (npm or args[0].lower() in ('node','npx')):
                cache_checked = True
                if not installing:
                    cache_note = run_packages.modules(WORK,identity,scratch,w.node_exe())
            report_file = test_results.report_path(args, cwd, scratch)
            previous = test_results.report_stamp(report_file)
            try:
                real = resolve(args, cwd, w, project=project) if project else resolve(args, cwd, w)
                # Scripts that call python or an installed tool find the project's own first.
                tools = Path(project_python(project)).parent if environment_path(project).is_dir() else None
                path = next((k for k in env if k.upper() == 'PATH'), 'PATH')
                if tools and not env.get(path, '').startswith(str(tools)):
                    env[path] = str(tools)+os.pathsep+env.get(path, '')
                row, offset = execute(real, cwd, {**env, **extra}, input_text, max(1, deadline-time.monotonic()), log)
            except (ValueError, OSError) as exc:
                offset = log.tell()
                log.write((w.explain(exc)+'\n').encode())
                log.flush()
                row = dict(exit_code=None, seconds=0, stopped='could not start')
            log.seek(offset)
            output = log.read(MAX_LOG).decode('utf8', 'replace')
            log.seek(0, os.SEEK_END)
            if private_args:
                pattern = '|'.join(re.escape(v) for v in sorted(private_args, key=len, reverse=True))
                output = re.sub(pattern, w.HIDDEN, output)
            for private, label in ((str(scratch), '.'), (str(WORK), '<work>'), (str(Path.home()), '<home>')):
                output = output.replace(private, label)
            output = w.redact(output)
            report = test_results.summary(output)
            xml_report = test_results.junit(report_file, previous)
            if xml_report and (not report or (xml_report['failed'] and not report['failed'])):
                report = xml_report
            if report:
                row['tests'] = report
            # Recent unittest and pytest can exit with code 5 for empty discovery.
            if row['exit_code'] in (0, 5) and (ran_no_tests(args, output, cwd) or
                                               (report and report['total'] == report['skipped'])):
                row['no_tests_ran'] = True
            if use_cache and installing and len(args)==2 and not extra and cwd==scratch and row['exit_code']==0:
                cache_note = run_packages.modules(WORK,identity,scratch,w.node_exe(),save=True)
            if cache_note:
                row['dependency_cache'] = cache_note
            if project and args[0].lower() in ('python','python3','py','pytest','pip','pip3'):
                row['python_environment'] = 'project'
            row = dict(command=shown, **row, output=output)
            hint = advice(output, row)
            if hint:
                row['hint'] = hint
            rows.append(row)
            if row['exit_code'] != 0 or row.get('no_tests_ran'):
                break
    return rows


def run_outcome(rows, passed, tests):
    """A returned tool result is not evidence that the test process ran."""
    last = rows[-1]
    if last.get('stopped') == 'could not start':
        return 'not_started'
    if last.get('stopped'):
        return 'interrupted'
    if any(t['failed'] for t in tests):
        return 'tests_failed'
    if last.get('no_tests_ran'):
        return 'no_active_tests'
    if not passed:
        return 'command_failed'
    if tests and all(t['passed'] for t in tests):
        return 'tests_passed'
    return 'command_passed'


def test_failure(output):
    """Look for a test failure, not just a nonzero exit from setup, a build or a runner."""
    output = test_results.plain(output)
    # unittest counts import and fixture errors as errors, not assertion failures.
    if re.search(r'(?m)^Ran [1-9]\d* tests? in ', output):
        return bool(re.search(r'(?m)^FAILED \([^\n]*\bfailures=[1-9]', output))
    extra = test_results.additional(output)
    if extra and extra['failed']:
        return True
    # pytest, Node's test runner, Jest/Vitest, Go and Rust.
    return bool(re.search(
        r'(?m)^(?:(?:=+ *)?[1-9]\d* failed(?:, [^\n]+)? in [\d.]+s\b|FAILED \S+::|(?:#|ℹ) fail [1-9]\d* *$|'
        r' *Tests:? +[1-9]\d* failed\b|--- FAIL: |test result: FAILED\..* [1-9]\d* failed\b)', output))


def try_broken(w, plan, folder, broken, scratch, input_text, deadline):
    """Do the checks that just passed notice this deliberate bug? Only a temporary copy is changed."""
    files, changed = broken
    scratch.mkdir()
    assemble(w, folder, scratch)
    for name in changed:
        target = scratch/name
        if name in files:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(w.pf.encoded(files[name], target.read_bytes() if target.exists() else None, name))
        else:
            target.unlink(missing_ok=True)
    rows = run_steps(w, plan, folder, scratch, scratch.parent/'broken-log.txt', input_text, deadline)
    last = rows[-1]
    # Code that cannot even load fails every test, which says nothing about the tests.
    output = test_results.plain(last['output'])
    unusable = re.search(r'(?m)^\W*(?:\w+\.)*(?:SyntaxError|IndentationError|TabError|ImportError|ModuleNotFoundError)\b', output)
    caught = (bool(last['exit_code']) and not last.get('stopped') and not unusable
              and not last.get('no_tests_ran') and test_failure(output))
    result = dict(changed=changed, tests_caught_it=caught, command=last['command'],
                  exit_code=last['exit_code'], output=clip(last['output'], 1500), kept='Nothing. This copy was temporary')
    if last.get('stopped') or unusable or last.get('no_tests_ran'):
        if last.get('stopped') == 'cancelled':
            result['stopped'] = 'cancelled'
        result['hint'] = ('This proves nothing about the tests: '+('the broken code does not load' if unusable else 'no test ran' if last.get('no_tests_ran')
                          else 'the run was stopped ('+last['stopped']+')')+'. Use a small bug that still runs.')
    elif not caught and last['exit_code']:
        result['hint'] = ('The result is inconclusive. A command failed without a recognizable test failure. '
                          'Check its output and repeat with the test runner showing its summary.')
    elif not caught:
        result['hint'] = 'Every check still passes with this bug. If nothing tests it yet, add or tighten a test and repeat.'
    return result


@contextmanager
def stage_context(w, staged, folder):
    """Do not lose a successful stage when setup or command resolution then fails."""
    try:
        yield
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        if not staged:
            raise
        raise w.Feedback(f'Edits staged in {folder}. Run incomplete. Retry commands on that folder '
                         f'without repeating edits. {w.explain(exc)}') from exc


def register(w):
    @w.tool(write=True, online=True, destructive=True)
    def run_project(folder: str, commands: list[str], timeout_seconds: int = 120, input_text: str = '',
                    edits: list[dict[str, Any]] = [], break_code: list[dict[str, Any]] = []) -> str:
        """Run commands in a throwaway copy of Inbox/Name or Results/Code-... Use the project test command. Optional edits (revise_project format) stage a copy first. Return the tested folder. break_code tries a temporary bug after a pass. No shell pipes."""
        cfg = settings()
        w.check(cfg['enabled'] == 'on', 'The owner turned off project runs in Run settings.json')
        w.check(1 <= timeout_seconds <= cfg['max_seconds'], f"timeout_seconds must be 1 to {cfg['max_seconds']}")
        w.check(len(input_text) <= 100_000, 'input_text is limited to 100000 characters')
        command_notes = []
        plan = steps_of(commands, command_notes)
        folder = '/'.join(w.parts(folder.rstrip('/\\')))
        w.check_capacity(2 if edits else 1)
        staged = None
        if edits:
            # One call instead of two: stage the change, then test exactly that copy.
            staged = json.loads(w.revise_project(folder, edits))
            folder = staged['relative_folder']
        broken = tried = None
        problem = 'Not tried, because the commands did not pass on the unbroken code. Fix that first.'
        if break_code:
            # A mistake here must not cost the real run, or the copy just staged.
            try:
                files, _, assets = w.bundle(folder)
                changed_text, _ = w.edited(folder, files, assets, break_code)
                broken = changed_text, [n for n in {**files, **changed_text} if files.get(n) != changed_text.get(n)]
                w.check(broken[1] and not any(TEST_FILE.search(n) for n in broken[1]),
                        'It must change the code under test, not the tests')
            except (ValueError, OSError) as exc:
                broken, problem = None, 'break_code was not tried. '+w.explain(exc)
        with (stage_context(w, staged, folder),
              tempfile.TemporaryDirectory(prefix='glimmer-run-', ignore_cleanup_errors=True) as temp,
              w.pending('Run') as (tmp, final)):
            scratch = Path(temp).resolve()/'project'
            scratch.mkdir()
            project, tally = assemble(w, folder, scratch)
            # Bind the run to the manifest only if this is the recorded copy.
            manifest_sha = ''
            if folder.startswith('Results/'):
                try:
                    root = w.owned(w.OUT.parent/folder)
                    record = w.load_record(root)
                    if record:
                        verified_manifest(w, root, record)
                        manifest_sha = record['manifest_sha256']
                except (ValueError, OSError, TypeError, AttributeError, KeyError):
                    pass  # Still run user-edited copies, without attaching stale proof.
            before = stamp(scratch)
            snapshot = w.learning.snapshot(folder)
            deadline = time.monotonic()+timeout_seconds
            replay = []  # Includes cd and the normalized project-relative paths actually used.
            rows = run_steps(w, plan, folder, scratch, scratch.parent/'log.txt', input_text, deadline, replay)
            w.check(rows, 'Add a command to run after cd')
            tests = [dict(step=i, **r['tests']) for i, r in enumerate(rows, 1) if 'tests' in r]
            after = stamp(scratch)
            made = [n for n in after if before.get(n) != after[n]]
            passed = (all(r['exit_code'] == 0 and not r.get('no_tests_ran') for r in rows)
                      and len(rows) == sum(a[0].lower() != 'cd' for a in plan)
                      and not any(t['failed'] for t in tests))
            outcome = run_outcome(rows, passed, tests)
            # Capture only the exact suggested retry. A successful suite does
            # not imply that the other command ran. Never echo its arguments.
            prior = {}
            if (manifest_sha and not staged and outcome == 'tests_passed' and not input_text and not break_code
                    and len(replay) == 1 and replay[0] in SUITE_CHECKS
                    and w.tasks.awaiting_retry(project, folder)):
                previous = run_history(w, project, folder, manifest_sha)
                if previous.get('retry_check') == dict(folder=folder, commands=replay):
                    prior = dict(prior_launch_log=previous['last_run']['log'])
            if broken and passed:
                try:
                    tried = try_broken(w, plan, folder, broken, scratch.parent/'broken', input_text, deadline)
                    if tried.get('stopped') == 'cancelled':
                        passed, outcome = False, 'interrupted'
                except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                    problem = 'The second run was inconclusive. '+w.explain(exc)
            stopped_by_user = (rows[-1].get('stopped') == 'cancelled'
                               or (tried or {}).get('stopped') == 'cancelled')
            saved, unsaved, size = [], [], 0
            for name in sorted(made):
                p = scratch/name
                try:
                    w.parts(name)
                    good = w.typed(p, w.TEXT | w.ASSETS | w.DOCS | w.SHAPES)
                except ValueError:
                    good = False
                if not good or len(saved) >= 60 or size+p.stat().st_size > 60_000_000:
                    unsaved.append(name)
                    continue
                size += p.stat().st_size
                dest = tmp/'files'/name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
                saved.append(name)
            full = '\n\n'.join('$ '+r['command']+'\n'+r['output'] for r in rows)
            if stopped_by_user:
                phase = 'temporary bug check' if tried else 'project command'
                full += f'\n\nWorkshop activity stopped the {phase}. Verification interrupted.\n'
            (tmp/'log.txt').write_text(full if len(full) < 1_800_000 else full[:300_000]+'\n... omitted ...\n'+full[-1_400_000:], encoding='utf8')
            (tmp/'run.json').write_text(w.js(dict(
                project=project, folder=folder, passed=passed, created_ns=time.time_ns(),
                tests=tests, replay=replay, outcome=outcome, used_stdin=bool(input_text),
                **({'tests_caught_bug': tried['tests_caught_it']} if tried else {}),
                **({'cancelled': True} if stopped_by_user else {}),
                manifest_sha256=manifest_sha, **prior,
                commands=[{k: r.get(k) for k in ('command', 'exit_code', 'seconds', 'stopped')} for r in rows])), encoding='utf8')
        # A command requiring private stdin cannot be reproduced from the plan alone.
        learned = w.learning.ran(project, folder, [] if input_text else replay, rows[-1]['output'], passed, tests=tests,
                                 snapshot=snapshot, proof=bool(tried and tried['tests_caught_it']) if break_code else None)
        # Give the last command, which decides the outcome, most of the space.
        for index, row in enumerate(rows):
            row['output'] = clip(row['output'], SHOWN if index == len(rows)-1 else 900)
        result = dict(project=project, folder=folder, passed=passed, outcome=outcome, log=w.rel(final/'log.txt'))
        if stopped_by_user:
            result['cancelled'] = True
            result['next'] = ('Stopped from Workshop activity. Report what completed and what did not. '
                              'Do not retry automatically. A staged copy or external changes may remain.')
        elif outcome == 'not_started':
            result['next'] = ('The last command never started. Check its error and the documented project command. '
                              'Retry run_project on this same folder without repeating edits.')
        elif outcome == 'no_active_tests':
            result['next'] = 'No active tests ran in the last step. Check discovery and skips. Retry on this same folder.'
        if folder.startswith('Results/'):
            result['matches_manifest'] = bool(manifest_sha)
            if outcome == 'not_started' and manifest_sha:
                history = run_history(w, project, folder, manifest_sha)
                if history.get('last_run', {}).get('log') == result['log'] and 'retry_check' in history:
                    result.update(retry_check=history['retry_check'], next=history['verification_next'])
            if not passed:
                result.setdefault('next', 'Keep this folder for diagnosis. Retry commands on it without repeating staged edits.')
            elif not manifest_sha:
                result['next'] = 'Copy differs from its manifest. Stage and retest before relying on this result.'
            elif tests and all(t['passed'] for t in tests):
                result['next'] = 'Report this exact tested folder. Any further copy or edit needs its own checks.'
            else:
                result['next'] = 'Commands finished. No active test pass confirmed for this run.'
        result['commands'] = rows
        if command_notes:
            result['command_notes'] = command_notes
        if tests:
            result['tests'] = tests
        if staged:
            result['staged'] = {k: staged[k] for k in ('changed', 'edit_notes', 'deleted', 'warnings') if staged.get(k)}
            result['staged']['diff'] = staged['diff_preview'][:1500]
        if break_code:
            result['break_code'] = tried or dict(tests_caught_it=False, hint=problem)
        result.update(learned)
        skipped_steps = [display_command(w, a) for a in plan if a[0].lower() != 'cd'][len(rows):]
        if skipped_steps:
            result['not_run'] = skipped_steps
        if saved:
            result.update(files_folder=w.rel(final/'files'), new_or_changed_files=saved[:20], saved_file_count=len(saved))
        if unsaved:
            result.update(not_saved=unsaved[:8], not_saved_count=len(unsaved))
        if tally['skipped']:
            result['left_out_of_run'] = sorted(set(tally['skipped']))[:8]
        result.update(w.tasks.follow(project, f"{rows[-1]['command']} on {folder}: {outcome.replace('_', ' ')}",
                                     tested_folder=folder if manifest_sha else '', retry='retry_check' in result))
        if passed and result.get('newer_stage'):
            result['next'] = ('This result applies only to the older folder tested here. Check newer_stage before '
                              'delivery. Test the copy you intend to return and name that exact folder.')
        if prior:
            result.update(prior)
            result['next'] = RETRY_SCOPE+' '+result['next']
        return w.js(result)
    return run_project


def verified_manifest(w, root, record):
    """Check the staged files, including additions. No traversal through links."""
    prefix = w.rel(root) + '/'
    raw = w.locate(prefix+'verification.json').read_bytes()
    w.check(w.digest(raw) == record['manifest_sha256'], 'Changed manifest')
    manifest = json.loads(raw)
    w.check(0 < len(manifest) <= w.MAX_TEXT_FILES+w.MAX_IMAGES, 'Invalid manifest')
    pending = [root]
    visited = 0
    while pending:
        for path in pending.pop().iterdir():
            visited += 1
            w.check(visited <= 6000 and not path.is_symlink() and not path.is_junction(), 'Changed tree')
            if path.is_dir():
                pending.append(w.owned(path))
            elif path.parent != root or path.name not in (w.TRACK, w.BASE, 'changes.diff', 'verification.json'):
                w.check(w.rel(path) in manifest, 'Additional file')
    for name, info in manifest.items():
        w.check(name.startswith(prefix) and w.digest(w.locate(name, w.TEXT | w.ASSETS).read_bytes()) == info['sha256'],
                'Changed file')
    return manifest


def _standalone_suite(data):
    """A successful first suite, alone or followed by a command that never ran."""
    if data.get('used_stdin') is not False:
        return None
    rows, plan, tests = data.get('commands'), data.get('replay'), data.get('tests')
    if not all(isinstance(x, list) and x for x in (rows, plan, tests)):
        return None
    if len(plan) != len(rows) or len(tests) != 1 or plan[0] not in SUITE_CHECKS:
        return None
    if data.get('outcome') == 'not_started':
        if len(rows) != 2 or not isinstance(rows[1], dict) or rows[1].get('stopped') != 'could not start':
            return None
    elif data.get('outcome') != 'tests_passed' or data.get('passed') is not True or len(rows) != 1:
        return None
    first, test = rows[0], tests[0]
    if (isinstance(first, dict) and first.get('command') == plan[0] and first.get('exit_code') == 0
            and not first.get('stopped') and isinstance(test, dict) and test.get('step') == 1
            and type(test.get('passed')) is int and test['passed'] > 0 and test.get('failed') == 0):
        return plan[0]


def run_history(w, project, folder, manifest_sha):
    """Separate the last command from earlier test evidence on the same copy."""
    best = tested = other = None
    for p in w.owned(w.OUT).glob('Run-*/run.json'):
        try:
            data = json.loads(p.read_bytes())
            if (data['folder'] != folder or data['manifest_sha256'] != manifest_sha or
                    data['project'].casefold() != project.casefold()):
                continue
            # A one-shot retry hint expires after the first pass. At delivery
            # we already read the logs, so keep the latest separate step even
            # across repeated suite passes. Never infer a command from a hint.
            plan = data.get('replay')
            if (type(data['created_ns']) is int and isinstance(plan, list) and plan
                    and (len(plan) > 1 or plan[0] not in SUITE_CHECKS)
                    and (other is None or data['created_ns'] > other[0])):
                incomplete = None
                if (data.get('passed') is False and plan[-1] not in SUITE_CHECKS
                        and data.get('outcome') in ('not_started', 'command_failed', 'interrupted')):
                    incomplete = dict(log=w.rel(p.parent/'log.txt'), outcome=data['outcome'])
                other = (data['created_ns'], incomplete)
            has_tests = bool(data.get('tests'))
            recent = best is None or data['created_ns'] > best[0]
            recent_test = has_tests and (tested is None or data['created_ns'] > tested[0])
            if recent or recent_test:
                commands = data.get('replay') or [c['command'] for c in data['commands']]
                result = dict(passed=data['passed'] is True, commands=[public_command(w, c) for c in commands[:12]],
                              log=w.rel(p.parent/'log.txt'))
                if data.get('outcome') in ('not_started', 'interrupted', 'tests_failed', 'no_active_tests',
                                            'command_failed', 'tests_passed', 'command_passed'):
                    result['outcome'] = data['outcome']
                if data.get('tests'):
                    result['tests'] = data['tests']
                if (data.get('outcome') == 'tests_passed' and result['passed']
                        and re.fullmatch(r'Results/Run-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}/log\.txt',
                                         str(data.get('prior_launch_log', '')))):
                    result['prior_launch_log'] = data['prior_launch_log']
                if 'tests_caught_bug' in data:
                    result['tests_caught_bug'] = data['tests_caught_bug'] is True
                if data.get('cancelled') is True and result.get('outcome') == 'interrupted':
                    result['cancelled'] = True
                if recent:
                    best = (data['created_ns'], result)
                if recent_test:
                    tested = (data['created_ns'], result, _standalone_suite(data))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    history = {}
    if best:
        history['last_run'] = best[1]
        if 'prior_launch_log' in best[1]:
            history['verification_next'] = RETRY_SCOPE
        elif (manifest_sha and other and other[1] and other[0] < best[0] and best[1]['passed']
              and tested and tested[0] == best[0] and tested[2]):
            history['incomplete_step'] = other[1]
            history['verification_next'] = (
                'Only the suite passed. Check the earlier step in incomplete_step before claiming the full task '
                'is verified. Run the required steps together on this copy if appropriate.')
        if tested and tested[0] != best[0]:
            history['last_test_run'] = tested[1]
        if (manifest_sha and tested and tested[2] and not best[1]['passed']
                and best[1].get('outcome') == 'not_started' and best[1]['commands']
                and best[1]['commands'][-1] != tested[2]):
            history['retry_check'] = dict(folder=folder, commands=[tested[2]])
            history['verification_next'] = (
                'The suite passed but the last command never started. Verification is incomplete. '
                'Run run_project with retry_check alone on this folder without repeating edits. '
                'Report the extra check separately if it remains untested.')
    return history


def passing_tests(summary):
    run = summary.get('last_test_run', summary.get('last_run', {}))
    if run.get('passed') and run.get('tests') and all(t.get('passed') and not t.get('failed') for t in run['tests']):
        return run


def last_run(w, project, folder='', manifest_sha=''):
    return run_history(w, project, folder, manifest_sha).get('last_run')
