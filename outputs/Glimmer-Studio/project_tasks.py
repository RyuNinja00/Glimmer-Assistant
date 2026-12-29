"""One plan per project, saved on disk so a long job survives a full context or a new chat.

Only tool results and text the assistant passes in are stored. Chats are never read.
"""
import json, os, tempfile, threading, time
from pathlib import Path

LOCK = threading.RLock()
w = None
MAX_EVENTS = 40


def _path(project):
    folder = w.OUT.parent/'Tasks'
    if folder.exists() or folder.is_symlink():
        w.owned(folder)
    p = folder/(w.digest(w.clean(project.strip()).casefold().encode())+'.json')
    if p.exists() or p.is_symlink():
        w.check(p.is_file() and p.resolve() == p and p.stat().st_nlink == 1 and p.stat().st_size < 256000,
                'Invalid task file')
    return p


def load(project):
    p = _path(project)
    blank = dict(project=w.clean(project.strip()), goal='', steps=[], notes=[], blocker='', finished=False, events=[], applied_backups=[])
    if not p.exists():
        return blank
    data = json.loads(p.read_bytes())
    w.check(isinstance(data, dict) and str(data.get('project', '')).casefold() == project.strip().casefold(),
            'Task record does not match this project')
    return {**blank, **data}


def store(project, data):
    p = _path(project)
    p.parent.mkdir(exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=p.parent, delete=False)
    try:
        with handle:
            handle.write(w.js(data).encode('utf8'))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(handle.name, p)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def _next(data):
    if data['finished'] or not data['goal']:
        return None
    if not data['steps']:
        return 'No steps recorded. Add steps or verify the goal before finishing.'
    for number, step in enumerate(data['steps'], 1):
        if not step['done']:
            return f"Step {number} of {len(data['steps'])}: {step['text']}"
    return 'All steps are done. Check the goal is met, then call track_task with finish=true.'


def _stage_record(project, folder):
    parts = w.parts(folder)
    w.check(len(parts) == 2 and parts[0] == 'Results' and parts[1].startswith('Code-'), 'Invalid stage')
    root = w.owned(w.owned(w.OUT)/parts[1])
    record = w.load_record(root)
    w.check(record and record['kind'] == 'Code' and record['project'].casefold() == project.casefold(),
            'Invalid project')
    return root, record


def _newer_stage(project, tested, recent):
    """Only compare recorded copies of the same source. A retry is not a new revision."""
    if not recent or recent == tested:
        return
    try:
        _, old = _stage_record(project, tested)
        root, new = _stage_record(project, recent)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return  # A stale pointer must not hide the next step in an open plan.
    if new['created_ns'] > old['created_ns'] and (new.get('source') == tested or
            (old.get('origin') and new.get('origin') == old['origin'])):
        return w.rel(root)


def awaiting_retry(project, folder):
    """A hint to check the actual logs. Never use it as evidence of a result."""
    try:
        with LOCK:
            return folder in load(project).get('retry_folders', [])
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def follow(project, event, *, applied_backup='', undone_backup='', staged_folder='', tested_folder='', retry=False):
    """Log one tool result. Returns the next planned step, if a plan is open. Never breaks the tool."""
    try:
        with LOCK:
            data = load(project)
            if tested_folder and (retry or data.get('retry_folders')):
                # No commands or arguments. Other folders can have independent retries.
                pending = data.get('retry_folders', [])
                pending = [x for x in pending if x != tested_folder] if isinstance(pending, list) else []
                if retry:
                    pending.append(tested_folder)
                data['retry_folders'] = pending[-MAX_EVENTS:]
            # These receipts come from apply_project, not a model's notes.
            if staged_folder:
                # Independent of a plan. Never turn this hint into evidence for a new goal.
                data['recent_stage'] = staged_folder
                if data['goal'] and not data['finished']:
                    data['latest_stage'] = staged_folder
            receipts = data['applied_backups']
            if applied_backup and data['goal'] and not data['finished']:
                receipts.append(dict(backup=applied_backup, undone=False))
            if undone_backup:
                for receipt in receipts:
                    if receipt['backup'] == undone_backup:
                        receipt['undone'] = True
            data['events'] = (data['events']+[[time.strftime('%Y-%m-%d %H:%M'), w.redact(str(event))[:240]]])[-MAX_EVENTS:]
            store(project, data)
            step = _next(data)
            result = dict(task_next=step) if step else {}
            if tested_folder:
                newer = _newer_stage(project, tested_folder, data.get('recent_stage') or data.get('latest_stage'))
                if newer:
                    result['newer_stage'] = newer
            return result
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def delivery(project, data):
    """Check the latest staged folder from this plan, independent of model-written notes."""
    if not data.get('latest_stage'):
        return {}
    try:
        root, record = _stage_record(project, data['latest_stage'])
        state = w.latest_summary(root, record)
        result = dict(folder=state['folder'], integrity=state['integrity'])
        run = state.get('last_run')
        tests = state.get('last_test_run', run)
        if run:
            result['last_command_passed'] = run['passed']
            if run.get('outcome'):
                result['last_outcome'] = run['outcome']
            if 'prior_launch_log' in run:
                result.update(verification='suite_only', prior_launch_log=run['prior_launch_log'],
                              verification_next=state['verification_next'])
            if 'incomplete_step' in state:
                result.update(verification='suite_only', incomplete_step=state['incomplete_step'],
                              verification_next=state['verification_next'])
            if run.get('cancelled'):
                result.update(verification='interrupted', cancelled=True)
        elif state['integrity'] == 'recorded files match':
            result['last_outcome'] = 'no_recorded_run'
        if tests and tests.get('tests'):
            result['test_run_passed'] = bool(w.project_run.passing_tests(state))
            result['test_log'] = tests['log']
            if tests is not run:
                result['earlier_test_run'] = True
        if 'retry_check' in state:
            result.update(verification='incomplete', retry_check=state['retry_check'],
                          verification_next=state['verification_next'])
        if state['browser_tests']:
            result['browser_check_passed'] = state['browser_tests'][0]['passed']
        return dict(latest_stage=result)
    except (ValueError, TypeError, OSError, KeyError, AttributeError):
        return dict(latest_stage=dict(integrity='Unavailable. Check the project before reporting success.'))


