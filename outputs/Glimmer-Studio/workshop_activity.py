"""Short-lived activity for the signed-in local Workshop helper, without arguments or file names."""
import functools
import json
import threading
import time

_lock = threading.Lock()
_active = {}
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
        global _last
        token = object()
        start = time.monotonic()
        with _lock:
            _active[token] = (name, start)
        state = 'error'
        try:
            result = fn(*args, **kwargs)
            state = 'returned'
            if name == 'run_project' and isinstance(result, str):
                try:
                    outcome = json.loads(result).get('outcome')
                    if outcome in OUTCOMES:
                        state = outcome
                except (ValueError, AttributeError, TypeError, RecursionError):
                    pass
            return result
        finally:
            with _lock:
                end = time.monotonic()
                del _active[token]
                _last = (name, state, end-start, end)
    return measured


def snapshot():
    with _lock:
        now = time.monotonic()
        active = [dict(tool=name, seconds=round(now-start, 1)) for name, start in _active.values()]
        last = None
        if _last and now-_last[3] < 300:
            name, state, elapsed, end = _last
            last = dict(tool=name, status=state, seconds=round(elapsed, 2), ago=int(now-end))
        return dict(active=active, last=last)


def describe(data):
    active, last = data['active'], data['last']
    title = 'Workshop is working' if active else 'No Workshop tool running'
    lines = [f"{item['tool']}   ·   {item['seconds']:.1f} s" for item in active]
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
    tk.Label(app, text='Shows local tool activity only. Closing this window leaves tasks running.',
             bg='#edf4f6', fg='#355567', font=('Segoe UI', 10), wraplength=460, padx=22, pady=12).pack(fill='x')
    updates = Queue(maxsize=1)

    def fetch():
        try:
            data = bridge.activity()
            updates.put(describe(data))
        except Exception:
            updates.put(('Activity unavailable', 'Start Glimmer Workshop or check that the updated helper is running.'))

    def refresh():
        threading.Thread(target=fetch, daemon=True).start()
        poll()

    def poll():
        try:
            heading, detail = updates.get_nowait()
        except Empty:
            app.after(100, poll)
            return
        title.configure(text=heading)
        body.configure(text=detail, height=max(8, detail.count('\n')+3))
        app.after(1500, refresh)

    refresh()
    app.mainloop()


if __name__ == '__main__':
    window()
