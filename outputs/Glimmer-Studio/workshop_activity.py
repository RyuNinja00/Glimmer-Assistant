"""Short-lived activity for the signed-in local Workshop helper, without arguments or file names."""
import functools
import json
import threading
import time
import secrets
from contextlib import contextmanager
from contextvars import ContextVar

_lock = threading.Lock()
_active = {}
_current = ContextVar('workshop_activity', default=None)
_runs = {}
_requested = {}
_last_stop = None
_last = None
OUTCOMES = {
    'not_started': 'Command could not start', 'interrupted': 'Command interrupted',
    'no_active_tests': 'No active tests', 'tests_failed': 'Tests failed',
    'command_failed': 'Command failed', 'command_passed': 'Command completed',
    'tests_passed': 'Tests passed', 'returned': 'Tool returned', 'error': 'Tool error',
}


def observe(name, fn):
    """Use the registered name, never a name supplied by a caller."""
    @functools.wraps(fn)
    def measured(*args, **kwargs):
        global _last, _last_stop
        token = object()
        start = time.monotonic()
        with _lock:
            _active[token] = (name, start)
        state = 'error'
        interrupted = False
        binding = _current.set(token)
        try:
            result = fn(*args, **kwargs)
            state = 'returned'
            if name == 'run_project' and isinstance(result, str):
                try:
                    receipt = json.loads(result)
                    outcome = receipt.get('outcome')
                    interrupted = outcome == 'interrupted' and receipt.get('cancelled') is True
                    if outcome in OUTCOMES:
                        state = outcome
                except (ValueError, AttributeError, TypeError, RecursionError):
                    pass
            return result
        finally:
            _current.reset(binding)
            with _lock:
                end = time.monotonic()
                del _active[token]
                requested = _requested.pop(token, None)
                if requested:
                    _last_stop = (requested, interrupted, end)
                _last = (name, state, end-start, end)
    return measured


@contextmanager
def project_commands():
    """Offer cancellation only during the command phase of an observed project run."""
    token = _current.get()
    with _lock:
        if _active.get(token, (None,))[0] == 'run_project':
            _runs[token] = (secrets.token_hex(16), threading.Event())
    try:
        yield
    finally:
        with _lock:
            _runs.pop(token, None)


def cancelled():
    with _lock:
        run = _runs.get(_current.get())
        return bool(run and run[1].is_set())


def cancel(run_id):
    """One live operation only. Never accept a PID, path or command."""
    with _lock:
        for token, (ident, signal) in _runs.items():
            if ident == run_id and not signal.is_set():
                _requested[token] = ident
                signal.set()
                return True
        return False


def snapshot():
    with _lock:
        now = time.monotonic()
        active = []
        for token, (name, start) in _active.items():
            item = dict(tool=name, seconds=round(now-start, 1))
            if token in _runs:
                ident, signal = _runs[token]
                if signal.is_set():
                    item['stopping'] = True
                else:
                    item['run_id'] = ident
            active.append(item)
        last = None
        if _last and now-_last[3] < 300:
            name, state, elapsed, end = _last
            last = dict(tool=name, status=state, seconds=round(elapsed, 2), ago=int(now-end))
        result = dict(active=active, last=last)
        if _last_stop and now-_last_stop[2] < 300:
            ident, interrupted, end = _last_stop
            result['last_stop'] = dict(run_id=ident, interrupted=interrupted, ago=int(now-end))
        return result


def describe(data):
    active, last = data['active'], data['last']
    title = 'Workshop is working' if active else 'No Workshop tool running'
    lines = [f"{item['tool']}   ·   {item['seconds']:.1f} s" for item in active]
    if any(item.get('stopping') for item in active):
        lines.append('Stop requested. Check the final result.')
    if sum(item['tool'] == 'run_project' for item in active) > 1:
        lines.append('Multiple project runs are active. Stop is available for a single run.')
    if not active:
        lines.append('If you are waiting, check the chat in Unsloth Studio for a permission request or a model response.')
    if last:
        lines.extend(['', f"Last tool   ·   {last['tool']}   ·   {last['ago']} s ago",
                      f"{OUTCOMES[last['status']]} in {last['seconds']:.2f} s"])
    return title, '\n'.join(lines)


