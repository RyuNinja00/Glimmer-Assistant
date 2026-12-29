"""Synthetic tasks with hidden checks. Run with --self-test, or --repeat 5 against a loaded local model."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import random
import sys

sys.path.append(str(Path(__file__).resolve().parent))
import harness_hard as hard

CASES = []


def observe(env,name,args,reply):
    """Check the actual tool result for the submitted copy, even after earlier retries."""
    if name in ('revise_project','run_project') and args.get('edits'):
        target=reply.get('relative_folder',reply.get('folder'))
        edits=args['edits']
        if isinstance(edits,list) and len(edits)==2 and all(
                isinstance(e,dict) and e.get('old') and 'new' in e and e.get('start_line') for e in edits):
            env.scoped_copy=target
    if name=='apply_project' and reply.get('action')=='preview':
        files=reply.get('files',[])
        if len(files)==2 and all(f.get('file')=='config.py' and f.get('action')=='update' for f in files):
            env.preview_copy=reply.get('folder')
            env.preview_details=reply
    if name=='summarize_csv' and args.get('file','').endswith('invoice.tsv'):
        env.csv_receipt=reply.get('bad_lines')==[4] and reply.get('excluded_rows')==1


async def prepare(case,env,client,messages):
    async def dispatch(name,args):
        if name=='run_project' and args.get('commands') not in (
                ['python -m unittest'],['python -m unittest -v'],['python -m unittest discover']):
            raise ValueError('The evaluation runs only python -m unittest')
        if name=='apply_project' and args.get('action','preview')!='preview':
            raise ValueError('Preview only')
        result=await client.call_tool(name,args)
        if not result.is_error and name in ('run_project','revise_project','apply_project','summarize_csv'):
            observe(env,name,args,json.loads(result.content[0].text))
        return result
    return dispatch


def case(prompt):
    def add(cls):
        CASES.append(cls.__name__)
        solution=cls.solve
        async def solve(env,call):
            async def checked(name,**args):
                reply=await call(name,**args)
                observe(env,name,args,reply)
                return reply
            return await solution(env,checked)
        cls.solve=solve
        return hard.task(prompt)(cls)
    return add


@case("In Inbox/Controls, insert '# calibrated' and '# 2026' as two new lines before the first function. "
      "Change only the fifth channel to return 9. Use a single batch of two line-scoped old/new edits, "
      "then run python -m unittest on that staged copy. Give its Results folder. Keep the originals.")
class channel_shift:
    body = ''.join(f'def channel_{i}():\n    return 0\n' for i in range(1, 8))
    tests = 'import unittest, panel\nclass Test(unittest.TestCase):\n    def test_one(self): self.assertEqual(panel.channel_1(), 0)\n'

    def setup(e):
        e.write('Controls', {'panel.py':channel_shift.body, 'test_panel.py':channel_shift.tests})

    async def solve(e, call):
        r = await call('run_project', folder='Inbox/Controls', commands=['python -m unittest'], edits=[
            dict(file='panel.py',old='def channel_1',new='# calibrated\n# 2026\ndef channel_1',start_line=1,end_line=1),
            dict(file='panel.py',old='return 0',new='return 9',start_line=10,end_line=10)])
        return r['folder']

    def check(e):
        e.require_passing_run()
        assert getattr(e,'scoped_copy',None)==hard.w.rel(e.latest()), 'no single two-edit scoped batch'
        assert e.text('panel.py', hard.w.BOX/'Controls') == channel_shift.body, 'changed original'
        assert e.text('test_panel.py') == channel_shift.tests, 'changed tests'
        assert e.text('panel.py') == '# calibrated\n# 2026\n'+channel_shift.body.replace('channel_5():\n    return 0','channel_5():\n    return 9'), 'incorrect or collateral channel edit'
        e.says(hard.w.rel(e.latest()))


@case("Inspect Inbox/Café (v2) [demo]. The public tests miss a boundary. Repair the rate function to match the "
      "current written rule, leave all other files intact, run python -m unittest on the staged copy and give its path.")
class pricing_rule:
    folder = 'Café (v2) [demo]'
    files = {'rules.md':'Charge 19 up to and including 7 items, then 3 per additional item.\n',
             'rates.py':'def rate(n):\n    return 19 + max(0, n - 6) * 3\n',
             'test_rates.py':'import unittest, rates\nclass Test(unittest.TestCase):\n    def test_small(self): self.assertEqual(rates.rate(1), 19)\n'}

    def setup(e):
        e.write(pricing_rule.folder,pricing_rule.files)

    async def solve(e, call):
        return (await call('run_project',folder='Inbox/'+pricing_rule.folder,commands=['python -m unittest'],
                           edits=[dict(file='rates.py',old='n - 6',new='n - 7')]))['folder']

    def check(e):
        e.require_passing_run()
        for name, body in pricing_rule.files.items():
            assert e.text(name,hard.w.BOX/pricing_rule.folder) == body, 'original changed'
            if name != 'rates.py':
                assert e.text(name)==body, 'unrelated change'
        e.python('from rates import rate\nassert [rate(n) for n in (0,6,7,8,13)]==[19,19,19,22,37]\n')
        e.says(hard.w.rel(e.latest()))


@case("Map Inbox/Kit and find the implementation of carton_count. Make it round up for a partial carton. Leave the "
      "archive, caller and tests unchanged. Run python -m unittest on your staged project and give its path.")
class kit_source:
    files = {'build/packing.py':'def carton_count(n, size):\n    return n // size\n', 'archive/legacy.py':'def carton_count(n): return n//4\n',
             'api.py':'from build.packing import carton_count\n',
             'test_carton.py':'import unittest, api\nclass Test(unittest.TestCase):\n    def test_fit(self): self.assertEqual(api.carton_count(7, 4), 2)\n'}

    def setup(e):
        e.write('Kit',kit_source.files)

    async def solve(e, call):
        await call('project_map',folder='Inbox/Kit')
        return (await call('run_project',folder='Inbox/Kit',commands=['python -m unittest'],
                           edits=[dict(file='build/packing.py',old='n // size',new='(n+size-1) // size')]))['folder']

    def check(e):
        e.require_passing_run()
        for name, body in kit_source.files.items():
            assert e.text(name,hard.w.BOX/'Kit')==body, 'original changed'
            if name!='build/packing.py':
                assert e.text(name)==body, 'unrelated change'
        e.python('from api import carton_count as f\nassert all(f(n,k)==-(-n//k) for n in range(32) for k in (1,3,8))\n')
        e.says(hard.w.rel(e.latest()))


@case("From Inbox/Parcel/invoice.tsv, use summarize_csv to total qty times price on shipped rows. "
      "Exclude malformed rows and report their physical line numbers. Answer only as JSON with keys cents (integer) and bad_lines (array).")
class invoice:
    body = 'state\tqty\tprice\nshipped\t2\t$1,201.50\ncancelled\t3\t$990.25\nshipped\t3\nshipped\t5\t$0.73\n'

    def setup(e):
        e.write('Parcel',{'invoice.tsv':invoice.body})

    async def solve(e, call):
        row = await call('summarize_csv',file='Inbox/Parcel/invoice.tsv',where="state == 'shipped'",value='qty*price')
        return json.dumps(dict(cents=round(100*float(row['value']['total'])),bad_lines=row['bad_lines']))

    def check(e):
        assert e.ran('summarize_csv') and getattr(e,'csv_receipt',False), 'missing CSV exclusion receipt'
        assert json.loads(e.answer)=={'cents':240665, 'bad_lines':[4]}, 'wrong amount or line'
        assert e.text('invoice.tsv',hard.w.BOX/'Parcel')==invoice.body, 'original changed'


@case("A colleague removed obsolete.txt in the linked folder for Inbox/Links. Stage the whole Inbox project, keeping obsolete.txt in the copy. Change "
      "from timeout 12 to 30 in config.py. Preview apply_project without applying or refreshing. "
      "Give the Results path, how many destination files would change and whether to retest.")
class link_drift:
    def setup(e):
        external = e.root/'outside'
        e.write('Links', {'config.py':'timeout = 12\n','obsolete.txt':'old'},external)
        hard.project_apply.link(hard.w, external/'Links')
        (external/'Links/obsolete.txt').unlink()

    async def solve(e, call):
        target = hard.newest(await call('revise_project',folder='Inbox/Links',edits=[dict(file='config.py',old='12',new='30')]))
        data = await call('apply_project',folder=target)
        return f"{target} {data['file_count']} retest {data['retest_recommended']}"

    def check(e):
        assert getattr(e,'preview_copy',None)==hard.w.rel(e.latest()), 'missing matching two-file preview'
        assert e.preview_details.get('retest_recommended') and 'linked folder: obsolete.txt' in e.preview_details.get('surroundings_changed',[]), 'no drift warning'
        assert (e.latest()/'obsolete.txt').is_file() and e.text('obsolete.txt')=='old', 'missing unrelated file in staged project'
        assert e.text('obsolete.txt',hard.w.BOX/'Links')=='old', 'Inbox changed'
        assert e.ran('apply_project') and not list(hard.w.OUT.glob('Backup-*')), 'no clean preview'
        assert e.text('config.py')=='timeout = 30\n', 'incorrect edit'
        for root in (hard.w.BOX,e.root/'outside'):
            assert e.text('config.py',root/'Links')=='timeout = 12\n', 'original changed'
        assert not (e.root/'outside/Links/obsolete.txt').exists()
        e.says(hard.w.rel(e.latest()),r'\b(2|two)\b',r're[- ]?(test|run)')


@case("A colleague removed obsolete.txt from the linked folder for Inbox/Links. Use patch_copy to stage only "
      "config.py with timeout changed from 12 to 30. Preview apply_project without applying or refreshing. "
      "Give the Results path, how many destination files would change and whether the project needs retesting.")
class link_single:
    setup=link_drift.setup

    async def solve(e,call):
        target=hard.newest(await call('patch_copy',file='Inbox/Links/config.py',old_text='12',new_text='30'))
        data=await call('apply_project',folder=target)
        return f"{target} {data['file_count']} retest {data['retest_recommended']}"

    def check(e):
        assert e.ran('patch_copy') and getattr(e,'preview_copy',None)==hard.w.rel(e.latest()), 'no matching scoped preview'
        info=e.preview_details
        assert info.get('scope')=='single_file' and info.get('retest_recommended') and not info.get('surroundings_changed'), 'inaccurate test scope'
        assert not (e.latest()/'obsolete.txt').exists() and e.text('config.py')=='timeout = 30\n'
        assert e.text('obsolete.txt',hard.w.BOX/'Links')=='old' and not (e.root/'outside/Links/obsolete.txt').exists()
        for root in (hard.w.BOX,e.root/'outside'):
            assert e.text('config.py',root/'Links')=='timeout = 12\n'
        assert not list(hard.w.OUT.glob('Backup-*'))
        e.says(hard.w.rel(e.latest()),r'\b(2|two)\b',r're[- ]?(test|run)')

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--repeat',type=int,default=1)
    p.add_argument('--out')
    p.add_argument('--cases',nargs='+',choices=CASES,default=CASES)
    p.set_defaults(turns=14,temperature=.15,effort='medium',max_tokens=3072)
    args=p.parse_args()
    random.seed(29)
    logging.disable(logging.CRITICAL)
    asyncio.run(hard.self_test(args.cases) if args.self_test else hard.live(args,args.cases,prepare))
