"""Offline capability checks. Every network response here is a fixture."""
from pathlib import Path
import sys, json, tempfile, time, re, hashlib
from unittest.mock import patch
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'outputs/Glimmer-Studio'
sys.path.insert(0,str(D))
import workshop as w,research_tools as r,browser_reader as b
def demand(test,why):
    if not test:raise AssertionError(why)
def rejected(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('Unexpected acceptance')
def browser(**kw):return json.loads(b.browse(w,**kw))
def fakepage(html):return r.parse('https://example.com/','text/html',html.encode(),set(),False)[0]
def fixture(q,deadline,limit=r.LIMIT,asset_types=()):
    history.append(q)
    path=urlsplit(q).path
    if path=='/robots.txt':return (200,'text/plain',policy,'')
    if path=='/asset.js':return (200,'text/javascript',b"""document.querySelector('button').onclick=async()=>{const data=await fetch('/response.json');document.querySelector('main').innerHTML+='<article class="comment" id="c2" data-parent-id="c1"><p>'+(await data.json()).text+'</p></article>'};""",'')
    if path=='/response.json':return (200,'application/json',b'{"text":"Dynamic reply includes a 0.45 mm gap."}','')
    if path=='/search':return (200,'text/html',b'<main><p>Public search returned this specimen.</p></main>','')
    if path=='/denied':return (403,'text/plain',b'','')
    if path=='/age':return (200,'text/html',b'<dialog open>Are you over 18?</dialog><p>Hidden mock content</p>','')
    return (200,'text/html',doc.encode(),'')
history=[];policy=b'User-agent: *\nAllow: /'
doc="""<!doctype html><title>Workshop test</title><main>
<article class="comment" id="c1"><p>This post mentions lingerie, NSFW and age verification.</p></article>
<button type="button">Show more replies</button>
<form action="/search" method="get"><input name="q" type="search"></form>
<a href="/checkout">Cart</a><a href="http://127.0.0.1/">Local</a>
<a href="/details">Details</a><dialog hidden>Are you 18 or older?</dialog>
<script>alert('Welcome');fetch('http://127.0.0.1:8888/blocked').catch(()=>{});fetch('/write',{method:'POST'}).catch(()=>{})</script>
<script src="/asset.js"></script></main>"""
def reset():
    r.ROBOTS.clear();r.SCHEDULE.clear();history.clear()
def suite():
    rules=(ROOT/'AGENTS.md').read_bytes()
    assert rules==(D/'AGENTS.md').read_bytes() and b'explicit approval' in rules
    assert 'Disclose proposed restrictions' in (D/'Instructions.txt').read_text('utf8')
    cfg=json.loads((D/'defaults.json').read_bytes())
    assert cfg['codeTools'] and cfg['webFetch'] and cfg['webSearch'] and cfg['mcpTools']
    assert cfg['deepResearch'] is False and cfg['mcpServers']==[] and len(cfg['starters'])==8
    with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
        import preferences
        with patch.object(preferences,'settings',Path(tmp)/'preference.json'):
            for v in ('off','on','moderate'):
                preferences.save_search(v)
                assert json.loads(preferences.settings.read_bytes())['safe_search']==v
            rejected(preferences.save_search,'invalid')
            updated=preferences.apply_choices(cfg,{'deepResearch':'on','codeTools':'off'})
            assert updated==dict(cfg,deepResearch=True,codeTools=False) and cfg['codeTools']
    session=b.Session('https://example.com/',False,time.monotonic()+10)
    session.events.append({'kind':'document','status':'received'})
    session.handle(dict(type='document',url='https://127.0.0.1/',method='GET'))
    assert len(session.events)==2 and session.events[0]['status']=='received' and session.events[1]['status']!='received'
    print('PASS owner rules, portable defaults, isolated settings and navigation history')
    global policy
    for t in ('secret santa projects','lingerie','NSFW app','adult products','sexual health','API key concepts','password manager comparison'):
        assert r.query_ok(t)==t
    for t in ('api_key=abcdef','secret: value','password=private','Bearer abc','ghp_'+'a'*21):
        rejected(r.query_ok,t)
    for t in ('Secret Santa.txt','tokenizer.py','secretary.py','NSFW.md'):w.clean(t)
    for t in ('credentials.json','private-key.pem','access_token.txt'):rejected(w.clean,t)
    assert r.safe('https://example.com/search?keywords=red').endswith('keywords=red')
    article='<title>Age verification: policy research</title><p>Age verification: a public report about classification.</p>'
    assert fakepage(article)['status']=='read'
    assert fakepage(article+'<dialog open>Are you over 18?</dialog>')['status']=='age_check'
    assert fakepage('<title>Age verification: enter date of birth</title><p>Restricted</p>')['status']=='age_check'
    for t in ('token','auth','signature','access_token','client_secret','apiKey'):rejected(r.safe,'https://example.com/?'+t+'=longvalue')
    for fragment in ('<p>How to verify your age online and protect your identity.</p>','<dialog hidden>Age verification</dialog>', '<div style="display: none" role="dialog">Are you 18 or older?</div>','<dialog>Verify your age</dialog>'):
        assert fakepage('<html><body>'+fragment+'<p>Normal visible product specifications here.</p></body></html>')['status']=='read'
    with patch('ddgs.DDGS') as fake, patch.object(r,'explicit_results',return_value=[]):
        fake.return_value.text.return_value=[{'href':'https://example.com/article','title':'A public article'}]
        for mode in ('on','moderate','off'):
            r.find('secret santa',mode)
            assert fake.return_value.text.call_args.kwargs['safesearch']==mode
        rejected(r.find,'words','invalid')
    print('PASS public query controls, sensitive values, false positives, search preferences')
    with patch.object(r,'raw',side_effect=fixture),patch.object(r,'pace'):
        for host in ('www.reddit.com','www.amazon.com','assets.s3.amazonaws.com'):
            url='https://'+host+'/guide';reset()
            assert r.get(url,time.monotonic()+4)[0]==url and len(history)==2
        assert not r.amazon('assets.s3.amazonaws.com')
        reset()
        info=r.discover('', ['https://www.amazon.com/dp/B07DC3XFYW'],[],[],True,2)
        assert len(info['pages'])==1 and len(history)==2
        policy=b'User-agent: *\nDisallow: /';reset()
        p=browser(url='https://www.reddit.com/r/sample/comments/1/')
        assert p['status']=='robots_denied' and history==['https://www.reddit.com/robots.txt'],p
        policy=b'User-agent: *\nAllow: /';reset()
        assert browser(url='https://example.com/denied')['status']=='http_denied'
        assert browser(url='https://example.com/age')['status']=='age_check'
        reset();p=browser(url='https://www.reddit.com/r/sample/comments/1/')
        assert p['status']=='rendered' and p['comments_read']==2 and p['comments'][1]['parent']=='c1',p
        assert p['alerts_dismissed']==1 and '0.45 mm' in str(p['comments']),p
        assert all(urlsplit(u).hostname=='www.reddit.com' and '/write' not in u for u in history)
        assert not any('/checkout' in x['url'] for x in p['links'])
        reset();p=browser(url='https://example.com/',search_text='secret santa')
        assert p.get('search_status')=='Public GET search submitted' and 'Public search returned' in str(p),p
        reset();p=browser(url='https://example.com/',follow_text='Details')
        assert p.get('followed_from') and p['source'].endswith('/details'),p
        print('PASS synthetic site decisions, HTTP, gate, visible article, live JS, dynamic reply, alert, GET form, link and no POST')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve();w.BOX=root/'Inbox';w.OUT=root/'Results'
        w.OUT.mkdir();folder=w.BOX/'Example';folder.mkdir(parents=True)
        for i in range(47):(folder/f'module{i}.py').write_text('x=1')
        (folder/'package.json').write_text('{"name":"fixture"}')
        (folder/'requirements.txt').write_text('example==1')
        (folder/'setup.py').write_text("raise RuntimeError('setup scripts are never executed')")
        got=json.loads(w.revise_project('Inbox/Example',[]))
        assert len(got['files'])==50 and not got['omitted_count'],got
        assert (root/got['relative_folder']/'setup.py').is_file()
        print('PASS staging 50 files with manifests and no package execution')
        for i in range(47,117):(folder/f'module{i}.py').write_text('x=1')
        import base64
        pixel=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=')
        for i in range(32):(folder/f'icon{i}.png').write_bytes(pixel)
        bigger=json.loads(w.revise_project('Inbox/Example',[]))
        assert len(bigger['files'])==152 and not bigger['omitted_count']
        def integrity():
            latest=json.loads(w.resume_project('Example'))['latest']
            assert latest['folder']==bigger['relative_folder']
            return latest['integrity']
        assert integrity()=='recorded files match'
        (root/bigger['relative_folder']/'icon31.png').write_bytes(b'changed')
        assert integrity().startswith('changed')
        assert (folder/'icon31.png').read_bytes()==pixel
        print('PASS resume 120 text files plus 32 images and detect a single changed asset')
if __name__=='__main__':
    demand(__debug__,'Assertions must be on')
    with patch.object(r.socket,'getaddrinfo',side_effect=AssertionError('Unexpected public lookup')):suite()
