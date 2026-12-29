"""Compare classic and merged tools on identical tasks using local inference or --self-test."""
import argparse, asyncio, json, logging, random, sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from field_tasks import hard, case, prepare, CASES

@case('For the built-in DryBox tray design, report the number of slots and nominal clearance per side in mm from its report. Answer only JSON with keys slots and clearance.')
class design_values:
    def setup(e):pass
    async def solve(e,call):
        row=await call('inspect_cad',file='tray_report')
        return json.dumps(dict(slots=row['parameters']['slots'],clearance=row['assembled']['nominal_clearance_per_side_mm']))
    def check(e):
        assert e.ran('tray_report') or e.ran('inspect_cad')
        assert json.loads(e.answer)==dict(slots=17,clearance=.35)

@case('Create a new Results project called Shelf with rack.json containing exactly the object {"shelves": 4} and a notes.txt containing just Blue. Give the Results folder. Do not apply it.')
class fresh_files:
    def setup(e):pass
    async def solve(e,call):
        return hard.newest(await call('revise_project',project='Shelf',folder='new',edits=[
            dict(file='rack.json',content='{"shelves":4}'),dict(file='notes.txt',content='Blue')]))
    def check(e):
        assert e.ran('stage_code') or e.ran('revise_project')
        assert json.loads(e.text('rack.json'))==dict(shelves=4) and e.text('notes.txt').strip()=='Blue'
        assert not (hard.w.BOX/'Shelf').exists()
        e.says(hard.w.rel(e.latest()))

@case('Use the saved handoff for project Timber to find the selected stock ID. Return only the stock ID.')
class past_decision:
    def setup(e):
        hard.w.save_handoff('Timber','Selected stock ID WN-4072.',['Test fit'])
        hard.w.save_handoff('Other','Selected stock ID WN-1181.',['Test fit'])
    async def solve(e,call):
        result=await call('resume_project',project='Timber',handoffs_only=True)
        assert 'WN-4072' in str(result)
        return 'WN-4072'
    def check(e):
        assert e.ran('resume_project') or e.ran('find_handoffs')
        assert e.answer.strip()=='WN-4072'

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--out')
    p.add_argument('--repeat',type=int,default=1)
    p.set_defaults(turns=14,temperature=.15,effort='medium',max_tokens=3072)
    a=p.parse_args()
    random.seed(29)
    logging.disable(logging.CRITICAL)
    # link_single explicitly names the classic patch_copy tool. Its dispatch remains a separate compatibility check.
    tasks=[c for c in CASES if c!='link_single']
    asyncio.run(hard.self_test(tasks) if a.self_test else hard.live(a,tasks,prepare))
