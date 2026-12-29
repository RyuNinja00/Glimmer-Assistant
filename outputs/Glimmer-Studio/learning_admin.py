"""Owner screen for everything Glimmer has learned. Not available to the model."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workshop as w
import learning


def show(data):
    if not data.get('calls'):
        print('Nothing learned yet. Use Glimmer for a while and look again.')
        return
    print(f"{data['calls']} tool calls, {data['failed']} failed, {data['repaired']} corrected automatically.")
    runs = data['run_outcomes']
    print(f"Recent project runs (up to 60 per project): {runs['total']}, {runs['failed']} failed, {runs['with_passing_tests']} with passing tests.")
    print('\nFailure rate by week, oldest first. Lower is better.')
    for row in data['by_week']:
        when = 'this week' if row['weeks_ago'] == 0 else f"{row['weeks_ago']} weeks ago"
        print(f"  {when:14} {row['failed_percent']:5}%  of {row['calls']} calls")
    if data['common_failures']:
        print('\nMost common problems')
        for row in data['common_failures'][:6]:
            print(f"  {row['times']:4}x {row['tool']}: {row['problem'][:100]}")
    for title, key, text in (('Hints that fixed tool calls', 'hints', lambda r: f"{r['tool']}: {r['hint']}"),
                             ('Learned argument names', 'aliases', lambda r: f"{r['tool']}: {r['alias']} -> {r['target']} ({r['examples']} examples, {r['used']} used, {r['failed']} failed)"),
                             ('Past project repairs', 'repairs', lambda r: f"{r['project']} ({'tested' if r['tested'] else 'suggestion'}, {r['seen']} observed, {r['helped']} helped, {r['failed']} misses): {r['error'][:70]} -> {r['change'][:90]}"),
                             ('Recipes from finished tasks', 'recipes', lambda r: f"{r['project']}: {r['goal'][:80]}"+(f" | {r['lesson'][:80]}" if r['lesson'] else ''))):
        if data[key]:
            print('\n'+title)
            for row in data[key][:15]:
                print(f"  [{row['id']}]{'' if row['active'] else ' (inactive)'} {text(row)}")


def switch(value):
    learning.SETTINGS.write_text(json.dumps({'enabled': value}, indent=2)+'\n', encoding='utf8')


def main():
    while True:
        show(learning.report())
        print(f"\nLearning is {'on' if learning.enabled() else 'off'}. Everything is stored on this PC in {learning.location().parent}")
        choice = input('Type an entry such as fix:3 to delete it, off, on, forget all, export, or Enter to close: ').strip().casefold()
        if not choice:
            return
        try:
            if choice in ('on', 'off'):
                switch(choice)
                print('Takes effect right away.')
            elif choice == 'forget all':
                if input('Delete everything learned? Type yes: ').strip().casefold() == 'yes':
                    learning.forget('all')
            elif choice == 'export':
                target = w.OUT/'Learning report.json'
                target.write_text(json.dumps(learning.report(), indent=2, ensure_ascii=False), encoding='utf8')
                print('Saved', target)
            else:
                print('Deleted.' if learning.forget(choice) else 'No such entry.')
        except (KeyError, ValueError):
            print('Not recognized.')
        print()


if __name__ == '__main__':
    main()
