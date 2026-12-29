"""Offline MCP, local Git and web policy checks. No personal account or real remote."""
import asyncio
import json
import sys
import subprocess
import time
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from harness_rc3 import Workspace, w
import github_owner as gh
import research_tools as reader

class Owner(Workspace):
    def test_personal_memory_is_separate(self):
        self.ok('project_memory',project='About me',action='remember',key='printer',value='Project only')
        p=dict(scope='personal',key='printer')
        self.assertEqual(self.ok('project_memory',**p)['notes'],[])
        self.assertTrue(self.ok('project_memory',**p,action='remember',value='Example Mk2')['verified'])
        self.assertEqual(self.ok('project_memory',project='About me',key='printer')['notes'][0]['value'],'Project only')
        self.assertEqual(self.ok('project_memory',project='Different')['notes'],[])
        self.assertEqual(self.ok('project_memory',scope='personal',action='list')['keys'],['printer'])
        self.assertEqual(self.ok('project_memory',scope='personal',query='printer')['notes'][0]['value'],'Example Mk2')
        self.ok('project_memory',**p,action='remember',value='Example Mk3')
        self.assertEqual(self.ok('project_memory',**p)['notes'][0]['value'],'Example Mk3')
        self.fails('project_memory',project='Other',**p,action='forget')
        self.fails('project_memory',**p,action='remember',value='token=example')
        self.fails('project_memory',scope='personal',action='pause_tests')
        self.ok('project_memory',**p,action='forget')
        self.assertEqual(self.ok('project_memory',**p)['notes'],[])
        self.assertEqual(self.ok('project_memory',project='About me',action='list')['keys'],['printer'])

    def test_merged_and_legacy_routes(self):
        with patch.object(w,'COMPACT_TOOLS',True):
            tools=asyncio.run(w.server.list_tools())
            self.assertEqual(len(tools),22)
            self.assertFalse(w.COMPAT_NAMES.intersection(t.name for t in tools))
            catalog=[dict(type='function',function=dict(name='mcp__0123456789abcdef__'+t.name,
                         description='[Glimmer Workshop] '+t.description,parameters=t.input_schema)) for t in tools]
            self.assertLess(len(json.dumps(catalog,separators=(',',':')))*.231,3270)
            self.project('One',{'sample.py':'value=1\n'})
            for kind,args in [('patch_copy',dict(file='Inbox/One/sample.py',old_text='1',new_text='2')),
                              ('revise_project',dict(folder='Inbox/One/sample.py',edits=[dict(old='1',new='2')]))]:
                r=self.ok(kind,**args)
                self.assertEqual((self.root/r['relative_folder']/'sample.py').read_text(),'value=2\n')
            for kind,args in [('stage_code',dict(files={'notes.txt':'ok'})),
                              ('revise_project',dict(folder='new',edits=[dict(file='notes.txt',content='ok')]))]:
                r=self.ok(kind,**args)
                self.assertEqual((self.root/r['relative_folder']/'notes.txt').read_text().strip(),'ok')
            self.fails('revise_project',folder='new',edits=[dict(file='x.txt',content='a'),dict(file='X.txt',content='b')])
            self.assertEqual(self.ok('inspect_cad',file='tray_report'),self.ok('tray_report'))
            self.ok('save_handoff',project='One',summary='Demo',next_steps=['Verify'])
            self.assertEqual(self.ok('find_handoffs',project='One'),self.ok('resume_project',project='One',handoffs_only=True))
            self.fails('import_github',repository='../bad',snapshot=True)
            self.fails('github_snapshot',repository='../bad')
            with patch.object(w,'github_snapshot',return_value='{"owner":"test"}'):
                self.assertEqual(self.ok('import_github',repository='test/repo',snapshot=True),{'owner':'test'})
        with patch.object(w,'COMPACT_TOOLS',False):
            self.assertEqual(len(asyncio.run(w.server.list_tools())),27)

    def test_docs_and_controls(self):
        for url in ['https://docs.djangoproject.com/en/5.2/topics/auth/default/',
                    'https://firebase.google.com/docs/auth','https://docs.sqlalchemy.org/en/20/orm/session.html',
                    'https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/DELETE']:
            self.assertEqual(reader.safe(url),url)
        for path in ('/checkout','/cart','/docs/logout','/docs/auth/callback','/delete/2','/docs/delete/2',
                     '/admin/','/login','/docs/auth?token=secret','/docs/%2E%2e/private'):
            with self.assertRaises(ValueError):reader.safe('https://example.com'+path)
        with patch.object(reader,'explicit_results',return_value=[dict(href='https://example.com/cart'),
                                                          dict(href='https://example.com/docs/auth')]):
            attempts={}
            self.assertEqual(len(reader.find('auth','moderate',attempts)),1)
            self.assertEqual(attempts['excluded_links'],1)

    def test_robot_winners(self):
        def check(path,text,code=200):
            with patch.object(reader,'ROBOTS',{}),patch.object(reader,'pace'),patch.object(reader,'raw',return_value=(code,'text/plain',text.encode(),'')):
                return reader.allowed('https://example.com'+path,time.monotonic()+10)
        rules='User-agent: *\nDisallow: /*\nAllow: /docs/\nDisallow: /docs/private\nAllow: /exact$\nDisallow: /exact$\n'
        self.assertEqual(check('/docs/auth',rules),0)
        self.assertEqual(check('/exact',rules),0)
        for p in ['/docs/private','/other','/exact?query=1']:
            with self.assertRaises(reader.AccessError):check(p,rules)
        r=rules+'User-agent: GlimmerWorkshop\nAllow: /other\nCrawl-delay: 2\nUser-agent: glimmerworkshop\nDisallow: /other/new\n'
        self.assertEqual(check('/other',r),2)
        with self.assertRaises(reader.AccessError):check('/other/new',r)
        with self.assertRaises(reader.AccessError):check('/%61bc','User-agent: *\nDisallow: /abc')
        self.assertEqual(check('/a%2fb','User-agent: *\nDisallow: /a/b'),0)
        for code in (401,403,404,410):self.assertEqual(check('/docs',rules,code),0)
        for code in (500,503):
            with self.assertRaises(reader.AccessError):check('/docs',rules,code)
        with patch.object(reader,'ROBOTS',{}),patch.object(reader,'SCHEDULE',{}),patch.object(reader,'pace'),patch.object(reader,'raw',side_effect=[(403,'text/plain',b'',''),(403,'text/plain',b'','')]):
            with self.assertRaises(reader.AccessError) as ctx:reader.get('https://example.com/docs/auth',time.monotonic()+5)
            self.assertEqual(ctx.exception.status,'http_denied')

    def test_robots_may_use_a_public_policy_host(self):
        with patch.object(reader,'ROBOTS',{}),patch.object(reader,'pace'),patch.object(reader,'raw',side_effect=[
            (302,'text/plain',b'','https://policy.example.org/robots.txt'),
            (200,'text/plain',b'User-agent: *\\nDisallow: /private','')]) as fetch:
            reader.allowed('https://example.com/docs/auth',time.monotonic()+5)
            self.assertEqual(fetch.call_count,2)
            with self.assertRaises(reader.AccessError):
                reader.allowed('https://example.com/private',time.monotonic()+5)
            self.assertEqual(list(reader.ROBOTS),['https://example.com'])

    def test_long_missing_policy_redirect(self):
        chain=[(302,'text/plain',b'','/policy'+str(i)) for i in range(5)]
        chain.append((302,'text/plain',b'','/notfound.html'))
        for text,ok in ((b'<html><title>Page not found</title>',True),(b'<html><title>Access denied</title>',False)):
            with patch.object(reader,'ROBOTS',{}),patch.object(reader,'pace'),patch.object(reader,'raw',side_effect=chain+[(200,'text/html',text,'')]):
                if ok:
                    self.assertEqual(reader.allowed('https://example.com/docs',time.monotonic()+5),0)
                else:
                    with self.assertRaises(reader.AccessError):
                        reader.allowed('https://example.com/docs',time.monotonic()+5)

    def test_git_local_and_approval_boundaries(self):
        root=self.root/'repo'
        root.mkdir()
        def g(*args):return gh.git(root,*args)
        g('init','--initial-branch=main')
        g('config','user.email','fixture@localhost')
        g('config','user.name','Fixture')
        g('config','commit.gpgSign','false')
        g('remote','add','origin','https://github.com/example/fiction.git')
        (root/'a.txt').write_text('one')
        g('add','a.txt')
        g('commit','-m','initial')
        self.assertEqual(gh.remote(root)[0],'example/fiction')
        with self.assertRaises(ValueError):gh.publish(root)
        gh.create(root,'glimmer/example')
        (root/'a.txt').write_text('two')
        g('add','a.txt')
        with patch.object(gh,'approval',return_value=True):
            self.assertIn('Committed',gh.commit(root,'update'))
        sha=g('rev-parse','HEAD')
        orders=[]
        real=gh.execute
        def intercept(path,program,*cmd):
            if 'push' in cmd or program=='gh':
                orders.append(cmd)
                return 'simulated'
            if 'ls-remote' in cmd:return sha+'\trefs/heads/glimmer/example'
            return real(path,program,*cmd)
        with patch.object(gh,'execute',side_effect=intercept),patch.object(gh,'approval',side_effect=[False,True,False,False,True]) as consent:
            self.assertIn('Cancelled',gh.publish(root))
            self.assertEqual(orders,[])
            gh.publish(root)
            self.assertEqual(orders[0][-1],sha+':refs/heads/glimmer/example')
            self.assertIn('Cancelled',gh.publish(root))
            self.assertIn('Cancelled',gh.pull_request(root,'main','Example','Test'))
            gh.pull_request(root,'main','Example','Test')
            self.assertEqual(len(orders),2)
            self.assertIn('--head',orders[1])
            self.assertIn('--draft',orders[1])
            self.assertEqual(consent.call_count,5)
        g('remote','set-url','--push','origin','https://github.com/example/other.git')
        with self.assertRaises(ValueError):gh.remote(root)

if __name__=='__main__':
    unittest.main()