def summary(project):
    try:
        data = load(project)
    except (OSError, ValueError, TypeError, KeyError):
        return dict(error='Saved task could not be read')
    out = {}
    if data['goal']:
        out.update(goal=data['goal'], finished=data['finished'], next=_next(data),
                   steps=[('[x] ' if s['done'] else '[ ] ')+s['text'] for s in data['steps']],
                   notes=data['notes'][-4:])
        if data['blocker']:
            out['blocker'] = data['blocker']
    if data['events']:
        out['recent_activity'] = [' '.join(e) for e in data['events'][-4:]]
    return out


def open_names():
    folder = w.OUT.parent/'Tasks'
    names = []
    try:
        for p in sorted(folder.glob('*.json'), key=lambda x: -x.stat().st_mtime_ns)[:200]:
            data = json.loads(p.read_bytes())
            if data.get('goal') and not data.get('finished'):
                names.append(w.clean(data['project']))
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    return names


def register(workshop):
    global w
    w = workshop

    @w.tool(write=True)
    def track_task(project: str, goal: str = '', steps: list[str] = [], done: list[int] = [], note: str = '',
                   blocker: str = '', finish: bool = False, lesson: str = '') -> str:
        """Save goal and steps across chats. Pass done numbers and evidence in note. blocker "none" clears it. Close with finish=true and lesson. For read-only status use resume_project."""
        project = w.clean(project.strip())
        clip = lambda v, n: w.redact(' '.join(str(v).split()))[:n]
        evidence = {}
        with LOCK:
            data = load(project)
            examples = w.learning.similar(project, goal) if goal.strip() else []
            changed = bool(goal.strip() or steps or done or note.strip() or blocker.strip() or finish)
            same = (not data['finished'] and bool(data['goal'])
                    and ' '.join(goal.split()) == data['goal'] and len(data['goal']) < 500
                    and w.HIDDEN not in data['goal'])
            parked = None
            if goal.strip() and not same:
                w.check(len(steps) <= 15, 'Use at most 15 steps')
                if data['goal'] and not data['finished']:
                    parked = dict(data)
                data.update(goal=clip(goal, 500), steps=[], notes=[], blocker='', finished=False, started=time.time(), applied_backups=[], latest_stage='')
            w.check(not steps or data['goal'], 'Give a goal with the steps')
            if steps:
                w.check(len(steps) <= 15 and all(str(s).strip() for s in steps), 'Use 1 to 15 short steps')
                kept = {s['text'] for s in data['steps'] if s['done']}
                data['steps'] = [dict(text=clip(s, 240), done=clip(s, 240) in kept) for s in steps]
            if done or note.strip() or blocker.strip() or finish:
                w.check(data['goal'], 'No plan for this project yet. Start with goal and steps')
            for number in done:
                w.check(1 <= number <= len(data['steps']), f"Step {number} does not exist. This plan has {len(data['steps'])} steps")
                data['steps'][number-1]['done'] = True
            if note.strip():
                data['notes'] = (data['notes']+[clip(note, 400)])[-20:]
            if blocker.strip():
                data['blocker'] = '' if blocker.strip().casefold() in ('none', 'clear', 'resolved') else clip(blocker, 300)
            if finish:
                left = [n for n, s in enumerate(data['steps'], 1) if not s['done']]
                w.check(not left, f'Steps {left} are not marked done. Finish them, or pass revised steps that match the work')
                data['finished'] = True
                evidence = delivery(project, data)
                w.learning.finished(project, data['goal'], [s['text'] for s in data['steps']], lesson,
                                    data.get('started'), data['applied_backups'], evidence.get('latest_stage'))
            if parked:
                folder = _path(project).parent / 'Parked'
                folder.mkdir(exist_ok=True)
                w.owned(folder)
                target = folder / (_path(project).stem + '-' + str(time.time_ns()) + '.json')
                with target.open('xb') as handle:
                    handle.write(w.js(parked).encode())
                    handle.flush()
                    os.fsync(handle.fileno())
                evidence['parked_plan'] = target.relative_to(w.OUT.parent).as_posix()
                evidence['parked_goal'] = parked['goal']
            if changed:
                store(project, data)
        found = summary(project)
        if examples:
            found['similar_finished_work'] = examples
        return w.js(dict(project=project, saved=changed, **evidence, **(found or dict(status='No plan yet. Start with goal and steps.'))))
    # follow, summary and open_names are used by the other tools through this module.
    return track_task
