import sys,time,json,tempfile
from pathlib import Path
from unittest.mock import patch
U=Path(__file__).parent
sys.path.insert(0,str(U.parent.parent/'outputs/Glimmer-Studio'))
import research_tools as r,workshop as w
url='https://shop.example.com/product/1'
def reject(fn,*a):
    try:fn(*a)
    except ValueError:return
    raise AssertionError(str(a))
for u in ['https://127.0.0.1/','https://[::1]/','http://example.com/','https://user:pw@example.com','https://x.local','https://shop.example.com/cart','https://example.com/?token=key','https://shop.example.com/checkout','https://example.com:80/','https://example.com/a?redirect=foo']:
    reject(r.safe,u)
with patch.object(r.socket,'getaddrinfo',return_value=[(0,0,0,0,('10.0.0.2',443))]):reject(r.resolve,'shop.example.com')
assert r.safe('https://www.amazon.com/x/dp/B0BML6D125?tag=track')=='https://www.amazon.com/dp/B0BML6D125'
with patch.object(r,'pace'),patch.object(r,'raw',return_value=(200,'text/plain',b'User-agent: *\nDisallow: /','')) as policy:
    reject(r.get,'https://www.amazon.com/dp/B0BML6D125',time.monotonic()+3)
    assert policy.call_args.args[0]=='https://www.amazon.com/robots.txt'
r.ROBOTS.clear()
with patch.object(r,'pace'),patch.object(r,'raw',return_value=(200,'text/plain',b'User-agent: *\nDisallow: /product/*','')):
    reject(r.allowed,url,time.monotonic()+5)
with patch.object(r,'allowed',return_value=0),patch.object(r,'pace'),patch.object(r,'raw',return_value=(302,'',b'','https://127.0.0.1/')):
    reject(r.get,url,time.monotonic()+5)
print('URL, private DNS, redirects, robots, ASIN canonicalization, dynamic site-rule enforcement passed')
ld='<script type="application/ld+json">'+json.dumps({'@graph':[{'@type':'Product','name':'=A1','offers':{'price':'29.90','priceCurrency':'USD','availability':'https://schema.org/InStock','seller':{'name':'Store'}}}]})+'</script>'
def page(html):return r.parse(url,'text/html',('<html><head><title>Store</title>'+ld+'</head><body>'+html+'</body></html>').encode(),set(),True)
for prompt in ['Are you 18 or older?','Please verify your age','Enter your date of birth','Confirm you are over 21','Age verification','You must be 18 to continue']:
    rec,links=page('<div role="dialog">'+prompt+'</div><a href="/products/secret">Hidden</a>')
    assert rec['status']=='age_check' and not links and 'offers' not in rec and 'evidence' not in rec,rec
assert page('Verify you are human')[0]['status']=='manual_review'
assert page('Article about age verification technology')[0]['status']=='listing'
print('Six age prompts suppressed, CAPTCHA stopped and article false-positive check passed')
with patch.object(r,'get',side_effect=lambda u,d:(u,'text/html',(('<dialog open>Verify your age</dialog>' if 'shop.' in u else '<p>Item</p>')+ld).encode())):
    info=r.discover('',[url,'https://shop.example.com/product/2','https://demo.example.com/products/item'],[],[],True,4)
    assert [p['status'] for p in info['pages']]==['age_check','listing'],info
assert r.variant_score({'sku':'B7-S0350-BLK'},{'350','black'})>r.variant_score({'sku':'B7-S0250-BLK'},{'350','black'})
assert not r.match_item('Brake Rotor Gauge Digital Caliper 3.25-Inch',{'6','inch','caliper'})
print('Blocked host isolated, second store carried on, variant checks passed')
with tempfile.TemporaryDirectory(dir=U) as tmp:
    w.BOX=Path(tmp)/'Inbox';w.BOX.mkdir();w.OUT=Path(tmp)/'Results';w.OUT.mkdir()
    doc=dict(offers=[dict(asin='B0BML6D125',title='=A1<script>X</script>',price=24,currency='USD',pack=2,shipping=4),dict(title='Other',url=url,price='16.99',currency='USD')])
    (w.BOX/'Offers.json').write_text(json.dumps(doc))
    with patch.object(r,'get',side_effect=AssertionError),patch.object(r,'find',side_effect=AssertionError):
        data=r.reviewed(w,['Inbox/Offers.json'])
        rows=data['pages'][0]['offers']
        assert rows[0]['unit_with_shipping']=='14.0000' and 'before_tax' not in rows[1]
        result=json.loads(r.publish(w,data,True))
        dest=Path(tmp)/result['folder']
        assert '<script>' not in (dest/'Review.html').read_text('utf8')
        assert "'=A1" in (dest/'offers.csv').read_text('utf-8-sig')
        assert json.loads((dest/'sources.json').read_bytes())['pages'][0]['offers']==rows
    import pymupdf
    with pymupdf.open() as doc:
        p=doc.new_page();p.insert_text((30,70),'Synthetic specification. Maximum working gap 2.5 mm.')
        result,_=r.parse(url,'application/pdf',doc.tobytes(),{'gap'},False)
        assert '2.5 mm' in result['evidence'][0]
print('Offline JSON, unknown shipping, unit price, HTML/CSV safety, PDF citation and output files passed')