def window():
    import sys
    from pathlib import Path
    import tkinter as tk
    from tkinter import messagebox
    from queue import Queue, Empty
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bridge
    app = tk.Tk()
    app.title('Glimmer Workshop activity')
    app.configure(bg='white')
    title = tk.Label(app, text='Checking Workshop…', bg='white', fg='#0d586e',
                     font=('Segoe UI', 16, 'bold'), anchor='w')
    title.pack(fill='x', padx=22, pady=(20, 8))
    body = tk.Label(app, bg='white', fg='#192f41', font=('Segoe UI', 11), justify='left',
                    anchor='nw', wraplength=460, height=8)
    body.pack(fill='both', expand=True, padx=22)
    target = None
    requested_run = None
    sending = False
    notice = tk.Label(app, bg='white', fg='#355567', font=('Segoe UI', 10), wraplength=455)
    notice.pack(fill='x', padx=22)

    def stop():
        nonlocal sending
        selected = target
        if not selected or sending:
            return
        sending = True
        button.configure(state='disabled')
        if not messagebox.askyesno('Stop this project run?',
                'Stop the running project command and skip the remaining steps? '
                'Files already written and changes outside the test copy may remain.', parent=app, default='no'):
            sending = False
            return
        reply = Queue(maxsize=1)

        def send():
            try:
                requested = bridge.stop_run(selected)
                reply.put((requested, 'Stop requested. Check the result.' if requested
                           else 'That command is no longer available to stop.'))
            except Exception:
                reply.put((False, 'Could not confirm the stop. Check the activity and test log.'))

        def received():
            nonlocal sending, requested_run
            try:
                requested, result = reply.get_nowait()
            except Empty:
                app.after(100, received)
                return
            requested_run = selected if requested else None
            notice.configure(text=result)
            sending = False

        threading.Thread(target=send, daemon=True).start()
        received()

    def restart():
        restart_button.configure(state='disabled')
        reply = Queue(maxsize=1)
        def attempt():
            try:
                # launch verifies an existing instance and never terminates an active helper.
                bridge.launch()
                reply.put('Workshop is available. Retry the interrupted task manually.')
            except Exception:
                reply.put('Unable to start Workshop. Check work/studio-install/helper.log.')
        def finished():
            try:
                notice.configure(text=reply.get_nowait())
            except Empty:
                app.after(100, finished)
                return
            restart_button.configure(state='normal')
        threading.Thread(target=attempt,daemon=True).start()
        finished()

    restart_button = tk.Button(app, text='Restart unavailable helper', command=restart,
                               font=('Segoe UI', 10), padx=12, pady=4)
    button = tk.Button(app, text='Stop project run', command=stop, state='disabled',
                       font=('Segoe UI', 10), padx=12, pady=4)
    button.pack(anchor='w', padx=22, pady=10)
    tk.Label(app, text='Stop is available while a project command runs. Closing this window leaves tasks running.',
             bg='#edf4f6', fg='#355567', font=('Segoe UI', 10), wraplength=460, padx=22, pady=12).pack(fill='x')
    updates = Queue(maxsize=1)

    def fetch():
        try:
            data = bridge.activity()
            projects = [item for item in data['active'] if item['tool'] == 'run_project']
            selected = projects[0].get('run_id') if len(projects) == 1 else None
            updates.put((*describe(data), selected, data.get('last_stop')))
        except Exception:
            updates.put(('Activity unavailable', 'Start Glimmer Workshop or check that the updated helper is running.', None, None))

    def refresh():
        threading.Thread(target=fetch, daemon=True).start()
        poll()

    def poll():
        nonlocal target, requested_run
        try:
            heading, detail, selected, stopped = updates.get_nowait()
        except Empty:
            app.after(100, poll)
            return
        if heading=='Activity unavailable':
            restart_button.pack(anchor='w', padx=22, pady=6, before=button)
        else:
            restart_button.pack_forget()
        title.configure(text=heading)
        if requested_run and stopped and requested_run == stopped['run_id']:
            notice.configure(text='Project run interrupted. Check the saved log.' if stopped['interrupted']
                             else 'The stop was not confirmed. Check the final result.')
            requested_run = None
        elif selected and selected != target and not requested_run:
            notice.configure(text='')
        target = selected
        button.configure(state='normal' if selected and not sending else 'disabled')
        body.configure(text=detail, height=max(8, detail.count('\n')+3))
        app.after(1500, refresh)

    refresh()
    app.mainloop()


if __name__ == '__main__':
    window()
