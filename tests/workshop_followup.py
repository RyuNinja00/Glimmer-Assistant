"""Offline follow-up regressions. Exercise MCP through the same path as the local model."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_rc3 import Workspace, w, project_run
import project_rag
import research_tools


class WorkshopFollowup(Workspace):
    def test_synthetic_review_only(self):
        import training_examples as examples
        from types import SimpleNamespace
        output = self.root/'Training examples'
        self.project('Private', {'stock.csv': 'private contents'})
        examples.main([],destination=output)
        self.assertFalse(output.exists())
        with patch('builtins.input',side_effect=['', 'SAVE','SAVE']), patch('builtins.print'), \
             patch.object(examples.secrets, 'randbelow', side_effect=[1, 2, 1151999]):
            examples.main(['--collect'],destination=output)
            self.assertFalse(output.exists())
            for _ in range(2):
                examples.main(['--collect'],destination=output)
        rows = [json.loads(p.read_bytes()) for p in output.glob('*.jsonl')]
        self.assertEqual(len(rows),2)
        self.assertEqual({row['calls'][0]['tool'] for row in rows}, {'calculate','summarize_csv'})
        for term in ['private contents',str(self.root),'reasoning','token']:
            self.assertNotIn(term, str(rows))
        self.assertEqual(w.BOX, self.root/'Inbox')
        with patch.object(w.server,'call_tool',return_value=SimpleNamespace(is_error=False,content=[SimpleNamespace(text='{"result":-1}')])), \
             patch.object(examples.secrets,'randbelow',return_value=1), self.assertRaisesRegex(ValueError,'Synthetic check'):
            examples.main(['--collect'],destination=output)
        self.assertEqual(len(list(output.iterdir())), 2)

    def test_scripted_parts(self):
        import math
        cases = [
            ('w=50\nresult=cq.Workplane("XY").box(w,30,6).edges("|Z").fillet(4).faces(">Z").workplane().pushPoints([(-w/4,0),(w/4,0)]).hole(4)',
             [50,30,6], (50*30-(4-math.pi)*16-2*math.pi*4)*6),
            ('cq.Workplane("XY").circle(10).extrude(12).faces(">Z").workplane().hole(8)',
             [20,20,12], math.pi*84*12),
            ('cq.Workplane("XY").box(40,25,8).edges("|Z").chamfer(1).faces(">Z").workplane().rect(30,15).cutBlind(-3)',
             [40,25,8], (40*25-2)*8-30*15*3)]
        for script, ext, volume in cases:
            result = self.ok('build_cad',kind='part',parameters=dict(script=script,bed_mm=[45,40,12]))
            report = result['verified']['part']
            self.assertEqual(report['step']['extents'],ext)
            self.assertAlmostEqual(report['step']['volume'],volume,delta=.02)
            for fmt in ('stl','3mf'):
                self.assertTrue(report[fmt]['watertight'])
                self.assertAlmostEqual(report[fmt]['volume'],volume,delta=volume*.002)
            self.assertEqual(report['bed']['fits_as_oriented'],ext[0]<=45)
            self.assertTrue((self.root/result['preview_images'][0]).is_file())
            model = Path(result['folder'])/'part.3mf'
            self.assertTrue(model.is_file())
            def integrity():
                return self.ok('resume_project',project=result['project'])['latest']['integrity']
            self.assertEqual(integrity(),'recorded files match')
        model.write_bytes(b'changed')
        self.assertIn('changed',integrity())
        for script, why in [
            ('cq.Workplane("XY").box(4,4,4).val()', 'Unsupported operation'),
            ('cq.Workplane("XY").box(5,5,2).faces(">Z").workplane().pushPoints([(0,0),(10,0)]).hole(1)','missed the part'),
            ('import os\nresult=cq.Workplane("XY").box(3,3,3)','numeric dimensions'),
            ('cq.Workplane("XY").box(3,3,3).edges("|Z").fillet(20)','Step 3 fillet')]:
            self.fails('build_cad',why,kind='part',parameters=dict(script=script))
        self.assertEqual(len(list(w.OUT.iterdir())),3)

    def test_missing_screenshot_keeps_page_evidence_separate(self):
        from types import SimpleNamespace
        row = self.ok('stage_code',files={'index.html':'<!doctype html><html><head><title>Shot</title></head><body>Hello</body></html>'})
        screens = [dict(width=n,passed=True) for n in (360,390,1280)]
        screens[1]['screenshot_error']='Screenshot timed out'
        screens[2]['_screenshot_b64']='bad base64'
        fake = SimpleNamespace(returncode=0,stdout=json.dumps(screens).encode(),stderr=b'')
        with patch.object(w.subprocess, 'run',return_value=fake):
            result = self.ok('test_page',file=row['relative_folder']+'/index.html',screenshots=True)
        self.assertTrue(result['passed'])
        self.assertFalse(result['screenshots_complete'])
        self.assertEqual(result['missing_screenshot_widths'],[390,1280])
        self.assertEqual(result['screenshots'],[])
        self.assertIn('timed out',result['screens'][1]['screenshot_error'])
        self.assertIn('PNG',result['screens'][2]['screenshot_error'])
        self.assertEqual(result['visually_verified_count'],0)

    def test_alias_and_notice_before_result(self):
        self.project('Test', {'a.txt': ''.join(f'{n}\n' for n in range(1, 206))})
        row = self.ok('read_file', file='Inbox/Test/a.txt', start_line=200, end_line=200, colour='secret-value')
        self.assertEqual(row['lines'], ['200: 200'])
        self.assertEqual(next(iter(row)), 'ignored_arguments')
        self.assertEqual(row['ignored_arguments'], ['colour'])
        self.assertNotIn('secret-value', str(row))
        row = self.ok('read_file', file='Inbox/Test/a.txt', first_line=2, start_line=3)
        self.assertEqual(row['lines'][0], '2: 2')
        self.assertIn('start_line', row['ignored_arguments'])
        error = self.fails('track_task', 'extra_field', 'Nothing executed', 'Accepted fields', project='Test', goal='Plan', extra_field='secret-value')
        self.assertNotIn('secret-value', error)
        self.assertNotIn('Test', w.tasks.open_names())
        self.assertTrue(self.ok('track_task', project_name='Test', goal='Plan')['saved'])

    def test_unknown_fields_stop_writes_before_dispatch(self):
        self.project('Test', {'a.py': 'x=1'})
        with patch.object(project_run,'run_steps') as run:
            self.fails('run_project', 'time_limit', cwd='Inbox/Test', command='python --version', time_limit=1)
            run.assert_not_called()
        self.fails('stage_code','overwrite',files={'a.py':'x=2'},overwrite=False)
        self.fails('patch_copy','path',file='Inbox/Test/a.py',path='different',old='1',new='2')
        self.assertFalse(list(w.OUT.iterdir()))

    def test_store_and_directory_aliases(self):
        with patch.object(research_tools, 'discover', return_value={}) as find, \
             patch.object(research_tools, 'publish', return_value='{}'):
            self.ok('shop_compare', query='bolts', domains=['example.org'])
            self.assertEqual(find.call_args.args[2], ['example.org'])
        self.project('Target', {'main.py': 'print(123)'})
        self.assertTrue(self.ok('run_project', cwd='Inbox/Target', commands=['python --version'])['passed'])

    def test_plan_updates_and_parking(self):
        self.ok('track_task', project='Job', goal='Build it', steps=['Draft', 'Test'], done=[1], note='old')
        start = w.tasks.load('Job')['started']
        row = self.ok('track_task', project='Job', goal=' Build   it ', note='new')
        self.assertIn('Step 2', row['next'])
        self.assertEqual(row['notes'], ['old', 'new'])
        self.assertEqual(w.tasks.load('Job')['started'], start)
        self.fails('track_task', 'not marked done', project='Job', finish=True)
        row = self.ok('track_task', project='Job', goal='Different job')
        self.assertNotIn('All steps are done', row['next'])
        self.assertIn('parked_plan', row)
        path = self.root / row['parked_plan']
        self.assertEqual(json.loads(path.read_bytes())['notes'], ['old','new'])
        self.assertEqual(w.tasks.open_names(), ['Job'])

    def test_capacity_precedes_execution(self):
        self.project('Cap', {'f.py': 'x=2'})
        with patch.object(w, 'MAX_RESULTS', 1), patch.object(project_run, 'run_steps', return_value=[]) as run:
            self.fails('run_project', 'archive older ones', folder='Inbox/Cap', commands=['python --version'],
                       edits=[dict(file='f.py', old='2', new='3')])
            run.assert_not_called()
            self.assertFalse(list(w.OUT.iterdir()))

    def test_warn_and_archive_at_capacity(self):
        with patch.object(w, 'WARN_RESULTS', 2), patch.object(w, 'MAX_RESULTS', 2):
            self.assertNotIn('results_warning',self.ok('stage_code',files={'a.py':'x=1'}))
            self.assertIn('Archive results.cmd', self.ok('stage_code',files={'a.py':'x=2'})['results_warning'])
            with patch.object(project_run,'run_steps') as run:
                self.project('Limit',{'a.py':'x=1'})
                self.fails('run_project','archive older ones',folder='Inbox/Limit',commands=['python --version'])
                run.assert_not_called()

    def test_public_reference_policy_identifies_local_filter(self):
        for url in ['https://docs.djangoproject.com/en/5.2/ref/contrib/admin/',
                    'https://github.com/actions/checkout','https://docs.stripe.com/checkout/quickstart',
                    'https://docs.aws.amazon.com/cli/latest/reference/login/',
                    'https://docs.aws.amazon.com/cli/latest/reference/login/index.html']:
            self.assertEqual(research_tools.safe(url), url)
            for suffix in ['?action=go', '/buy-now', '?q=test']:
                with self.assertRaises(ValueError):
                    research_tools.safe(url+suffix)
        for url in ['https://github.com.other.org/actions/checkout','https://github.com/actions/%63heckout',
                    'https://docs.stripe.com/checkout/other', 'https://docs.djangoproject.com/en/5.2/admin/',
                    'https://sample.org/login','https://sample.org/checkout']:
            with self.assertRaisesRegex(ValueError, 'Workshop local URL filter'):
                research_tools.safe(url)
        for q in ['@tanstack/react-query', 'install @scope/core-js examples']:
            self.assertEqual(research_tools.query_ok(q),q)
        with patch.object(research_tools, 'find', return_value=[]) as search:
            self.ok('deep_research',topic='@tanstack/react-query')
            queries = [call.args[0] for call in search.call_args_list]
            self.assertIn('@tanstack/react-query',queries)
            self.assertIn('tanstack react query official documentation',queries)
        for q in ['name@example.org','name@org/pkg','@scope/pkg name@example.org','@scope/pkg token=abc','@org/pkg/more']:
            with self.assertRaisesRegex(ValueError, 'Workshop local search filter'):
                research_tools.query_ok(q)
        self.assertEqual(research_tools.query_ok('react-query'), 'react-query')

    def test_large_map_stage_run_apply(self):
        src = self.project('Wide', {f'src/f{i}.txt': str(i) for i in range(410)})
        self.assertEqual(self.ok('project_map', folder='Inbox/Wide')['file_count'], 410)
        row = self.ok('revise_project', folder='Inbox/Wide', edits=[dict(file='src/f409.txt',old='409',new='500')])
        stage = row['relative_folder']
        self.assertEqual((self.root/stage/'src/f409.txt').read_text(), '500')
        self.assertEqual((src/'src/f409.txt').read_text(), '409')
        self.assertTrue(self.ok('run_project', folder=stage, commands=['python --version'])['passed'])
        self.ok('apply_project', folder=stage, action='apply')
        self.assertEqual((src/'src/f409.txt').read_text(), '500')
        self.assertEqual(len(list((src/'src').glob('*.txt'))), 410)
        self.ok('apply_project', project='Wide', action='undo')
        self.assertEqual((src/'src/f409.txt').read_text(), '409')

    def test_project_limit_and_four_digit_cursor(self):
        folder='Inbox/Limit'
        src = self.project('Limit',{f'f{i:04d}.txt':str(i) for i in range(1500)})
        row = self.ok('project_map',folder=folder)
        self.assertEqual(row['file_count'],1500)
        stamp = row['next_cursor'].split(':')[0]
        end = self.ok('project_map',folder=folder,cursor=stamp+':1499')
        self.assertEqual(len(end['files']),1)
        self.assertIsNone(end['next_cursor'])
        (src/'over.txt').write_text('extra')
        self.fails('project_map','1500 text files',folder=folder)
        self.assertFalse(list(w.OUT.iterdir()))

    def test_archive_keeps_references_and_verifies_restore(self):
        import result_archive as a
        paths=[]
        for i in range(5):
            stage = self.ok('stage_code', files={'main.py': f'value={i}'},project='Parts')
            paths.append(Path(stage['folder']))
        # Exercise references independent of recent task activity.
        (w.OUT.parent/'Tasks').rename(self.root/'Old tasks')
        self.ok('save_handoff',project='Parts',summary=w.rel(paths[0]),next_steps=['Check'])
        self.project('Backup-test', {'backup.json':json.dumps({'source':w.rel(paths[1])})}, w.OUT)
        self.project('Run-test', {'run.json':json.dumps({'passed':True,'folder':w.rel(paths[2])})}, w.OUT)
        plan=a.preview()
        self.assertEqual(set(plan),{paths[3].name})
        (paths[3]/'main.py').write_text('changed')
        with self.assertRaises(ValueError):
            a.archive(plan)
        (paths[3]/'main.py').write_bytes(b'value=3')
        batch=a.archive(plan)
        self.assertFalse(paths[3].exists())
        self.assertTrue(all(paths[i].is_dir() for i in (0,1,2,4)))
        paths[3].mkdir()
        with self.assertRaises(ValueError):
            a.restore(batch.name)
        paths[3].rmdir()
        self.assertEqual(a.restore(batch.name),1)
        self.assertEqual(a.preview(),plan)

    def test_unrelated_code_gives_advice_only(self):
        from harness_rc5 import CODE, TEST, CMD, FIX
        root=self.project('Store',{'rates.py':CODE,'test_rates.py':TEST,'display.py':'theme=1'})
        def run(**kwargs):
            return self.ok('run_project',folder='Inbox/Store',commands=CMD,**kwargs)
        self.assertFalse(run()['passed'])
        self.assertTrue(run(edits=FIX)['passed'])
        (root/'display.py').write_text('theme=2')
        self.assertNotIn('repair_candidate',self.ok('project_map',folder='Inbox/Store'))
        result=run()
        self.assertNotIn('repair_candidate',result)
        self.assertNotIn('edits',result['repair_advice'])
        self.assertEqual(result['repair_advice']['function'],'charge')
        self.assertIn('test_contract',result['repair_advice']['failure'])
        self.assertEqual((root/'rates.py').read_text(),CODE)
        (root/'RULES.md').write_text('Pricing rule changed.')
        self.assertNotIn('repair_advice',run())

    def test_finished_recipe_needs_multiple_related_concepts(self):
        self.ok('track_task',project='Bills',goal='Export invoices as CSV',steps=['Calculate tax'])
        self.ok('track_task',project='Bills',done=[1],finish=True,lesson='Check the header row.')
        near = self.ok('track_task',project='Billing',goal='Add spreadsheet download for bills')
        self.assertEqual(near['similar_finished_work'][0]['lesson'],'Check the header row.')
        far = self.ok('track_task',project='Other',goal='Download printer drivers')
        self.assertNotIn('similar_finished_work',far)

    def test_live_sampling_is_explicit(self):
        import harness_hard as hard
        from types import SimpleNamespace
        self.assertEqual(hard.sampling(SimpleNamespace()),{})
        self.assertEqual(hard.sampling(SimpleNamespace(top_p=.95,top_k=64)),{'top_p':.95,'top_k':64})
        with self.assertRaises(ValueError):
            hard.sampling(SimpleNamespace(top_p=1.2))

    def test_embedding_prefix_changes_only_affected_vectors(self):
        import sqlite3
        from unittest.mock import Mock
        config = self.root/'RAG settings.json'
        project_rag.save_settings(dict(document_prefix='doc: ', query_prefix='find: '), config)
        cfg = project_rag.load_settings(config)
        with sqlite3.connect(':memory:') as db:
            project_rag._init_db(db)
            rows=[dict(id=1,rel_path='f.py',symbol='fee',content='return rate')]
            worker=Mock()
            worker.embed_texts.return_value=[project_rag._pack_vector([1.,0.])]
            args=(db,rows,'fees',worker,cfg,dict(fingerprint='fake'))
            for update in ({}, {'query_prefix':'match '}, {'document_prefix':'source '}):
                cfg.update(update)
                self.assertIn(1,project_rag._neural_ranks(*args))
            self.assertEqual([c.args[0][0] for c in worker.embed_texts.call_args_list],
                             ['doc: f.py fee\nreturn rate','find: fees','match fees','source f.py fee\nreturn rate','match fees'])
        with self.assertRaisesRegex(ValueError,'query_prefix'):
            project_rag.save_settings(dict(query_prefix=3),config)

    def test_python_call_sites_follow_aliases_and_edits(self):
        files = {'rates.py':'def charge_now(amount):\n    return amount + 5\n',
                 'bill.py':'from rates import charge_now as pay\nasync def bill():\n    return pay(10)\n',
                 'other.py':'def charge_now(): pass\ncharge_now()\n',
                 'test_rates.py':'import rates as r\ndef test_fee():\n    assert r.charge_now(0) == 5\n'}
        root = self.project('References',files)
        def callers():
            data = self.ok('search_project', folder='Inbox/References', query='charge_now', mode='lexical')
            return {(r['file'],r['line'],r['caller']) for r in data.get('possible_callers',[])
                    if r['target']=='rates.charge_now'}
        self.assertEqual(callers(),{('Inbox/References/bill.py',3,'bill'),('Inbox/References/test_rates.py',3,'test_fee')})
        (root/'bill.py').write_text(files['bill.py'].replace('pay(10)','foo(10)'))
        self.assertEqual(callers(),{('Inbox/References/test_rates.py',3,'test_fee')})

    def test_functions_remain_whole(self):
        samples = [('file.js','export function fee(x) {\n const v=x+1;\n let y=v;\n return y;\n}'),
                   ('file.ts','export const fee = (x: number) => {\n const v=x;\n return v;\n}'),
                   ('file.cpp','int fee(int x) {\n try {\n return x;\n } catch(...) { return 0; }\n}'),
                   ('file.ino','void fee() {\n int x = 1;\n}'),
                   ('file.cs','class C {\n public int fee(int x) {\n try {\n return x;\n } finally {}\n }\n}'),
                   ('file.java','class C {\n public int fee(int x) {\n return x;\n }\n}'),
                   ('file.go','package demo\nfunc fee(x int) int {\n return x\n}')]
        for filename, body in samples:
            with self.subTest(filename=filename):
                rows = project_rag.chunk_document(filename, body)
                match = [r for r in rows if r[2].split('.')[-1]=='fee']
                self.assertEqual(len(match), 1, rows)
                self.assertIn('}', match[0][3])
                self.assertFalse(any('try' in r[2] for r in rows))

    def test_personal_plurals_and_unrelated(self):
        for key, value in [('printer','Test MK2'), ('battery','A1')]:
            self.ok('project_memory', scope='personal', action='remember', key=key, value=value)
        for query, key in [('what printers do I have','printer'), ('batteries','battery')]:
            row=self.ok('project_memory', scope='personal', query=query)
            self.assertEqual([r['key'] for r in row['notes']], [key])
        self.ok('project_memory', scope='personal', action='remember',key='computer',value='I do rendering')
        self.assertFalse(self.ok('project_memory', scope='personal', query='what printable parts do I have')['notes'])
        self.assertFalse(self.ok('project_memory', project='Job', query='printer')['notes'])

    def test_multiple_errors_no_stage(self):
        self.project('Text', {'a.txt':'hello', 'b.txt':'world'})
        self.fails('revise_project','a.txt','b.txt',folder='Inbox/Text',edits=[
            dict(file='a.txt', old='not present', new='X'),dict(file='b.txt',old='not there',new='Y')])
        self.assertFalse(list(w.OUT.iterdir()))

    def test_overlaps_and_missing_together(self):
        self.project('Text', {'a.txt':'hello', 'b.txt':'world'})
        self.fails('revise_project','overlap in a.txt','b.txt',folder='Inbox/Text',edits=[
            dict(file='a.txt',old='hell',new='hi'),dict(file='a.txt',old='ello',new='bye'),
            dict(file='b.txt',old='here',new='there')])
        self.assertFalse(list(w.OUT.iterdir()))

    def test_snapshot_url(self):
        with patch.object(w, 'github_snapshot', return_value='{}') as snap:
            self.ok('import_github', repository='https://github.com/org/repo.git/', snapshot=True)
            snap.assert_called_once_with('org/repo')
            self.fails('import_github','owner/repo', repository='https://github.com.evil.test/org/repo',snapshot=True)
            self.assertEqual(snap.call_count, 1)

    def test_bad_settings_explain_file(self):
        profile = self.root/'work/studio-install/compact-tools.json'
        profile.parent.mkdir(parents=True)
        with patch.object(w,'ROOT', self.root/'outputs/Glimmer-Studio'),patch.object(project_run,'SETTINGS', self.root/'Run settings.json'):
            for raw in ('{', '[]'):
                profile.write_text(raw)
                with self.assertWarnsRegex(RuntimeWarning, 'compact-tools.json'):
                    self.assertFalse(w.compact_tools())
                project_run.SETTINGS.write_text(raw)
                with self.assertRaisesRegex(ValueError, 'Run settings.json'):
                    project_run.settings()
            profile.write_text('{"compact":true}')
            self.assertTrue(w.compact_tools())

    def test_python_physical_lines(self):
        src='# x\f y\u2028z\x85more\r\nvalue = 1\r\n'
        self.project('Lines', {'x.py':src})
        data=self.ok('read_file', file='Inbox/Lines/x.py')
        self.assertEqual(data['lines'][-1], '2: value = 1')
        self.assertEqual(data['total_lines'], 2)
        row=self.ok('project_map',folder='Inbox/Lines',query='value')
        self.assertEqual(row['files'][0]['lines'],2)
        result=self.ok('revise_project',folder='Inbox/Lines',edits=[dict(file='x.py',old='1',new='2',start_line=2,end_line=2)])
        self.assertEqual((self.root/result['relative_folder']/'x.py').read_bytes(),src.replace('1','2').encode())


if __name__=='__main__':
    unittest.main(verbosity=2)
