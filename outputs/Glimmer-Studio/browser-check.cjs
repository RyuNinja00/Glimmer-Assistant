// Serve only the staged, hash-checked files in memory. No file:// or local server.
'use strict';
const {chromium} = require('../../work/tools/node_modules/playwright');
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const origin = 'https://workshop.invalid';
const route = p => origin + '/' + p.split('/').map(encodeURIComponent).join('/');
const types = {html:'text/html',css:'text/css',js:'text/javascript',mjs:'text/javascript',json:'application/json',svg:'image/svg+xml',txt:'text/plain',csv:'text/csv',xml:'application/xml',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',webp:'image/webp',ico:'image/x-icon'};
const files = new Map(Object.entries(input.files).map(([p,v])=>[route(p),v]));
const base = route(input.entry);
const csp = "default-src 'none'; base-uri 'none'; form-action 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; worker-src 'none'; frame-src 'none'; object-src 'none'; font-src data:; media-src 'none'";
(async()=>{
 const browser=await chromium.launch({headless:true,chromiumSandbox:true,timeout:12000,
    args:['--disable-background-networking','--disable-extensions','--disable-sync','--disable-default-apps',
          '--host-resolver-rules=MAP * ~NOTFOUND','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']});
 const rows=[];
 try {
  for(const width of [360,390,1280]){
   const context=await browser.newContext({viewport:{width,height:850},offline:true,serviceWorkers:'block',acceptDownloads:false,permissions:[],javaScriptEnabled:input.interactive});
   let overflow=0, textLength=0, stepsDone=0;
   const errors=new Set(), observed=[];
   const fail=m=>{if(errors.size<8)errors.add(String(m).slice(0,180))};
   let opened=false;
   await context.route('**/*',r=>{
    const q=r.request(), url=q.url().split(/[?#]/)[0];
    const nav=q.isNavigationRequest();
    if(q.method()!=='GET'||!files.has(url)||(nav&&(opened||url!==base))){
      fail(url.startsWith(origin+'/')?'Unavailable local request '+url.slice(origin.length):'Blocked outside request');
      return r.abort();
    }
    if(nav)opened=true;
    const mime=types[url.split('.').pop().toLowerCase()];
    if(!mime){fail('Unsupported asset');return r.abort()}
    const item=files.get(url);
    const body=typeof item==='string'?item:Buffer.from(item.encoded,'base64');
    return r.fulfill({status:200,body,headers:{'Content-Type':mime+'; charset=utf-8','Content-Security-Policy':csp,'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'}});
   });
   await context.routeWebSocket('**/*',ws=>{fail('Blocked socket');ws.close()});
   const page=await context.newPage();
   page.setDefaultTimeout(1400);
   page.on('pageerror',e=>fail(e.message));
   page.on('console',m=>{if(m.type()==='error')fail(m.text())});
   page.on('dialog',d=>{fail('Unexpected dialog');d.dismiss().catch(()=>{})});
   page.on('popup',p=>{fail('Unexpected popup');p.close().catch(()=>{})});
   page.on('download',d=>{fail('Download blocked');d.cancel().catch(()=>{})});
   const measure=async()=>{
     const [count,extra]=await page.evaluate(()=>[document.body.innerText.trim().length,document.documentElement.scrollWidth-window.innerWidth]);
     textLength=count;overflow=Math.max(overflow,extra);
     if(!count)fail('No visible text');
   };
   let overflowElements=[], availableIds=[];
   try {
    await page.goto(base,{waitUntil:'load',timeout:4000});
    await page.waitForTimeout(160);await measure();
    for(const [op,id,value] of input.steps){
      const el=page.locator('#'+id);
      if(op==='fill')await el.fill(value);
      else if(op==='click')await el.click();
      else if(op==='select')await el.selectOption({value});
      else if(op==='check')await el.check();
      else if(op==='uncheck')await el.uncheck();
      else {
       await el.waitFor({state:'visible'});
       let actual='';
       for(let k=0;k<12;k++){
         actual=(await el.evaluate(n=>['INPUT','TEXTAREA','SELECT'].includes(n.tagName)?n.value:n.innerText)).trim().slice(0,180);
         if(actual===value)break;
         await page.waitForTimeout(70);
       }
       observed.push({id,expected:value,actual});
       if(actual!==value)fail('Wrong value in #'+id);
      }
      stepsDone++;
    }
    await page.waitForTimeout(100);await measure();
    const broken=await page.evaluate(()=>Array.from(document.images).filter(i=>i.hasAttribute('src')&&i.loading!=='lazy'&&(!i.complete||i.naturalWidth===0)).length);
    if(broken)fail('Unavailable images: '+broken);
    if(overflow>1){
      fail('Horizontal overflow');
      overflowElements=await page.evaluate(()=>{
        const w=window.innerWidth;
        return Array.from(document.querySelectorAll('*')).map(e=>{
          const r=e.getBoundingClientRect();
          const over=Math.round(r.right-w);
          if(over<=1||!r.width)return null;
          const id=e.id?'#'+e.id:'';
          const cls=typeof e.className==='string'&&e.className.trim()?'.'+e.className.trim().split(/\s+/).slice(0,2).join('.'):'';
          return {element:e.tagName.toLowerCase()+id+cls,over_px:over};
        }).filter(Boolean).sort((a,b)=>b.over_px-a.over_px).slice(0,3);
      }).catch(()=>[]);
    }
    if(errors.size&&input.steps.length){
      availableIds=await page.evaluate(()=>Array.from(document.querySelectorAll('[id]')).map(e=>e.id).filter(Boolean).slice(0,20)).catch(()=>[]);
    }
   }catch(e){
    fail(e.message.split('\n')[0]);
    if(input.steps.length&&!availableIds.length){
      availableIds=await page.evaluate(()=>Array.from(document.querySelectorAll('[id]')).map(el=>el.id).filter(Boolean).slice(0,20)).catch(()=>[]);
    }
   }
   let extraRow={};
   if(overflowElements.length)extraRow.overflow_elements=overflowElements;
   if(availableIds.length)extraRow.available_ids=availableIds;
   if(input.capture_screenshots&&(width===390||width===1280)){
    if(input.ocr_fields?.length){
     // Only the boolean leaves this process. No question or expected values
     // are given to the staged page or added to the screenshot.
     const labels=await page.evaluate(()=>{
      const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
      const found=[];
      for(let n=walker.nextNode(),i=0;n&&i<2500;n=walker.nextNode(),i++){
       if(!n.data.includes(':')||!n.parentElement?.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
       const range=document.createRange();
       range.selectNodeContents(n);
       for(const m of n.data.slice(0,500).matchAll(/([\p{L}\p{N}_ -]{1,72}):/gu)){
        range.setStart(n,m.index);
        range.setEnd(n,m.index+m[0].length);
        const r=range.getBoundingClientRect();
        if(r.width>0&&r.height>0&&r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight)
         found.push(m[1].trim().replace(/\s+/g,' ').toLowerCase());
       }
      }
      return found;
     }).catch(()=>[]);
     extraRow._fields_labelled=input.ocr_fields.every(f=>labels.some(label=>label===f||label.endsWith(' '+f)));
    }
    // A busy GPU can take longer than the 1.4 s interaction budget to capture a frame.
    try {
     const shot=await page.screenshot({type:'png',fullPage:false,timeout:5000});
     if(shot.length<=1500000)extraRow._screenshot_b64=shot.toString('base64');
     else extraRow.screenshot_error='Screenshot exceeded 1,500,000 bytes';
    } catch(err) {
     extraRow.screenshot_error=err.name==='TimeoutError'?'Screenshot timed out':'Browser could not capture the screenshot';
    }
   }
   await context.close();
   rows.push({width,passed:!errors.size,overflow_px:overflow,visible_chars:textLength,stepsDone,observed,errors:[...errors],...extraRow});
  }
 }finally{await browser.close()}
 process.stdout.write(JSON.stringify(rows));
})().catch(e=>{process.stderr.write(e.message.slice(0,480));process.exitCode=1});
