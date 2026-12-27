'use strict';
// Chromium requests real network resources as needed. Only the checked
// transport has network access. No cookies or auth are forwarded.
const {chromium}=require('../../work/tools/node_modules/playwright');
const rl=require('readline').createInterface({input:process.stdin,crlfDelay:Infinity});
let seq=0,init;
const wait=new Map(),ready=new Promise(resolve=>{init=resolve});
rl.on('line',line=>{
 const p=JSON.parse(line);
 if(!p.id)return init(p);
 const resolve=wait.get(p.id);wait.delete(p.id);if(resolve)resolve(p.response);
});
function request(req){
 return new Promise(resolve=>{
  const id=++seq;wait.set(id,resolve);
  process.stdout.write(JSON.stringify({id,request:{url:req.url(),type:req.resourceType(),method:req.method()}})+'\n');
 });
}
const done=data=>process.stdout.write(JSON.stringify({done:data})+'\n',()=>process.exit(0));
(async()=>{
 const input=await ready;
 const browser=await chromium.launch({headless:true,chromiumSandbox:true,timeout:10000,
   args:['--disable-background-networking','--disable-extensions','--disable-sync','--disable-default-apps','--host-resolver-rules=MAP * ~NOTFOUND','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']});
 let failure=null,blocked=0,dialog='',alerts=0,assets=0,expected=new URL(input.entry).href,phase='launch';
 const info={script_errors:[]};
 try{
  const ctx=await browser.newContext({offline:input.local,serviceWorkers:'block',javaScriptEnabled:!input.local,acceptDownloads:false,permissions:[],viewport:{width:1260,height:850}});
  const page=await ctx.newPage();
  page.setDefaultTimeout(3000);
  page.on('pageerror',err=>{if(info.script_errors.length<4)info.script_errors.push(err.name)});
  const csp="default-src 'none'; base-uri 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; frame-src 'none'; connect-src 'self'; worker-src 'none'; object-src 'none'; script-src "+(input.local?"'none'":"'self' 'unsafe-inline'");
  await ctx.routeWebSocket('**/*',ws=>ws.close());
  let redirect=null;
  const stripHash=raw=>{const u=new URL(raw);u.hash='';return u.href};
  await ctx.route('**/*',async route=>{
   const req=route.request(),url=req.url(),nav=req.isNavigationRequest();
   const abort=()=>{blocked++;return route.abort().catch(()=>{})};
   try{
    if(req.method()!=='GET'||req.frame()!==page.mainFrame())return abort();
    // Preview requests fetch selected files through the checked transport after
    // the page challenge check. Avoid downloading a whole gallery beforehand.
    if(!input.loadPageImages&&req.resourceType()==='image')return abort();
    if(nav){
     const cleanUrl=stripHash(url);
     if(!expected||!(typeof expected==='string'?cleanUrl===stripHash(expected):expected(url)))return abort();
     expected=null;
    }else if(input.local||new URL(url).origin!==new URL(page.url()).origin||!['stylesheet','script','image','font','xhr','fetch'].includes(req.resourceType()))return abort();
    let f;
    if(input.local)f={mime:'text/html; charset=utf-8',data:Buffer.from(input.html).toString('base64'),url};
    else if(nav&&redirect){f=redirect;redirect=null}
    else f=await request(req);
    if(f.error){if(nav)failure=f;return abort()}
    if(nav&&stripHash(f.url)!==stripHash(url)){
     expected=stripHash(f.url);redirect=f;
     return route.fulfill({status:302,headers:{location:expected}});
    }
    if(!nav)assets++;
    await route.fulfill({status:200,body:Buffer.from(f.data,'base64'),headers:{'Content-Type':f.mime,'Content-Security-Policy':csp,'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cache-Control':'no-store'}});
   }catch{await abort()}
  });
  page.on('dialog',async d=>{
   alerts++;
   const message=d.message();
   // Classify the actual prompt once. "Verify image" and "package" are not age checks.
   if(/\b(?:verify\b.+\bage|date of birth|age verification|are you (?:over |at least )?(?:18|21))\b/i.test(message))dialog='age_check';
   else if(!dialog&&/\b(?:captcha|verify\b.+\bhuman)\b/i.test(message))dialog='manual_review';
   await d.dismiss().catch(()=>{});
  });
  page.on('popup',p=>p.close().catch(()=>{}));
  page.on('download',d=>d.cancel().catch(()=>{}));
  const rawGuard=()=>page.evaluate(()=>({
   title:document.title.slice(0,240),
   lead:(document.body?.innerText||'').slice(0,700),
   dialogs:Array.from(document.querySelectorAll('dialog[open],[role=dialog],[aria-modal=true],[id*="age-gate"],[class*="age-gate"]')).filter(e=>e.getClientRects().length&&!e.closest('[hidden],[aria-hidden=true]')&&getComputedStyle(e).visibility!=='hidden').slice(0,4).map(e=>e.innerText.slice(0,450)).join(' ')
  }));
  async function guard(){
   try{return await rawGuard()}
   catch(e){
    if(!/execution context was destroyed|navigat/i.test(String(e?.message||'')))throw e;
    await page.waitForLoadState('domcontentloaded',{timeout:1500}).catch(()=>{});
    await page.waitForTimeout(200);
    return await rawGuard();
   }
  }
  async function gate(){
   const s=await guard();
   if(input.local)return '';
   const pattern=/^(please\s+)?(?:age verification[.!?:\s]*$|verify your age\b|enter your date of birth|are you (?:at least |over )?(?:16|18|21)\b|confirm (?:your age|you are (?:over )?(?:18|21))|you must be (?:over )?(?:18|21))/i;
   if(dialog==='age_check'||pattern.test(s.dialogs)||pattern.test(s.lead)||pattern.test(s.title))return 'age_check';
   const challenge=/^(verify (that )?you are human|captcha challenge|robot check|access denied|sign in to continue)/i;
   if(dialog||challenge.test(s.dialogs)||challenge.test(s.lead)||challenge.test(s.title))return 'manual_review';
   return '';
  }
  // GET forms and links can update a single-page app without navigation.
  // Give real document requests their full budget. A changed body alone
  // is evidence of a page update, never proof that the action succeeded.
  async function observeAction(action,timeout){
   const pending=new Set();
   const start=req=>{if(['document','fetch','xhr'].includes(req.resourceType()))pending.add(req)};
   const end=req=>pending.delete(req);
   const body=()=>page.evaluate(()=>(document.body?.innerText||'').trim().slice(0,24000));
   const original=await body(),deadline=Date.now()+timeout;
   let navigated=false,previous=original,since=0;
   const frame=f=>{if(f===page.mainFrame())navigated=true};
   page.on('request',start).on('requestfinished',end).on('requestfailed',end).on('framenavigated',frame);
   try{
    await action();
    while(!failure&&Date.now()<deadline){
     if(navigated){
      await page.waitForLoadState('domcontentloaded',{timeout:Math.max(1,deadline-Date.now())}).catch(()=>{});
      return false;
     }
     if(!pending.size){
      const current=await body().catch(()=>null);
      if(!current||current===original||/\b(?:loading|please wait|searching)[.…\s]*$/i.test(current)){
       since=0;
      }else if(current!==previous||!since){
       since=Date.now();
      }else if(Date.now()-since>=600){
       return true;
      }
      previous=current;
     }else since=0;
     await page.waitForTimeout(100);
    }
    return false;
   }finally{
    page.off('request',start).off('requestfinished',end).off('requestfailed',end).off('framenavigated',frame);
   }
  }
  phase='goto';
  await page.goto(input.entry,{waitUntil:'domcontentloaded',timeout:26000});
  await page.waitForTimeout(400);
  phase='initial_check';
  const first=await guard();
  let flag=await gate();
  if(flag)return {error:flag,phase,reason:'Visible browser challenge'};
  if(input.follow||input.search){
   const before=page.url();
   const sameSite=u=>u.protocol==='https:'&&u.hostname.replace(/^www\./,'')===new URL(before).hostname.replace(/^www\./,'')&&!u.port&&!u.username&&!u.password;
   if(input.follow){
    phase='follow_link';
    const matches=await page.locator('a[href]').evaluateAll((els,label)=>{
     label=label.toLowerCase().trim();
     const rows=els.map((a,i)=>({i,text:(a.innerText||a.title||a.getAttribute('aria-label')||'').trim().replace(/\s+/g,' '),url:a.href,ok:!!a.getClientRects().length&&!a.closest('form,[hidden]')&&!a.hasAttribute('download')&&!/nofollow|sponsored/i.test(a.rel)})).filter(a=>a.ok&&a.text.toLowerCase().includes(label));
     const exact=rows.filter(a=>a.text.toLowerCase()===label);
     return Array.from(new Map((exact.length?exact:rows).map(a=>[a.url,a])).values()).slice(0,2);
    },input.follow);
    if(matches.length===1&&sameSite(new URL(matches[0].url))){
     const match=matches[0];
     let changed=false;
     expected=match.url.split('#')[0];
     if(await page.locator('a[href]').nth(match.i).getAttribute('target')==='_blank'){
      await page.goto(match.url,{waitUntil:'domcontentloaded',timeout:19000});
     }else{
      changed=await observeAction(()=>page.locator('a[href]').nth(match.i).click({noWaitAfter:true,timeout:3000}),18000);
     }
     expected=null;
     if(page.url()!==before){info.followed_from=before;info.link_text=match.text}
     else info.follow_status=changed?'Page text changed without navigation':'No observed navigation';
    }else info.follow_status='Choose one visible same-site link';
   }else{
    phase='search_form';
    const forms=page.locator('form:visible').filter({has:page.locator('input[type=search]:visible, input[name=q]:visible, input[name=query]:visible, input[name=search]:visible')});
    if(await forms.count()===1){
     const form=forms.first();
     const meta=await form.evaluate(f=>({action:f.action,method:f.method,unsafe:!!f.querySelector('input[type=password],input[type=file],input[type=email],input[type=hidden],input[type=date],input[type=tel]')}));
     const action=new URL(meta.action);
     if(!meta.unsafe&&meta.method==='get'&&sameSite(action)){
      const field=form.locator('input[type=search]:visible,input[name=q]:visible,input[name=query]:visible,input[name=search]:visible').first();
      const name=await field.getAttribute('name');
      if(name){
       expected=url=>{const u=new URL(url);return u.origin===action.origin&&u.pathname===action.pathname&&u.searchParams.get(name)===input.search};
       await field.fill(input.search);
       const changed=await observeAction(()=>field.press('Enter',{noWaitAfter:true}),15000);
       expected=null;
       info.search_status=page.url()!==before?'Public GET search submitted':
        changed?'Page text changed without navigation':'No observed navigation';
      }
     }
    }
    if(!info.search_status)info.search_status='No unique public GET search form';
   }
   if(failure)return failure;
   await page.waitForTimeout(420);
   flag=await gate();if(flag)return {error:flag,phase,reason:'Visible browser challenge'};
  }
  let expanded=0;
  if(input.expand){
   phase='expand_replies';
   expanded=await page.evaluate(()=>{
    const list=Array.from(document.querySelectorAll('details:not([open])')).filter(e=>/repl(y|ies)|comments|read more|show more|full text/i.test(e.querySelector('summary')?.textContent||'')).slice(0,18);
    for(const e of list)e.open=true;
    return list.length;
   });
   if(!input.local){
    const controls=page.getByRole('button',{name:/^(?:load|view|show|see) (?:all |more |\d+ )?(?:replies|comments)$/i});
    for(let i=Math.min(await controls.count(),4)-1;i>=0;i--){
     const button=controls.nth(i);if(await gate())break;
     if(await button.evaluate(e=>!e.closest('form,dialog,[role=dialog]')).catch(()=>false)){
      await button.click({timeout:1250}).then(()=>expanded++).catch(()=>{});
      await page.waitForTimeout(180);
     }
    }
   }
  }
  phase='scroll';
  for(let i=0;i<3;i++){await page.mouse.wheel(0,780);await page.waitForTimeout(130)}
  await page.waitForLoadState('networkidle',{timeout:input.preview?650:2400}).catch(()=>{});
  const last=await guard();
  flag=await gate();if(flag)return {error:flag,phase,reason:'Visible browser challenge'};

  phase='extract';
  const result=await page.evaluate(local=>{
   const clean=(v,n=450)=>String(v||'').replace(/\s+/g,' ').trim().slice(0,n);
   const visible=e=>e&&e.getClientRects().length&&!e.closest('[hidden],[aria-hidden=true],template,script,style,noscript')&&getComputedStyle(e).visibility!=='hidden';
   const sel='shreddit-comment,[data-testid="comment"],[data-comment-id],.thing.comment,li.comment,article.comment,div.comment,[itemtype$="/Comment"]';
   const cid=e=>clean(e?.getAttribute('thingid')||e?.getAttribute('data-fullname')||e?.getAttribute('data-comment-id')||e?.id,75);
   const comments=[];
   const seen=new Set();
   const nodes=Array.from(document.querySelectorAll(sel)).filter(visible).slice(0,350);
   const ids=new Map(nodes.map((e,i)=>[e,cid(e)||'item-'+(i+1)]));
   for(const e of nodes){
    const own=q=>Array.from(e.querySelectorAll(q)).find(el=>el.closest(sel)===e&&visible(el));
    const body=own('[slot="comment"],[itemprop="text"],[data-testid="comment-body"],.md,.comment-body,.comment-content,.cooked')||e;
    const blocks=Array.from(body.querySelectorAll('p,li,blockquote,pre')).filter(p=>visible(p)&&p.closest(sel)===e&&(!p.parentElement.closest('li,blockquote')||!body.contains(p.parentElement.closest('li,blockquote'))));
    const direct=Array.from(body.childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent).join(' ');
    const text=clean(blocks.map(p=>p.innerText).join(' ')||direct||(!body.querySelector(sel)?body.innerText:''),850);
    const id=ids.get(e);
    if(!text||seen.has(id)||/^\[(deleted|removed)\]$/i.test(text))continue;
    seen.add(id);
    const parent=ids.get(e.parentElement?.closest(sel))||e.getAttribute('parentid')||e.getAttribute('data-parent-id')||'';
    const path=e.getAttribute('permalink')||own('a[rel=bookmark],a.bylink,a.permalink,a[href*="/comments/"]')?.getAttribute('href')||'';
    comments.push({id,parent:clean(parent,75),text,path:clean(path,1300)});
   }
   const root=document.querySelector('main,[role=main]')||document.body||document.documentElement;
   if(!root)return {lines:[],links:[],comments,images:[]};
   const lines=Array.from(root.querySelectorAll('h1,h2,h3,p,dt,li,pre,tr,blockquote,[itemprop=description],.quote,.text,[role=paragraph]')).slice(0,2500).filter(e=>visible(e)&&!e.closest(sel+',nav,header,footer,aside,form,dialog')).map(e=>clean(e.innerText,620)).filter(t=>t.length>5).slice(0,650);
   const links=Array.from(document.querySelectorAll('a[href]')).filter(a=>visible(a)&&!a.hasAttribute('download')&&!a.closest('form')&&!/nofollow|sponsored/i.test(a.rel)).slice(0,420).map(a=>({text:clean(a.innerText||a.title||a.getAttribute('aria-label'),130),url:clean(a.href,1300)})).filter(a=>a.text);
   if(!lines.length&&!comments.length)lines.push(...root.innerText.split(/\n+/).map(t=>clean(t,620)).filter(t=>t.length>5).slice(0,100));
   const images=[];
   const resolveHttps=value=>{
    const s=String(value||'').trim();
    if(!s||s.length>1300||s.startsWith('data:'))return '';
    try{
     const u=new URL(s,document.baseURI);
     return u.protocol==='https:'&&u.href.length<=1300?u.href:'';
    }catch{return ''}
   };
   const pickSrcset=attr=>{
    if(!attr)return '';
    const s=String(attr);let i=0,n=s.length,best='',bestScore=-1;
    while(i<n){
     while(i<n&&(/[\s,]/.test(s[i])))i++;
     if(i>=n)break;
     const start=i;
     while(i<n&&!/\s/.test(s[i]))i++;
     let rawUrl=s.slice(start,i),desc='';
     if(rawUrl.endsWith(',')){
      rawUrl=rawUrl.replace(/,+$/,'');
     }else{
      while(i<n&&/\s/.test(s[i]))i++;
      const dStart=i;
      while(i<n&&s[i]!==',')i++;
      desc=s.slice(dStart,i).trim();
      if(i<n&&s[i]===',')i++;
     }
     const candidate=resolveHttps(rawUrl);
     if(!candidate)continue;
     const m=/^(\d+(?:\.\d+)?)(w|x)$/i.exec(desc);
     const score=m?(m[2].toLowerCase()==='w'?parseFloat(m[1]):parseFloat(m[1])*1000):0;
     if(score>=bestScore){bestScore=score;best=candidate}
    }
    return best;
   };
   const addGroup=(rawUrls,label,kind,size)=>{
    if(images.length>=200)return;
    const urls=[];
    for(const val of rawUrls){
     const resolved=resolveHttps(val);
     if(resolved&&!urls.includes(resolved))urls.push(resolved);
    }
    if(!urls.length)return;
    images.push({url:urls[0],fallbacks:urls.slice(1,4),label:clean(label,130),kind,size,order:images.length});
   };
   if(!local){
    for(const e of document.querySelectorAll('img,a[href]')){
     if(images.length>=200)break;
     if(!visible(e)||e.closest('form,dialog,[role=dialog]'))continue;
     if(e.tagName==='A'){
      if(/\.(jpe?g|png|webp|gif|avif)$/i.test(e.pathname)&&!e.hasAttribute('download')&&!/nofollow|sponsored/i.test(e.rel))
       addGroup([e.href],e.innerText||e.title||e.querySelector('img')?.alt,'link',0);
      continue;
     }
     const label=e.alt||e.title||e.getAttribute('aria-label')||e.closest('figure')?.querySelector('figcaption')?.innerText;
     const box=e.getBoundingClientRect();
     const size=Math.round(Math.max(e.naturalWidth*e.naturalHeight,box.width*box.height));
     const kind=e.closest('nav,header,footer,aside')?'layout':'image';
     const picUrls=e.parentElement?.tagName==='PICTURE'
      ?Array.from(e.parentElement.querySelectorAll('source[srcset]'))
       .filter(src=>!/svg/i.test(src.getAttribute('type')||''))
       .map(src=>pickSrcset(src.getAttribute('srcset')))
      :[];
     // Associate all lazy and standard sources with this single element, preferring real lazy/high-res URLs over placeholder src.
     addGroup([
      e.dataset.original,
      e.dataset.src,
      e.dataset.lazySrc,
      e.dataset.lazy,
      e.dataset.url,
      pickSrcset(e.dataset.srcset),
      pickSrcset(e.getAttribute('srcset')),
      ...picUrls,
      e.currentSrc,
      e.getAttribute('src'),
     ],label,kind,size);
    }
    const cover=document.querySelector('meta[property="og:image"],meta[name="twitter:image"]');
    if(cover)addGroup([cover.content],document.title,'cover',0);
   }
   return {lines,links,comments,images};
  },input.local);

  return {...result,...info,first,last,dialog,expanded,blocked,assets,alerts_dismissed:alerts};
 }catch(e){
  if(failure)return failure;
  const name=String(e?.name||'Error').slice(0,40);
  const msg=String(e?.message||'');
  const isTimeout=name==='TimeoutError';
  const isNav=/execution context was destroyed|navigat/i.test(msg);
  return {
   error:isTimeout?'browser_timeout':'browser_error',
   phase,
   error_name:name,
   reason:isTimeout?`Chromium timed out during ${phase}`:(isNav?`Page navigated unexpectedly during ${phase}`:`Chromium action failed during ${phase}`),
  };
 }
 finally{await browser.close()}
})().then(done).catch(()=>done({error:'browser_error',phase:'launch',reason:'Could not start Chromium'}));
