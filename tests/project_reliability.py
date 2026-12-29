"""Offline regression cases for the Windows project and evidence tools."""
import io
import json
from unittest.mock import patch, Mock
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_rc3 import Workspace, project_apply, w
import document_text
import project_run
import test_results


class Projects(Workspace):
    def test_coordinates(self):
        original = ''.join(f'def f{i}():\n    return 0\n' for i in range(1, 7))
        root = self.project("Many", {"app.py": original})
        edits = [dict(file="app.py", old="def f1():", new="# one\n# two\ndef f1():"),
                 dict(file="app.py", old="return 0", new="return 9", start_line=10, end_line=10)]
        expected = "# one\n# two\n"+original.replace("f5():\n    return 0", "f5():\n    return 9")
        for tool, args in [('revise_project', {}), ('run_project', dict(commands=['python app.py']))]:
            result = self.ok(tool, folder="Inbox/Many", edits=edits, **args)
            target = w.OUT.parent/result.get('relative_folder', result['folder'])
            self.assertEqual((target/'app.py').read_text(), expected)
            self.assertIn('f5', str(result.get('staged', result).get('edit_notes')))
        self.assertEqual((root/"app.py").read_text(), original)
        self.fails("revise_project", "overlap", folder="Inbox/Many", edits=[edits[0], dict(file='app.py', old='f1()', new='g()')])
        self.fails("revise_project", "overlap", folder="Inbox/Many", edits=[edits[0], dict(file='app.py', delete=True)])
        files = {'x.txt': 'abc def\n'}
        changes = [dict(file='x.txt', old='abc', new='def'), dict(file='x.txt', old='def', new='xyz')]
        for order in [changes, changes[::-1]]:
            self.assertEqual(w.edited('', files, {}, order)[0]['x.txt'], 'def xyz\n')

    def test_refresh(self):
        live = self.project("Sync", {"main.py":"a=1\n", "gone.md":"old", "readme.md":"abc"}, self.root/"external")
        project_apply.link(w, live)
        folder = self.ok("revise_project", folder="Inbox/Sync", edits=[dict(file="main.py", old="1", new="2")])['relative_folder']
        (live/'gone.md').unlink()
        (live/'readme.md').write_text('updated')
        preview = self.ok('apply_project', folder=folder)
        self.assertTrue(preview['retest_recommended'])
        self.assertEqual(preview['file_count'], 2)
        self.ok('apply_project', folder=folder, action='apply')
        self.assertFalse((live/'gone.md').exists())
        self.assertEqual((live/'readme.md').read_text(), 'updated')
        (w.BOX/'Sync/local.txt').write_text('only here')
        data = self.ok('apply_project', action='refresh', project='Sync')
        self.assertFalse((w.BOX/'Sync/gone.md').exists())
        self.assertEqual((w.BOX/'Sync/local.txt').read_text(), 'only here')
        self.ok('apply_project', action='undo', folder=data['backup'])
        self.assertTrue((w.BOX/'Sync/gone.md').exists())
        self.assertFalse((live/'gone.md').exists())

    def test_single_file_preview_scope(self):
        live=self.project('Partial',{'config.py':'timeout = 12\n','obsolete.txt':'old'},self.root/'outside')
        project_apply.link(w,live)
        (live/'obsolete.txt').unlink()
        folder=self.ok('patch_copy',file='Inbox/Partial/config.py',old_text='12',new_text='30')['relative_folder']
        data=self.ok('apply_project',folder=folder)
        self.assertEqual(data['file_count'],2)
        self.assertEqual(data.get('scope'),'single_file')
        self.assertTrue(data.get('retest_recommended'))
        self.assertNotIn('surroundings_changed',data)
        self.assertTrue(all(f['file']=='config.py' and f['action']=='update' for f in data['files']))
        self.assertEqual((w.BOX/'Partial/obsolete.txt').read_text(),'old')
        self.assertEqual((w.BOX/'Partial/config.py').read_text(),'timeout = 12\n')
        self.assertEqual((live/'config.py').read_text(),'timeout = 12\n')
        self.assertFalse((live/'obsolete.txt').exists())

    def test_missing_copy_is_not_an_intentional_deletion(self):
        source=self.project('History',{'live.py':'x=1\n','keep.txt':'required\n'})
        parent=self.ok('revise_project',folder='Inbox/History',edits=[])['relative_folder']
        (w.OUT.parent/parent/'keep.txt').unlink()
        self.fails('revise_project','keep.txt',folder=parent,edits=[dict(file='live.py',old='1',new='2')])
        self.assertEqual((source/'keep.txt').read_text(),'required\n')
        removed=self.ok('revise_project',folder='Inbox/History',edits=[dict(file='keep.txt',delete=True)])['relative_folder']
        child=self.ok('revise_project',folder=removed,edits=[dict(file='live.py',old='1',new='2')])['relative_folder']
        receipt=self.ok('apply_project',folder=child,action='apply')
        self.assertFalse((source/'keep.txt').exists())
        self.ok('apply_project',folder=receipt['backup'],action='undo')
        self.assertEqual((source/'keep.txt').read_text(),'required\n')

    def test_refresh_preserves_local_only_edits(self):
        live=self.project('Dual',{'a.txt':'a','b.txt':'b'},self.root/'outside')
        project_apply.link(w,live)
        local=w.BOX/'Dual/a.txt'
        local.write_text('mine')
        (live/'b.txt').write_text('theirs')
        self.ok('apply_project',action='refresh',project='Dual')
        self.assertEqual(local.read_text(),'mine')
        self.assertEqual((w.BOX/'Dual/b.txt').read_text(),'theirs')
        (live/'a.txt').write_text('both changed')
        self.fails('apply_project','a.txt',action='refresh',project='Dual')
        self.assertEqual(local.read_text(),'mine')
        self.assertEqual((live/'a.txt').read_text(),'both changed')

    def test_names(self):
        for name in ['Project (v2)', 'Café', 'Mike & Co', 'DryBox [final]']:
            self.project(name, {'a.py':'x=1\n'})
            self.ok('project_map', folder=name)
            self.ok('run_project', folder='Inbox/'+name, commands=['python a.py'], edits=[dict(file='a.py',old='1',new='2')])
            self.ok('resume_project', project=name)
        for name in ["..", "con", "a/b", "secrets.txt", ".env", "x:stream"]:
            with self.assertRaises(ValueError):
                w.clean(name)

    def test_source(self):
        self.project("Kit", {"build/print_kit.py":"def kitlabel(): return 10\n", ".gitignore":"dist/\n",
                             ".github/workflows/test.yml":"name: Check\n", "dist/noise.py":"a=9",
                             ".env":"PASSWORD=hidden", "target/source.py":"c=2"})
        files, skipped, _ = w.bundle("Inbox/Kit")
        self.assertEqual(set(files), {'.gitignore','.github/workflows/test.yml','build/print_kit.py','target/source.py'})
        self.assertIn('dist', str(skipped))
        self.assertIn('noise.py', w.bundle("Inbox/Kit/dist")[0])
        result = self.ok("search_project", folder="Inbox/Kit", query="kitlabel", mode="lexical")
        self.assertTrue(result['results'][0]['file'].endswith("print_kit.py"))
        self.ok("revise_project", folder="Inbox/Kit", edits=[dict(file="build/print_kit.py",old="10",new="11")])

    def test_bytes(self):
        files = {'a.cmd':b'echo hi\r\n', 'test.ps1':b'\xef\xbb\xbf# hi\r\n', 'b.txt':b'hi\r\nxx\n'}
        self.project('Windows', files)
        copy = self.ok("revise_project", folder="Inbox/Windows", edits=[dict(file='new.bat',content='echo run\n')])
        for name, data in {**files,'new.bat':b'echo run\r\n'}.items():
            self.assertEqual((Path(copy['folder'])/name).read_bytes(), data)
        self.assertEqual(self.ok('apply_project',folder=copy['relative_folder'])['file_count'],1)

    def test_legacy_text(self):
        self.project("Text", {"x.txt":"Café".encode("utf-16"), "old.txt":"£10".encode("cp1252")})
        for name, enc in [('x.txt','utf-16'), ('old.txt','cp1252')]:
            self.assertIn(enc, self.ok('read_file', file='Inbox/Text/'+name)['encoding'].lower())
        staged = self.ok("revise_project",folder="Inbox/Text",edits=[dict(file="x.txt",old="Café",new="Tea")])
        self.assertEqual((Path(staged['folder'])/'x.txt').read_bytes(),'Tea'.encode('utf-16'))
        self.ok("apply_project",folder=staged['relative_folder'],action="apply")
        self.assertEqual((w.BOX/'Text/x.txt').read_bytes(),'Tea'.encode('utf-16'))

    def test_csv(self):
        for sep, ext in [(';','csv'), ('\t','tsv')]:
            file = 'cost.'+ext
            self.project('Data', {file: f'Part{sep}Cost\nA{sep}$1,200.50\nshort\nB{sep}1\n'})
            answer = self.ok('summarize_csv', file='Inbox/Data/'+file)
            self.assertEqual(answer['bad_lines'], [3])
            self.assertEqual(float(answer['columns']['Cost']['total']),1201.5)

    def test_redirects(self):
        self.project('Steps',{'sub/x.py':'print("A; B")\n'})
        r=self.ok('run_project',folder='Inbox/Steps',commands=['cd sub; python x.py 2>&1 | head -n 2'])
        self.assertTrue(r['passed'])
        self.assertIn('A; B', r['commands'][0]['output'])
        self.assertTrue(r['command_notes'])
        with self.assertRaises(ValueError):
            project_run.steps_of(['python x.py | python other.py'])

    def test_receipts(self):
        for label, text, total, passed in [
            ('jest','Test Suites: 1 passed, 1 total\nTests:       1 skipped, 2 passed, 3 total',3,2),
            ('vitest',' Test Files  1 passed (1)\n      Tests  2 passed | 1 skipped (3)',3,2),
            ('mocha','  2 passing (12ms)\n  1 pending',3,2),
            ('cargo','test result: ok. 2 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.00s',3,2),
            ('go','ok  \texample.org/pkg\t0.012s',1,1),
            ('dotnet','Passed!  - Failed: 0, Passed: 2, Skipped: 1, Total: 3, Duration: 25 ms - app.dll (net8.0)',3,2)]:
            with self.subTest(label=label):
                row=test_results.summary(text)
                self.assertEqual((row['runner'],row['total'],row['passed']), (label,total,passed))
        self.assertFalse(test_results.summary("ok nice\nTests passed\n2 passing"))
        self.assertFalse(test_results.summary("ok  \tapp\t0.001s [no tests to run]"))


    def test_vstest_console(self):
        success = 'Test Run Successful.\r\nTotal tests: 1\r\n     Passed: 1\r\n Total time: 0.7723 Seconds'
        failure = '  X Sample.Check [10ms]\nTotal tests: 1\n     Failed: 1\nTest Run Failed.\n Total time: 0.7371 Seconds'
        self.assertEqual(test_results.summary(success),
                         dict(runner='dotnet',total=1,failed=0,passed=1,skipped=0))
        self.assertEqual(test_results.summary(failure)['failed'],1)
        self.assertEqual(test_results.summary(success+'\n'+failure)['failed'],1)
        self.assertTrue(project_run.test_failure(failure))
        self.assertFalse(test_results.summary('No test is available in Sample.dll.'))
        self.assertFalse(test_results.summary(success.replace('tests: 1','tests: 2')))
        self.assertFalse(test_results.summary('Total tests: 1\n     Passed: 1'))
        self.assertFalse(test_results.summary(failure.replace('Run Failed','Run Successful')))

    def test_isolated_python(self):
        import importlib.util
        if importlib.util.find_spec('pytest') is None:
            self.skipTest('No local pytest to seed')
        settings=self.root/'Run settings.json'
        settings.write_text('{"python_environment":"project"}')
        with patch.object(project_run,'SETTINGS',settings), patch.object(project_run,'WORK',self.root/'run'):
            for name in ['North','South']:
                self.project(name,{'test_add.py':'def test_add(): assert 1+1==2\n'})
                result=self.ok('run_project',folder='Inbox/'+name,commands=['pytest -q'])
                self.assertEqual(result['outcome'],'tests_passed',result)
                self.assertEqual(result['commands'][0]['python_environment'],'project')
            # A locally installed module is visible to the staged version only in the same project.
            path=project_run.environment_path('North')
            site=next(x for x in path.rglob('site-packages') if x.is_dir())
            (site/'north_only.py').write_text('marker = 123\n')
            for name in ['North','South']:
                result=self.ok('run_project',folder='Inbox/'+name,commands=['python probe.py'],
                               edits=[dict(file='probe.py',content='import north_only\n')])
                self.assertEqual(result['passed'],name=='North')

    def test_node_cache(self):
        if not w.node_exe():
            self.skipTest('No Node.js')
        settings=self.root/'Run settings.json'
        settings.write_text('{"node_modules_cache":"on"}')
        files={'package.json':json.dumps({'name':'demo','version':'1.0.0','scripts':{'postinstall':'node setup.js'}}),
               'package-lock.json':'{"name":"demo","version":"1.0.0","lockfileVersion":3,"packages":{"":{"name":"demo","version":"1.0.0"}}}',
               'setup.js':"const fs=require('fs');fs.mkdirSync('node_modules/unit',{recursive:true});fs.writeFileSync('node_modules/unit/index.js','module.exports=45')",
               'check.js':"if(require('unit')!==45) process.exit(1)"}
        with patch.object(project_run,'SETTINGS',settings), patch.object(project_run,'WORK',self.root/'run'):
            root=self.project('Java',files)
            self.project('Script',files)
            result=self.ok('run_project',folder='Inbox/Java',commands=['npm ci'])
            self.assertTrue(result['passed'],result)
            self.assertIn('Saved dependencies',result['commands'][0].get('dependency_cache',''))
            for name in ('Java','Script'):
                answer=self.ok('run_project',folder='Inbox/'+name,commands=['node check.js'])
                self.assertEqual(answer['passed'],name=='Java',answer)
            (root/'package-lock.json').write_text(files['package-lock.json']+'\n')
            self.assertFalse(self.ok('run_project',folder='Inbox/Java',commands=['node check.js'])['passed'])

    def test_new_name_warnings(self):
        if not Path(sys.executable).with_name('ruff.exe' if sys.platform=='win32' else 'ruff').is_file():
            self.skipTest('Optional local Ruff absent')
        self.project('Rates',{'price.py':'print(legacy)\nrate = 3\nprint(rate)\n'})
        result=self.ok('revise_project',folder='Inbox/Rates',edits=[dict(file='price.py',old='print(rate)',new='print(ratte, fees)')])
        self.assertIn('ratte',str(result['warnings']))
        self.assertIn('fees',str(result['warnings']))
        self.assertNotIn('legacy',str(result['warnings']))

    def test_helper_metadata(self):
        if sys.platform!='win32':
            self.skipTest('Windows bridge only')
        import bridge
        with patch.object(bridge,'WORK',self.root/'service'):
            for _ in range(550):
                bridge.diagnostic('stopped_with_error',ValueError('LEAK: synthetic file contents'))
            log=bridge.WORK/'helper.log'
            self.assertTrue(log.with_suffix('.log.1').is_file())
            self.assertIn('ValueError',log.read_text())
            self.assertNotIn('LEAK',log.read_text())
            self.assertLessEqual(log.stat().st_size,32768)

    def test_learning_after_readme(self):
        from harness_rc5 import CODE, TEST, CMD, FIX
        root = self.project("Quotes", {"rates.py":CODE,"test_rates.py":TEST,"README.md":"old\n"})
        def run(**kw):
            return self.ok("run_project", folder="Inbox/Quotes",commands=CMD,**kw)
        self.assertFalse(run()["passed"])
        self.assertTrue(run(edits=FIX)["passed"])
        (root/'README.md').write_text("usage updated")
        self.assertNotIn("repair_candidate", self.ok("project_map",folder="Inbox/Quotes"))
        hit=run()["repair_candidate"]
        self.assertEqual(hit["match"],"same_failure_after_readme_change")
        self.assertTrue(hit["retest_required"])
        self.assertEqual((root/'rates.py').read_text(),CODE)
        self.assertTrue(run(edits=hit["edits"])["passed"])
        (root/'test_rates.py').write_text(TEST+'# updated')
        self.assertNotIn("repair_candidate",run())

    def test_memory(self):
        for value in ['0.2 mm layers @ 60 mm/s','https://example.org/docs/','C:\\Models\\Kit']:
            self.ok('project_memory',project='Print',action='remember',key='setting',value=value)
            self.assertEqual(self.ok('project_memory',project='Print',key='setting')['notes'][0]['value'],value)
        for value in ['https://example.org/?token=abcdefg','https://me:pass@example.org/','Bearer xyz','password=mysecret']:
            self.fails('project_memory',project='Print',action='remember',key='setting',value=value)

    def test_pages(self):
        import research_tools as research
        url='https://example.org/tutorial'
        page=b'<html><body><main><h1>Tutorial</h1><pre><code>def example():\n    return 123</code></pre><script>hidden()</script><table><tr><td>limit</td><td>36 mm</td></tr></table></main></body></html>'
        with patch.object(research,'get',return_value=(url,'text/html',page)):
            answer=self.ok('deep_research',urls=[url],questions=['example limit'],max_pages=1)
        path=answer['pages'][0]['read_file']
        text='\n'.join(self.ok('read_file',file=path)['lines'])
        self.assertIn('    return 123',text)
        self.assertIn('limit | 36 mm',text)
        self.assertNotIn('hidden()', text)
        self.assertNotIn('_page_text',str(answer))

    def test_office(self):
        def extract(ext,data):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:
                for name,text in data.items():
                    z.writestr(name,text)
            return str(list(document_text.rows(buf.getvalue(),ext)))
        word=extract('.docx',{'word/header1.xml':'<hdr><p><t>Safety</t></p></hdr>',
                              'word/document.xml':'<doc><body><tbl><tr><tc><p><t>A</t></p></tc><tc><p><t>B</t></p></tc></tr></tbl></body></doc>'})
        self.assertIn('Safety',word)
        self.assertIn('A | B',word)
        excel=extract('.xlsx',{'xl/workbook.xml':'<workbook xmlns:r="urn:r"><sheets><sheet name="Report" r:id="one"/></sheets></workbook>',
                               'xl/_rels/workbook.xml.rels':'<Relationships><Relationship Id="one" Target="worksheets/t.xml"/></Relationships>',
                               'xl/styles.xml':'<styleSheet><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="10"/></cellXfs></styleSheet>',
                               'xl/worksheets/t.xml':'<worksheet><sheetData><row r="1"><c s="1" r="A1"><v>46387</v></c><c s="2" r="B1"><v>0.125</v></c></row></sheetData></worksheet>'})
        self.assertIn('2026-12-31',excel)
        self.assertIn('12.50%',excel)

    def test_junit(self):
        xml='<testsuites tests="2"><testsuite><testcase/><testcase><skipped/></testcase></testsuite></testsuites>'
        self.project('Xml',{'report.py':f'open("report.xml","w").write({xml!r})\n','report.xml':xml,'idle.py':'pass\n'})
        def run(script):
            return self.ok('run_project',folder='Inbox/Xml',commands=['python '+script+' --junitxml=report.xml'])
        self.assertNotIn('tests',run('idle.py'))
        row=run('report.py')['tests'][0]
        self.assertEqual((row['runner'],row['passed'],row['skipped']),('junit',1,1))
        for text in ['  0 passing (1ms)\n  2 failing','Tests: 1 failed, 2 passed, 3 total',
                     ' Tests  2 passed | 1 failed (3)','test result: FAILED. 1 passed; 1 failed; 0 ignored;',
                     'FAIL\tapp\t0.023s','Failed! - Failed: 2, Passed: 1, Skipped: 1, Total: 4']:
            self.assertGreater(test_results.summary(text)['failed'],0)
        self.assertIsNone(test_results.summary('Tests: 1 passed, 4 total'))

    def test_links_beyond_map_preview(self):
        files={f'm{i}.py':f'import m{i+1}\ndef fn{i}(): return m{i+1}.fn{i+1}()\n' for i in range(40)}
        self.project('Walk',files)
        result=self.ok('search_project',folder='Inbox/Walk',query='fn30',limit=1,mode='lexical')
        self.assertTrue(result['static_references'][0]['referenced_by'])
        self.assertTrue(any('m30.py' in p or 'm31.py' in p for p in result['related_files']))

    def test_partial_embeddings_and_exit(self):
        import project_rag as rag
        import sqlite3
        with sqlite3.connect(':memory:') as db:
            rag._init_db(db)
            rows=[dict(id=i,rel_path=str(i),symbol='X',content='x') for i in range(18)]
            worker=Mock()
            blob=rag._pack_vector([1.0,0.0])
            worker.embed_texts.side_effect=[[blob]*16,None,[blob]*2,[blob]]
            args=(db,rows,'test',worker,{},dict(fingerprint='fake'))
            self.assertIsNone(rag._neural_ranks(*args))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0],16)
            self.assertEqual(len(rag._neural_ranks(*args)),18)
            self.assertEqual([len(c.args[0]) for c in worker.embed_texts.call_args_list],[16,2,2,1])
        manager=rag.EmbeddingManager()
        process=manager._proc=Mock()
        process.poll.return_value=None
        process.terminate.side_effect=OSError()
        self.assertEqual(manager.unload()['worker_state'],'stop_unconfirmed')
        self.assertIs(manager._proc,process)
        process.poll.return_value=0
        self.assertEqual(manager.unload()['worker_state'],'stopped')
        self.assertIsNone(manager._proc)


if __name__ == '__main__':
    unittest.main()
