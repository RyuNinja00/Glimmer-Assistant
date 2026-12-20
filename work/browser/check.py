from pathlib import Path
import sys,json,tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent))
from snapshot import *
sys.path.insert(0,str(D))
import workshop as w,browser_reader as b,research_tools as r
def run(**kwargs):return json.loads(b.browse(w,**kwargs))
with tempfile.TemporaryDirectory(dir=U) as root:
    w.BOX=Path(root)/'Inbox';w.BOX.mkdir()
    sample=w.BOX/'Thread.html'
    sample.write_text("""<!doctype html><title>Workshop discussion</title><main><h1>Test discussion</h1>
      <script>document.title="Script executed"</script>
      <p>Should I choose a 300 or a 350 frame for my project?</p>
      <shreddit-comment thingid="t1_a" permalink="https://www.reddit.com/r/example/comments/123/thread/a/"><div slot="comment"><p>I prefer the smaller frame.</p></div>
      <details><summary>Show replies</summary><shreddit-comment thingid="t1_b"><div slot="comment"><p>I need the larger frame for long panels.</p></div></shreddit-comment></details></shreddit-comment>
      <div data-comment-id="bottom" data-parent-id="t1_a"><div class="comment-body">A separate reply</div></div>
      <div data-comment-id="del"><p>[deleted]</p></div>"""+''.join(f'<article class="comment" id="r{i}"><p>Demo opinion {i}</p></article>' for i in range(7))+'</main>',encoding='utf8')
    with patch.object(r,'get',side_effect=AssertionError),patch.object(r,'raw',side_effect=AssertionError):
        p=run(saved_file='Inbox/Thread.html')
        print(ascii(str(p)[:780]),flush=True)
        assert p['title']=='Workshop discussion' and p['comments_read']==10 and p['expanded']==1
        assert p['comments'][1]['parent']=='t1_a' and p['comments'][2]['parent']=='t1_a' and 'long panels' not in p['comments'][0]['text']
        second=run(saved_file='Inbox/Thread.html',start_comment=p['next_comment'])
        assert len(second['comments'])==2 and second['comments'][-1]['id']=='r6'
        for h in ('www.reddit.com','old.reddit.com','redd.it'):
            assert run(url='https://'+h+'/r/VORONDesign/comments/1hg6ivf/')['status']=='reddit_manual'
        assert run(url='https://www.amazon.com/dp/B0BML6D125')['status']=='amazon_manual'
        sample.write_text('<main><div role="dialog">Verify your age</div><p>Protected text.</p></main>')
        p=run(saved_file='Inbox/Thread.html')
        assert p['status']=='age_check' and 'Protected' not in str(p)
    print('Offline Chromium, threading, paging, access controls and blocked script passed',flush=True)
    url='https://example.com/index'
    doc=b"""<!doctype html><title>Public test</title><main><p>Workshop demo public page</p></main>
    <script>document.querySelector('main').innerHTML+='<p>Rendered by JavaScript and ready to be read.</p>';fetch("http://127.0.0.1:8888/").catch(()=>{});</script>
    <a href="https://elsewhere.example.com/">Outside</a><a href="/checkout">Buy</a><a href="/guide">Documentation</a>"""
    with patch.object(r,'get',return_value=(url,'text/html',doc)),patch.object(r,'raw',side_effect=AssertionError):
        p=run(url=url,focus='Rendered JavaScript')
        assert 'Rendered by JavaScript' in str(p['passages']) and [a['url'] for a in p['links']]==['https://example.com/guide'],p
    print('Public inline JS rendered, action and offsite links excluded',flush=True)
    if 'live' in sys.argv:
        p=run(url='https://books.toscrape.com/',follow_text='Tipping the Velvet')
        print(p.get('title'),p.get('source'),p.get('static_assets'),p.get('status'),flush=True)
        assert 'tipping-the-velvet_999' in p['source'] and p.get('followed_from'),str(p)[:500]
        p=run(url='https://docs.python.org/3/library/statistics.html',focus='median outliers')
        print(ascii(p.get('passages'))[:410],p.get('static_assets'))
        assert 'outliers' in str(p['passages'])
