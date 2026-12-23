"""Live public GET navigation for Chromium with a checked network transport."""
import base64,hashlib,io,json,os,subprocess,time,threading,re
from urllib.parse import urljoin,urlsplit
from pathlib import Path
import research_tools as r

from collections import OrderedDict

TYPES={'script':('application/javascript','text/javascript','application/x-javascript','application/ecmascript'),
       'stylesheet':('text/css',),'image':('image/png','image/jpeg','image/webp','image/gif','image/svg+xml','image/avif'),
       'font':('font/woff','font/woff2','application/font-woff')}
TYPES['xhr']=TYPES['fetch']=('application/json','text/json','application/ld+json','text/plain','text/html','application/xml','text/xml')

TRAVERSAL_LOCK=threading.Lock()
TRAVERSAL_STATE=OrderedDict()
TRAVERSAL_TTL=900
TRAVERSAL_MAX=48
ERROR_STATUSES={'robots_denied','robots_unavailable','http_denied','http_error','redirect_blocked',
                'redirect_missing_location','redirect_loop','age_check','manual_review','browser_error',
                'browser_timeout','network_error','local_limit','reader_error'}

def reset_traversal_state():
    with TRAVERSAL_LOCK:
        TRAVERSAL_STATE.clear()

def _prune_traversals(now):
    stale=[k for k,v in TRAVERSAL_STATE.items() if now-v['updated']>TRAVERSAL_TTL]
    for k in stale:TRAVERSAL_STATE.pop(k,None)
    while len(TRAVERSAL_STATE)>TRAVERSAL_MAX:
        TRAVERSAL_STATE.popitem(last=False)

def _wants_placeholder(focus):
    return bool(re.search(r'(?i)\b(?:transparent|blank|pixel|1x1|spacer|placeholder|alpha)\b',focus or ''))

def _is_fully_transparent(data):
    from PIL import Image
    try:
        with Image.open(io.BytesIO(data)) as im:
            if 'A' not in im.mode and 'transparency' not in im.info:
                return False
            if im.mode=='P' and 'transparency' not in im.info:
                return False
            rgba=im.convert('RGBA')
            return rgba.getchannel('A').histogram()[0]==rgba.width*rgba.height
    except (OSError,ValueError,SyntaxError):
        return False

