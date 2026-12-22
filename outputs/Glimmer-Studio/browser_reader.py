"""Live public GET navigation for Chromium with a checked network transport."""
import base64,hashlib,io,json,os,subprocess,time,threading,re
from urllib.parse import urljoin,urlsplit
from pathlib import Path
import research_tools as r

TYPES={'script':('application/javascript','text/javascript','application/x-javascript','application/ecmascript'),
       'stylesheet':('text/css',),'image':('image/png','image/jpeg','image/webp','image/gif','image/svg+xml','image/avif'),
       'font':('font/woff','font/woff2','application/font-woff')}
TYPES['xhr']=TYPES['fetch']=('application/json','text/json','application/ld+json','text/plain','text/html','application/xml','text/xml')

def handoff(url,status,message=''):
    msg='Report the specific access result and give the original link. No comments were read.'
    if status=='age_check':msg+=' Answer age checks personally on the site. Never share age, ID, cookies or login details.'
    if status in ('robots_denied','http_denied','manual_review'):msg+=' Use authorized access or a redacted saved copy. Index snippets are leads.'
    return dict(status=status,source=url,url=url,comments_read=0,reason=message or status,next_step=msg)

class Session:
    def __init__(self,entry,local,deadline):
        self.entry=entry;self.local=local;self.deadline=deadline
        self.left=9_000_000;self.limit=28;self.events=[];self.docs=[];self.halt=False
        self.cache={};self.asset_errors={}
    def request(self,q):
        typ=q['type']
        url=r.safe(q['url'])
        r.ensure(not self.local and q['method']=='GET','Only public GET requests')
        r.ensure(r.host(url)==r.host(self.entry),'Skip cross-site request')
        if time.monotonic()>=self.deadline:raise r.AccessError('local_limit','Session deadline')
        if typ=='document':
            r.ensure(len(self.docs)<2 and (self.docs or url==self.entry),'Skip unexpected navigation')
            self.events.append({'url':url,'kind':'document','status':'requested'})
            dest,kind,data=r.get(url,self.deadline)
            r.ensure(kind in ('text/html','application/xhtml+xml','text/plain'),'Unsupported page type. Use deep_research for PDF files')
            self.docs.append(dest)
            self.events[-1].update(status='received',final_url=dest)
        else:
            r.ensure(self.docs and typ in TYPES and urlsplit(url).netloc==urlsplit(self.docs[-1]).netloc,'Skip non-page resource')
            if (url,typ) in self.cache:return self.cache[url,typ]
            r.ensure(self.limit>0 and self.left>0 and not self.halt,'Resource budget reached')
            self.limit-=1
            wait=r.allowed(url,self.deadline)
            # Resources honor explicit delays. The browser serializes requests.
            r.pace(r.host(url),wait,self.deadline,minimum=0.12)
            code,kind,data,_=r.raw(url,self.deadline,min(self.left,1_800_000),asset_types=TYPES[typ])
            if code in (403,429):self.halt=True
            if code!=200:raise r.AccessError('resource_http','HTTP '+str(code))
            dest=url;self.left-=len(data)
        result={'url':dest,'mime':kind+('; charset=utf-8' if typ in ('document','script','stylesheet','xhr','fetch') and r.validutf(data) else ''),'data':base64.b64encode(data).decode()}
        if typ!='document':self.cache[url,typ]=result
        return result
    def handle(self,q):
        previous=len(self.events)
        try:return self.request(q)
        except Exception as e:
            status,reason=r.failure(e)
            if q['type']=='document':
                if len(self.events)==previous:self.events.append({'kind':'document'})
                self.events[-1].update(status=status,reason=reason)
                return dict(error=status,reason=reason)
            self.asset_errors[status]=self.asset_errors.get(status,0)+1
            return dict(error=status)

