"""Only explicit public queries and URLs go online. No workspace text is passed to a provider."""
import ipaddress,re,socket,concurrent.futures
from urllib.parse import urlsplit,urljoin,quote
import requests
from lxml import html
def public(url):
    p=urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (443,None) or '\\' in url or '%' in p.netloc or p.hostname.lower().endswith(('.local','.internal','.localhost')):raise ValueError('Use a public HTTPS address')
    if any(not ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)):raise ValueError('Only public sources are supported')
    return url
def fetch(url,as_json=False):
    with requests.Session() as s:
        s.trust_env=False
        for _ in range(4):
            with s.get(public(url),allow_redirects=False,stream=True,timeout=(5,9),headers={'User-Agent':'GlimmerLab/1.0 Local research','Accept':'application/vnd.github+json' if as_json else 'text/html,text/plain'}) as r:
                if r.is_redirect:
                    url=urljoin(url,r.headers['Location']);continue
                r.raise_for_status()
                if as_json:return r.json()
                if not any(t in r.headers.get('Content-Type','') for t in ('text/plain','text/html','xhtml')):raise ValueError('Requires a text or HTML page')
                buf=bytearray()
                for chunk in r.iter_content(32768):
                    buf.extend(chunk)
                    if len(buf)>1500000:break
                if 'text/plain' in r.headers['Content-Type']:return url,buf.decode('utf8','replace')[:12000]
                page=html.fromstring(bytes(buf))
                for node in page.xpath('//script|//style|//nav|//footer|//noscript|//form|//svg|//aside'):node.drop_tree()
                body=(page.xpath('//article|//main') or [page])[0]
                return url,' '.join(body.text_content().split())[:12000]
    raise ValueError('Too many redirects')
def research(term):
    if term.startswith('https://'):
        hits=[dict(title=urlsplit(u).hostname,href=u,body='') for u in term.split()[:5]]
    else:
        from ddgs import DDGS
        hits=[]
        for backend in ('auto','bing','duckduckgo'):
            try:hits=list(DDGS(timeout=12).text(term,max_results=8,backend=backend))
            except Exception:continue
            if any(h.get('href','').startswith('https://') for h in hits):break
    seen=set();chosen=[]
    for h in hits:
        link=h.get('href','')
        if link.startswith('https://') and link not in seen:chosen.append(h);seen.add(link)
        if len(chosen)>=5:break
    def read(h):
        try:
            url,t=fetch(h['href'])
            if len(t)<100:raise ValueError('empty')
            return [h['title'],url,'page excerpt',t[:4900]]
        except Exception:return [h['title'],h['href'],'search snippet only',h.get('body','')[:800]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:rows=[r for r in ex.map(read,chosen) if r[-1]]
    if not rows:raise ValueError('No readable sources. Try a public HTTPS link or a different phrase.')
    return rows
def github(repo):
    repo=repo.strip().removeprefix('https://github.com/').rstrip('/').removesuffix('.git')
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',repo) or '..' in repo:raise ValueError('Use owner/repository for a public GitHub repository')
    base='https://api.github.com/repos/'+repo
    a=fetch(base,True)
    link=a['html_url']
    rows=[[repo,link,'GitHub metadata',str({k:a[k] for k in ('description','default_branch','pushed_at','open_issues_count','language','archived')})]]
    for path,title in [('/commits?per_page=6','Recent commits'),('/issues?state=open&per_page=8','Open issues and PRs'),('/readme','README')]:
        try:
            x=fetch(base+path,True)
            if path=='/readme':
                import base64
                rows.append([title,x['html_url'],'README excerpt',base64.b64decode(x['content']).decode('utf8','replace')[:5500]])
            else:
                for item in x:
                    text=item.get('title') or item.get('commit',{}).get('message','')
                    rows.append([text[:140],item['html_url'],title,(text+'\n'+(item.get('body') or ''))[:550]])
        except Exception:continue
    return rows
