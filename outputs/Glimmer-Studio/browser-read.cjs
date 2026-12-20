'use strict';
// A disposable Chromium renderer. Only vetted document bytes and a small
// manifest of same-site static assets can reach this context.
const {chromium}=require('../../work/tools/node_modules/playwright');
const input=JSON.parse(require('fs').readFileSync(0,'utf8'));
const docs=new Map(input.files.map(x=>[new URL(x.url).href,x]));
const entry=new URL(input.entry).href;
const csp="default-src 'none'; base-uri 'none'; form-action 'none'; style-src 'self' 'unsafe-inline'; img-src data:; font-src data:; frame-src 'none'; connect-src 'none'; worker-src 'none'; object-src 'none'; script-src "+(input.local?"'none'":"'self' 'unsafe-inline'");
(async()=>{
 const browser=await chromium.launch({headless:true,chromiumSandbox:true,timeout:10000,
   args:['--disable-background-networking','--disable-extensions','--disable-sync','--disable-default-apps','--host-resolver-rules=MAP * ~NOTFOUND','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']});
 try{
  const ctx=await browser.newContext({offline:true,serviceWorkers:'block',javaScriptEnabled:!input.local,acceptDownloads:false,permissions:[],viewport:{width:1260,height:850}});
  let opened=false,blocked=0,dialog='',assets=0;
  await ctx.routeWebSocket('**/*',s=>s.close());
  await ctx.route('**/*',async route=>{
   const req=route.request(),url=req.url(),f=docs.get(url);
   if(!f||req.method()!=='GET'||(req.isNavigationRequest()?(opened||url!==entry):f.type!==req.resourceType())){
    blocked++;return route.abort();
   }
   if(req.isNavigationRequest())opened=true;else assets++;
   return route.fulfill({body:Buffer.from(f.data,'base64'),headers:{'Content-Type':f.mime,'Content-Security-Policy':csp,'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cache-Control':'no-store'}});
  });
  const page=await ctx.newPage();
  page.on('dialog',async d=>{dialog=d.message().slice(0,360);await d.dismiss().catch(()=>{})});
  page.on('popup',p=>p.close().catch(()=>{}));
  page.on('download',d=>d.cancel().catch(()=>{}));
  await page.goto(entry,{waitUntil:'domcontentloaded',timeout:7200});
  await page.waitForTimeout(320);
  const guard=()=>page.evaluate(()=>({
   title:document.title.slice(0,240),
   lead:(document.body?.innerText||'').slice(0,700),
   dialogs:Array.from(document.querySelectorAll('dialog[open],[role=dialog],[aria-modal=true],[id*="age-gate"],[class*="age-gate"]')).filter(e=>e.getClientRects().length).slice(0,4).map(e=>e.innerText.slice(0,450)).join(' ')
  }));
  const first=await guard();
  let expanded=0;
  if(!dialog&&!first.dialogs&&!/verify your age|date of birth|age verification|are you (over )?(18|21)|captcha|access denied/i.test(first.lead)){
   expanded=await page.evaluate(()=>{
    const list=Array.from(document.querySelectorAll('details:not([open])')).filter(e=>/repl(y|ies)|comments|read more|show more|full text/i.test(e.querySelector('summary')?.textContent||'')).slice(0,18);
    for(const e of list)e.open=true;
    return list.length;
   });
   for(let i=0;i<3;i++){await page.mouse.wheel(0,780);await page.waitForTimeout(100)}
  }
  const last=await guard();
  const result=await page.evaluate(()=>{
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
   const root=document.querySelector('main,[role=main]')||document.body;
   const lines=Array.from(root.querySelectorAll('h1,h2,h3,p,dt,li,pre,tr,blockquote')).slice(0,2500).filter(e=>visible(e)&&!e.closest(sel+',nav,header,footer,aside,form,dialog')).map(e=>clean(e.innerText,620)).filter(t=>t.length>5).slice(0,650);
   const links=Array.from(document.querySelectorAll('a[href]')).filter(a=>visible(a)&&!a.hasAttribute('download')&&!a.closest('form')&&!/nofollow|sponsored/i.test(a.rel)).slice(0,420).map(a=>({text:clean(a.innerText||a.title||a.getAttribute('aria-label'),130),url:clean(a.href,1300)})).filter(a=>a.text);
   return {lines,links,comments};
  });
  process.stdout.write(JSON.stringify({...result,first,last,dialog,expanded,blocked,assets}));
 }finally{await browser.close()}
})().catch(()=>{process.stderr.write('Chromium could not render the page');process.exitCode=1});