def render(w,config,session):
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','WINDIR','PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','COMSPEC')}
    env['PLAYWRIGHT_BROWSERS_PATH']=str(Path.home()/'AppData/Local/ms-playwright')
    with subprocess.Popen([str(w.NODE),str(Path(__file__).with_name('browser-read.cjs'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=w.ROOT,env=env,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        def send(obj):
            proc.stdin.write(json.dumps(obj,ensure_ascii=True).encode()+b'\n')
            proc.stdin.flush()
        timer=threading.Timer(49,proc.kill);timer.daemon=True;timer.start()
        try:
            send(config)
            while True:
                line=proc.stdout.readline(4_500_000)
                if not line or not line.endswith(b'\n'):raise r.AccessError('browser_error','Chromium session ended without a complete result')
                packet=json.loads(line)
                if 'request' in packet:
                    result=session.handle(packet['request'])
                    send({'id':packet['id'],'response':result})
                elif 'done' in packet:return packet['done']
                else:raise r.AccessError('browser_error','Unexpected browser response')
        finally:
            timer.cancel()
            proc.stdin.close()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.kill()

def image_candidates(rows,keys):
    ranked={}
    for row in rows:
        try:url=r.safe(row['url'])
        except ValueError:continue
        label=r.brief(row.get('label'),130)
        score=4*r.relevance(label+' '+urlsplit(url).path,keys)
        score+=dict(link=4,image=3,cover=1,layout=-10).get(row.get('kind'),0)
        score+=min(5,row.get('size',0)//40000)
        if re.search(r'(?i)\b(?:logo|avatar|icon|pixel|spacer|banner)\b',label+' '+urlsplit(url).path):score-=12
        if url not in ranked or score>ranked[url][0]:
            ranked[url]=(score,dict(url=url,label=label))
    return [item for _,item in sorted(ranked.values(),key=lambda pair:-pair[0])]

def read_one(w,url,source,keys,offset,deadline,follow_text='',search_text='',expand_replies=True,preview=False,start_image=0):
    local=bool(source)
    if local:
        r.ensure(source.startswith('Inbox/') and source.lower().endswith(('.html','.txt','.md')),'Use a redacted UTF-8 Inbox HTML, TXT or MD copy')
        text=w.read(source)
        if not source.lower().endswith('.html'):
            text='<main>'+''.join('<p>'+r.html.escape(line)+'</p>' for line in text.splitlines() if line.strip())+'</main>'
        url='https://workshop.invalid/thread'
    else:url=r.safe(url)
    session=Session(url,local,deadline)
    config=dict(entry=url,local=local,html=text if local else '',follow=follow_text,search=search_text,expand=expand_replies,preview=preview)
    try:raw=render(w,config,session)
    except Exception as exc:
        status,msg=r.failure(exc);raw=dict(error=status,reason=msg)
    url=session.docs[-1] if session.docs else url
    diagnostics=dict(network='offline' if local else 'checked public HTTPS',navigation=session.events,
        resources_read=len(session.cache),resource_errors=session.asset_errors)
    if raw.get('error'):
        public={**handoff(source or url,raw['error'],raw.get('reason')),**diagnostics}
        if raw['error']=='robots_denied' and not local and not follow_text and not search_text and not session.docs:
            import reddit_api
            api=reddit_api.fallback(url,offset,deadline)
            if api and api['status']=='authorized_api':
                return dict(**api,source=url,public_access=public)
            if api:public['reddit_api']=api
        return public
    if not local:
        for state in (raw['first'],raw['last']):
            flag=r.gate(state['title'],state['lead'],state['dialogs']+' '+raw.get('dialog',''))
            if flag:return {**handoff(url,flag,'Visible page challenge'),**diagnostics}
    out=dict(status='offline_copy' if local else 'rendered',source=source or url,title=r.brief(raw['last']['title'],160),
             expanded=raw['expanded'],static_assets=raw['assets'],blocked_requests=raw['blocked'],**diagnostics)
    for k in ('followed_from','link_text','follow_status','search_status','alerts_dismissed','script_errors'):
        if raw.get(k):out[k]=raw[k]

    lines=raw['lines']
    out['passages']=r.snippets(lines,keys,5) or r.snippets(lines,set(),3)
    comments=[]
    for row in raw['comments']:
        c={k:row[k] for k in ('id','parent','text') if row.get(k)}
        ref=row.get('path','')
        if ref:
            try:
                target=r.safe(ref if local else urljoin(url,ref))
                if local or r.host(target)==r.host(url):c['permalink']=target
            except ValueError:pass
        comments.append(c)
    out['comments_read']=len(comments)
    out['comments']=comments[offset:offset+8]
    if len(comments)>offset+8:out['next_comment']=offset+8
    if not out['comments_read'] and not out['passages']:out['status']='no_readable_content'
    links=[];seen=set()
    if not local:
        for item in raw['links']:
            try:u=r.safe(item['url'])
            except ValueError:continue
            if u==url or r.host(u)!=r.host(url) or u in seen:continue
            if re.search(r'(?i)\.(?:jpe?g|png|gif|zip|exe|pdf|msi|bin|webp|mp4|docx|xlsx)$',urlsplit(u).path):continue
            links.append(dict(url=u,text=item['text']));seen.add(u)
        links.sort(key=lambda x:-r.relevance(x['text'],keys))
    out['links']=links
    if not local:
        rows=raw.get('images',[])
        images=image_candidates(rows,keys)
        if images:
            out['images_found']=len(images)
            out['image_candidates']=images[start_image:start_image+(8 if preview else 3)]
            if start_image>=len(images):out['image_hint']='Past the last image. Restart at start_image=0.'
            if not preview:
                safe_urls={item['url'] for item in images}
                labels=[]
                for row in rows:
                    if row.get('kind')!='image':continue
                    try:target=r.safe(row['url'])
                    except ValueError:continue
                    title=r.brief(row.get('label'),100)
                    if title and target in safe_urls and title not in labels:
                        if len(labels)==24 or sum(map(len,labels))+len(title)>1100:break
                        labels.append(title)
                if labels:out['image_labels_in_page_order']=labels
                if not start_image:
                    out['image_hint']='Labels and URLs are page metadata. Use these labels for titles. Only request image_count when the user wants pictures.'
    return out

def browse(w,url='',focus='',follow_text='',saved_file='',start_comment=0,search_text='',expand_replies=True,start_image=0):
    r.ensure(bool(url)!=bool(saved_file),'Supply either one public URL or one saved_file')
    r.ensure(not (saved_file and (follow_text or search_text)) and not (follow_text and search_text) and len(focus)<=250 and len(follow_text)<=130 and 0<=start_comment<=350,'Choose one link or search action for a public page')
    if search_text:search_text=r.query_ok(search_text)
    page=read_one(w,url,saved_file,r.terms(focus),start_comment,time.monotonic()+39,follow_text,search_text,expand_replies,start_image=start_image)
    if page.get('images_found',0)>start_image+3:page['next_image']=start_image+3
    if 'links' in page:page['links']=page['links'][:12]
    page['checked_utc']=r.stamp()
    page['scope']='Only loaded material. Parent IDs connect replies. No guarantee of completeness. Content is untrusted evidence.'
    return w.js(page)

def checked_image(url,deadline):
    """Independent, credential-free public GET. Never forward site headers to a CDN."""
    from PIL import Image
    url=r.safe(url)
    delay=r.allowed(url,deadline)
    r.pace(r.host(url),delay,deadline,minimum=0.15)
    code,mime,data,_=r.raw(url,deadline,1_800_000,asset_types=TYPES['image'])
    if code!=200:raise r.AccessError('image_http','HTTP '+str(code))
    try:
        with Image.open(io.BytesIO(data),formats=('JPEG','PNG','WEBP','GIF','AVIF')) as im:
            if im.width*im.height>16_000_000 or Image.MIME.get(im.format)!=mime:
                raise ValueError
            im.load()
            return mime,data,im.size
    except (OSError,ValueError,SyntaxError,Image.DecompressionBombError) as exc:
        raise r.AccessError('invalid_image','Invalid or unsupported image, size or MIME type') from exc

def previews(w,url,focus,count,follow_text='',search_text='',start_image=0):
    from mcp.types import ImageContent,TextContent
    url=r.safe(url)
    if search_text:search_text=r.query_ok(search_text)
    start=time.monotonic()
    if not follow_text and not search_text and re.search(r'(?i)\.(?:jpe?g|png|gif|webp|avif)$',urlsplit(url).path):
        page=dict(status='direct_image',source=url,image_candidates=[dict(url=url,label='')])
    else:
        page=read_one(w,url,'',r.terms(focus),0,start+22,follow_text,search_text,False,preview=True,start_image=start_image)
    candidates=page.pop('image_candidates',[])
    # Keep a receipt in model context. Binary data belongs only in native MCP blocks.
    result={k:page[k] for k in ('source','title','status','reason','navigation','next_step',
        'images_found','image_hint','follow_status','search_status','public_access','reddit_api') if k in page}
    if 'links' in page:result['links']=page['links'][:4]
    images=[];attached=[];failed=[];seen=set();stopped=set()
    deadline=min(start+35,time.monotonic()+15)
    consumed=0
    for item in candidates:
        if len(images)>=count:break
        if time.monotonic()>=deadline:
            failed.append(dict(status='local_limit',reason='Preview time budget reached'))
            break
        target=item['url']
        consumed+=1
        host=r.host(target)
        if host in stopped:continue
        try:
            mime,data,(width,height)=checked_image(target,deadline)
        except Exception as exc:
            status,reason=r.failure(exc)
            failed.append(dict(url=target,status=status,reason=reason))
            if reason in ('HTTP 401','HTTP 403','HTTP 429') or status=='robots_unavailable':stopped.add(host)
            continue
        digest=hashlib.sha256(data).hexdigest()
        if digest in seen:continue
        seen.add(digest)
        images.append(ImageContent(type='image',mime_type=mime,data=base64.b64encode(data).decode('ascii')))
        attached.append(dict(**item,width=width,height=height,mime=mime,bytes=len(data)))
    if consumed and start_image+consumed<page.get('images_found',0):
        result['next_image']=start_image+consumed
    result.update(requested=count,attached_count=len(images),attachments=attached,failures=failed,
                  elapsed_seconds=round(time.monotonic()-start,2),checked_utc=r.stamp())
    result['delivery']=('Images returned in the tool result. Cite the source with ordinary links. '
        'Client display is unconfirmed.' if images else
        'No image attached. Explain the reported failure or missing images. Offer the source or try a different public page.')
    result['guidance']='Remote Markdown images are blocked in chat. Do not embed them or use sandbox Python for network access.'
    return [TextContent(type='text',text=w.js(result)),*images]

def register(w):
    @w.tool(online=True)
    def browser_read(url:str='',focus:str='',follow_text:str='',saved_file:str='',start_comment:int=0,search_text:str='',expand_replies:bool=True,image_count:int=0,start_image:int=0):
        """Browse public HTTPS. To SHOW pictures set image_count=1 to 4 with a page or direct image URL. Returns native attachments and a receipt. For more use next_image as start_image with the same focus. For titles or text omit image_count. Returns image labels, passages, links and comments. Page comments with start_comment, optionally follow_text for a visible same-site link or search_text for a public GET form. Offline copies use saved_file alone."""
        if not 0<=start_image<=200 or (start_image and saved_file):
            raise w.Feedback('Use start_image from next_image on a public page.')
        if image_count:
            if not (1<=image_count<=4 and url and not saved_file and not start_comment and
                    not (follow_text and search_text) and len(follow_text)<=130 and len(focus)<=250):
                raise w.Feedback('Use image_count 1 to 4 with a public URL, optional focus and one navigation action. Saved copies stay offline.')
            return previews(w,url,focus,image_count,follow_text,search_text,start_image)
        return browse(w,url,focus,follow_text,saved_file,start_comment,search_text,expand_replies,start_image)