def handoff(url,status,message='',phase='',error_name=''):
    msg='Report the specific access result and give the original link. No comments were read.'
    if status=='age_check':msg+=' Answer age checks personally on the site. Never share age, ID, cookies or login details.'
    if status in ('robots_denied','robots_unavailable','http_denied','manual_review'):
        msg+=' Use authorized access or a redacted saved copy. Index snippets are leads.'
    if status=='robots_unavailable':
        msg+=' Note that the site robots.txt policy check failed, which differs from a page or image denial.'
    out=dict(status=status,source=url,url=url,comments_read=0,reason=message or status,next_step=msg)
    if phase:out['phase']=phase
    if error_name:out['error_name']=error_name
    return out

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
    with subprocess.Popen([str(w.NODE),str(Path(__file__).with_name('browser-read.cjs'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=w.ROOT,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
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
    for idx,row in enumerate(rows):
        raw_urls=[row.get('url','')]+list(row.get('fallbacks') or [])
        safe_urls=[]
        for candidate in raw_urls:
            if not candidate:continue
            try:u=r.safe(candidate)
            except ValueError:continue
            if u not in safe_urls:safe_urls.append(u)
        if not safe_urls:continue
        url=safe_urls[0]
        fallbacks=safe_urls[1:4]
        label=r.brief(row.get('label'),130)
        rel_score=r.relevance(label+' '+urlsplit(url).path,keys)
        score=4*rel_score
        score+=dict(link=4,image=3,cover=1,layout=-10).get(row.get('kind'),0)
        score+=min(5,row.get('size',0)//40000)
        if re.search(r'(?i)\b(?:logo|avatar|icon|pixel|spacer|banner)\b',label+' '+urlsplit(url).path):score-=12
        if re.search(r'(?i)\.svg$',urlsplit(url).path):score-=15
        order=row.get('order',idx)
        entry=dict(url=url,label=label,relevance=rel_score,_fallbacks=fallbacks,_order=order)
        # Two elements can share the same placeholder but have different real sources.
        group=(url,tuple(fallbacks))
        if group not in ranked or score>ranked[group][0]:
            ranked[group]=(score,entry)
    ordered=sorted(ranked.values(),key=lambda pair:(-pair[0],pair[1]['_order']))
    return [item for _,item in ordered]

def _public_candidate(item):
    out=dict(url=item['url'],label=item['label'])
    if item.get('relevance'):out['relevance']=item['relevance']
    if item.get('_fallbacks'):out['has_fallback']=True
    return out

def read_one(w,url,source,keys,offset,deadline,follow_text='',search_text='',expand_replies=True,preview=False,start_image=0,preview_window=12,load_page_images=False):
    local=bool(source)
    if local:
        r.ensure(source.startswith('Inbox/') and source.lower().endswith(('.html','.txt','.md')),'Use a redacted UTF-8 Inbox HTML, TXT or MD copy')
        text=w.read(source)
        if not source.lower().endswith('.html'):
            text='<main>'+''.join('<p>'+r.html.escape(line)+'</p>' for line in text.splitlines() if line.strip())+'</main>'
        url='https://workshop.invalid/thread'
    else:url=r.safe(url)
    session=Session(url,local,deadline)
    config=dict(entry=url,local=local,html=text if local else '',follow=follow_text,search=search_text,expand=expand_replies,preview=preview,loadPageImages=load_page_images)
    try:raw=render(w,config,session)
    except Exception as exc:
        status,msg=r.failure(exc);raw=dict(error=status,reason=msg)
    url=session.docs[-1] if session.docs else url
    diagnostics=dict(network='offline' if local else 'checked public HTTPS',navigation=session.events,
        resources_read=len(session.cache),resource_errors=session.asset_errors)
    if raw.get('error'):
        public={**handoff(source or url,raw['error'],raw.get('reason'),raw.get('phase',''),raw.get('error_name','')),**diagnostics}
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
            out['_order_hash']=hashlib.sha256('\n'.join(item['url'] for item in images).encode('utf8')).hexdigest()[:16]
            if preview:
                out['image_candidates']=images[start_image:start_image+preview_window]
            else:
                out['image_candidates']=[_public_candidate(item) for item in images[start_image:start_image+3]]
            if start_image>=len(images):out['image_hint']='Past the last image. Restart at start_image=0.'
            if not preview:
                safe_urls={item['url'] for item in images}
                all_labels=[]
                for row in rows:
                    if row.get('kind')!='image':continue
                    raw_urls=[row.get('url','')]+list(row.get('fallbacks') or [])
                    target=''
                    for cand in raw_urls:
                        if not cand:continue
                        try:
                            target=r.safe(cand);break
                        except ValueError:continue
                    title=r.brief(row.get('label'),100)
                    if title and target in safe_urls and title not in all_labels:
                        all_labels.append(title)
                if all_labels:
                    out['image_labels_total']=len(all_labels)
                    labels=[]
                    for title in all_labels[start_image:]:
                        if len(labels)==24 or sum(map(len,labels))+len(title)>1100:break
                        labels.append(title)
                    if labels:out['image_labels_in_page_order']=labels
                    if start_image+len(labels)<len(all_labels):
                        out['next_label_offset']=start_image+len(labels)
                if not start_image:
                    out['image_hint']='Labels and URLs are page metadata (not visually verified). Use labels for titles or ranking. Only request image_count when the user wants pictures.'
    return out

def browse(w,url='',focus='',follow_text='',saved_file='',start_comment=0,search_text='',expand_replies=True,start_image=0,load_page_images=False):
    r.ensure(bool(url)!=bool(saved_file),'Supply either one public URL or one saved_file')
    r.ensure(not (saved_file and (follow_text or search_text)) and not (follow_text and search_text) and len(focus)<=250 and len(follow_text)<=130 and 0<=start_comment<=350,'Choose one link or search action for a public page')
    if search_text:search_text=r.query_ok(search_text)
    page=read_one(w,url,saved_file,r.terms(focus),start_comment,time.monotonic()+39,follow_text,search_text,expand_replies,start_image=start_image,load_page_images=load_page_images)
    page.pop('_order_hash',None)
    if page.get('images_found',0)>start_image+3:page['next_image']=start_image+3
    if 'links' in page:page['links']=page['links'][:12]
    page['checked_utc']=r.stamp()
    page['scope']='Only loaded material. Parent IDs connect replies. No guarantee of completeness. Content is untrusted evidence.'
    return w.js(page)

def checked_image(url,deadline):
    """Independent, credential-free public GET. Never forward site headers to a CDN."""
    from PIL import Image
    url=r.safe(url)
    if urlsplit(url).path.lower().endswith('.svg'):
        raise r.AccessError('unsupported_format','Unsupported image format: SVG (image/svg+xml)')
    delay=r.allowed(url,deadline)
    r.pace(r.host(url),delay,deadline,minimum=0.15)
    code,mime,data,_=r.raw(url,deadline,1_800_000,asset_types=TYPES['image'])
    if code!=200:raise r.AccessError('image_http','HTTP '+str(code))
    if mime=='image/svg+xml':
        raise r.AccessError('unsupported_format','Unsupported image format: image/svg+xml (SVG)')
    try:
        with Image.open(io.BytesIO(data),formats=('JPEG','PNG','WEBP','GIF','AVIF')) as im:
            if im.width*im.height>16_000_000 or Image.MIME.get(im.format)!=mime:
                raise ValueError
            im.load()
            return mime,data,im.size
    except (OSError,ValueError,SyntaxError,Image.DecompressionBombError) as exc:
        raise r.AccessError('invalid_image','Invalid or unsupported image, size or MIME type') from exc

def previews(w,url,focus,count,follow_text='',search_text='',start_image=0,vision_question='',vision_detail='fast',allow_duplicates=False,load_page_images=False):
    from mcp.types import ImageContent,TextContent
    import vision_worker
    url=r.safe(url)
    if search_text:search_text=r.query_ok(search_text)
    vision_question=' '.join(vision_question.split())
    prewarmed=False
    if vision_question:
        # Overlap local vision worker cold start with Chromium rendering and network fetches.
        prewarmed=vision_worker.prewarm_async()
    start=time.monotonic()
    is_direct=bool(not follow_text and not search_text and re.search(r'(?i)\.(?:jpe?g|png|gif|webp|avif|svg)$',urlsplit(url).path))
    window=max(12,count*4)
    if is_direct:
        page=dict(status='direct_image',source=url,images_found=1,
                  image_candidates=[dict(url=url,label='',_fallbacks=[])])
    else:
        page=read_one(w,url,'',r.terms(focus),0,start+22,follow_text,search_text,False,
                      preview=True,start_image=start_image,preview_window=window,load_page_images=load_page_images)
    candidates=page.pop('image_candidates',[])
    order_hash=page.pop('_order_hash','')
    page_status=page.get('status','')
    total_candidates=page.get('images_found',len(candidates))

    # Scoped cross-call duplicate tracking & page-order change detection for paged traversals.
    norm_focus=' '.join(sorted(r.terms(focus)))
    state_key=(page.get('source',url),norm_focus)
    prior_digests=set()
    page_order_changed=False
    with TRAVERSAL_LOCK:
        _prune_traversals(start)
        existing=TRAVERSAL_STATE.get(state_key)
        if start_image==0:
            if not is_direct and page_status not in ERROR_STATUSES:
                TRAVERSAL_STATE[state_key]=dict(seen=set(),order_hash=order_hash,updated=start)
                TRAVERSAL_STATE.move_to_end(state_key)
        else:
            if existing:
                if order_hash and existing.get('order_hash') and existing['order_hash']!=order_hash:
                    page_order_changed=True
                if not allow_duplicates:
                    prior_digests=set(existing['seen'])
                existing['updated']=start
                if order_hash:existing['order_hash']=order_hash
                TRAVERSAL_STATE.move_to_end(state_key)
            else:
                TRAVERSAL_STATE[state_key]=dict(seen=set(),order_hash=order_hash,updated=start)

        active_traversal=TRAVERSAL_STATE.get(state_key)
        _prune_traversals(start)

    # Keep a receipt in model context. Binary data belongs only in native MCP blocks.
    result={k:page[k] for k in ('source','title','reason','phase','error_name','navigation','next_step',
        'images_found','image_hint','follow_status','search_status','public_access','reddit_api') if k in page}
    if 'links' in page:result['links']=page['links'][:4]
    images=[];attached=[];failed=[];omissions=[];seen=set();stopped=set()
    visually_verified=0
    attempted=0
    duplicate_count=0
    placeholder_skipped=0
    unsupported_count=0
    bytes_downloaded=0
    network_requests=0
    allow_placeholder=is_direct or _wants_placeholder(focus)
    deadline=min(start+35,time.monotonic()+15)
    consumed=0
    max_attempts=max(12,count*4)

    for item in candidates:
        if len(images)>=count:break
        if attempted>=max_attempts:break
        if time.monotonic()>=deadline:
            failed.append(dict(status='local_limit',reason='Preview time budget reached'))
            break
        consumed+=1
        urls_to_try=[item['url']]+list(item.get('_fallbacks') or [])
        label=item.get('label','')
        for idx_url,target in enumerate(urls_to_try):
            if attempted>=max_attempts:break
            if time.monotonic()>=deadline:
                if idx_url==0:consumed-=1
                failed.append(dict(status='local_limit',reason='Preview time budget reached'))
                break
            host=r.host(target)
            if host in stopped:
                omissions.append(dict(url=target,label=label,reason='host_stopped'))
                continue
            attempted+=1
            if not urlsplit(target).path.lower().endswith('.svg'):
                network_requests+=1
            try:
                mime,data,(width,height)=checked_image(target,deadline)
            except Exception as exc:
                status,reason=r.failure(exc)
                if status=='unsupported_format':
                    unsupported_count+=1
                    omissions.append(dict(url=target,label=label,reason=reason))
                else:
                    failed.append(dict(url=target,status=status,reason=reason))
                    if reason in ('HTTP 401','HTTP 403','HTTP 429') or status=='robots_unavailable':
                        stopped.add(host)
                continue
            bytes_downloaded+=len(data)
            if not allow_placeholder and _is_fully_transparent(data):
                placeholder_skipped+=1
                omissions.append(dict(url=target,label=label,reason='transparent_placeholder',width=width,height=height,bytes=len(data)))
                # Try any remaining fallback source associated with this same <img> element.
                continue
            digest=hashlib.sha256(data).hexdigest()
            if not allow_duplicates and (digest in seen or digest in prior_digests):
                duplicate_count+=1
                why='duplicate_in_batch' if digest in seen else 'duplicate_across_calls'
                omissions.append(dict(url=target,label=label,reason=why))
                continue
            seen.add(digest)
            images.append(ImageContent(type='image',mime_type=mime,data=base64.b64encode(data).decode('ascii')))
            entry=dict(url=target,label=label,width=width,height=height,mime=mime,bytes=len(data))
            if idx_url>0:entry['used_fallback']=True
            attached.append(entry)
            break

    # Finish the bounded network batch before CPU inference can consume the page deadline.
    if vision_question:
        for entry, block in zip(attached,images,strict=True):
            data=base64.b64decode(block.data)
            try:
                vr=vision_worker.inspect_bytes(data,question=vision_question,mode='verify',detail=vision_detail)
            except (ValueError, OSError, RuntimeError) as exc:
                vr=dict(status='vision_error', visually_verified=False, reason=type(exc).__name__)
            compact_vr={k:vr[k] for k in ('status','visually_verified','verified_by','observation','reason','verdict',
                        'cached','cold_start','load_ms','inference_ms') if k in vr}
            entry['vision']=compact_vr
            if vr.get('status')=='inspected' and vr.get('visually_verified'):
                visually_verified+=1

    if seen and not is_direct:
        with TRAVERSAL_LOCK:
            rec=TRAVERSAL_STATE.get(state_key)
            if rec is not None and rec is active_traversal:
                rec['seen'].update(seen)
                rec['updated']=time.monotonic()

    exhausted=page_status not in ERROR_STATUSES and (start_image+consumed)>=total_candidates
    if consumed and not exhausted and page_status not in ERROR_STATUSES:
        result['next_image']=start_image+consumed
    if page_status in ERROR_STATUSES:
        image_status=page_status
    else:
        image_status='images_attached' if images else 'no_images_attached'
    result.update(
        status=image_status,
        text_status=page_status,
        candidates_total=total_candidates,
        batch_start=start_image,
        batch_end=start_image+consumed,
        candidates_examined=consumed,
        exhausted=exhausted,
        requested=count,
        attempted_count=attempted,
        attached_count=len(images),
        visually_verified_count=visually_verified,
        duplicate_count=duplicate_count,
        placeholder_skipped_count=placeholder_skipped,
        unsupported_format_count=unsupported_count,
        failed_count=len(failed),
        shortfall=max(0,count-len(images)),
        bytes_downloaded=bytes_downloaded,
        network_requests=network_requests,
        attachments=attached,
        failures=failed[:12],
        omissions=omissions[:16],
        elapsed_seconds=round(time.monotonic()-start,2),
        checked_utc=r.stamp(),
    )
    if page_order_changed:
        result['page_order_changed']=True
    if vision_question:
        result['vision_prewarmed']=prewarmed
        result['vision_matches']=sum(item['vision'].get('verdict')=='match' for item in attached)
        result['vision_detail']=vision_detail
    result['delivery']=('Images returned in the tool result. Cite the source with ordinary links. '
        'Client display is unconfirmed.' if images else
        'No image attached. Explain the reported failure, skipped placeholders, unsupported formats or missing images. Offer the source or try a different public page.')
    result['guidance']='Remote Markdown images are blocked in chat. Report attached_count, visually_verified_count, skipped placeholders and failures separately. Inspection counts do not imply a match. Never count text labels as visual matches.'
    return [TextContent(type='text',text=w.js(result)),*images]

def register(w):
    @w.tool(online=True)
    def browser_read(url:str='',focus:str='',follow_text:str='',saved_file:str='',start_comment:int=0,search_text:str='',expand_replies:bool=True,image_count:int=0,start_image:int=0,vision_question:str='',vision_detail:str='fast',allow_duplicates:bool=False,load_page_images:bool=False):
        """Browse public HTTPS. To SHOW pictures set image_count=1 to 4 with a page or direct image URL. Returns native attachments and a receipt with separated candidate, attempted, attached, duplicate, placeholder, unsupported and visually verified counts. Optionally pass vision_question (and vision_detail: fast/balanced/high) with image_count to visually verify fetched images via the on-demand local vision worker in the same call. For more use next_image as start_image with the same focus (pass allow_duplicates=true for an intentional repeat). For titles or text omit image_count. Set load_page_images=true only for pages needing image load events. Returns image labels, passages, links and comments. Page comments with start_comment, optionally follow_text for a visible same-site link or search_text for a public GET form. Offline copies use saved_file alone."""
        if not 0<=start_image<=200 or (start_image and saved_file):
            raise w.Feedback('Use start_image from next_image on a public page.')
        if vision_detail not in ('fast','balanced','high'):
            raise w.Feedback('vision_detail must be fast, balanced or high.')
        if vision_question and not image_count:
            raise w.Feedback('Set image_count 1 to 4 when using vision_question.')
        if len(vision_question)>250:
            raise w.Feedback('Shorten vision_question to 250 characters or fewer.')
        if image_count:
            if not (1<=image_count<=4 and url and not saved_file and not start_comment and
                    not (follow_text and search_text) and len(follow_text)<=130 and len(focus)<=250):
                raise w.Feedback('Use image_count 1 to 4 with a public URL, optional focus and one navigation action. Saved copies stay offline.')
            return previews(w,url,focus,image_count,follow_text,search_text,start_image,vision_question,vision_detail,allow_duplicates,load_page_images)
        return browse(w,url,focus,follow_text,saved_file,start_comment,search_text,expand_replies,start_image,load_page_images)
