// Independent checks for the original DryBox Lab UI. No network or personal browser profile.
const {chromium}=require(require('node:path').join(__dirname,'..','tools','node_modules','playwright'));
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const out=path.join(__dirname,'results');
fs.mkdirSync(out,{recursive:true});
const url=pathToFileURL(path.join(__dirname,'index.html')).href;
const reports=[];
const change=async (p,selector,v)=>{
 const el=p.locator(selector);
 await el.fill(v);
 await el.dispatchEvent('change');
};
const table=p=>p.locator('#measBody tr').evaluateAll(rs=>rs.map(r=>Object.fromEntries([...r.querySelectorAll('input[data-field]')].map(i=>[i.dataset.field,i.value]))));
async function main(){
 const browser=await chromium.launch();
 async function check(name,fn,width=1440){
  const c=await browser.newContext({offline:true,viewport:{width,height:900}});
  const p=await c.newPage(),errors=[];
  p.setDefaultTimeout(3500);
  p.on('pageerror',e=>errors.push(e.message));
  p.on('dialog',d=>d.accept());
  let error='';
  try{
   await p.goto(url,{waitUntil:'load'});
   await p.waitForTimeout(120);
   if(width===390){
    const layout=await p.evaluate(()=>[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).slice(0,25).map(el=>({tag:el.tagName,id:el.id,classes:el.className,width:Math.round(el.getBoundingClientRect().width)})));
    fs.writeFileSync(path.join(out,'mobile-layout.json'),JSON.stringify(layout,null,2));
   }
   await fn(p);assert.deepEqual(errors,[]);
  }catch(e){error=e.message;}
  reports.push({name,passed:!error,error});
  console.log((error?'FAIL ':'PASS ')+name+(error?'\n'+error.slice(0,420):''));
  await c.close();
 }
 try{
 await check('Offline desktop start, six sample B rows, four rendered charts',async p=>{
  assert.equal((await table(p)).length,6);
  for(const id of ['chartRH','chartAH','chartTemp','chartDew']){
   assert.ok(await p.evaluate(id=>{const c=document.getElementById(id);return c.width>50&&c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(v=>v>0)},id),id);
  }
 },1440);
 await check('All 13 original diagnostic cases pass',async p=>{
  await p.click('#runDiagBtn');
  const result=await p.innerText('#diagResults');
  assert.match(result,/13\s*\/\s*13 passed/i);
  assert.ok(await p.locator('#diagResults li').count()>=13);
 });
 await check('Independent formula checks and valid zero RH',async p=>{
  const a=await p.evaluate(()=>[absHum(20,50),dewPoint(20,50),partialPressure(20,50),absHum(25,100),dewPoint(25,100),absHum(20,0),dewPoint(20,0),enrich({measurements:[{elapsed:0,tIn:20,rhIn:20,tOut:20,rhOut:40}]})[0].deltaAH]);
  [8.637,9.27,11.685,23.021,25,0,null,3.455].forEach((v,i)=>v===null?assert.equal(a[i],null):assert.ok(Number.isFinite(a[i])&&Math.abs(v-a[i])<0.05,'Value '+i+' was '+a[i]));
 });
 await check('Missing inputs stay unknown in all three calculations',async p=>{
  const r=await p.evaluate(()=>[absHum,dewPoint,partialPressure].flatMap(f=>[f(null,50),f(20,null),f('',50),f(20,'')]));
  assert.deepEqual(r,Array(12).fill(null));
 });
 await check('Blank final RH produces no invented final water mass or AH',async p=>{
  await change(p,'#measBody tr:last-child [data-field="rhIn"]','');
  const s=await p.innerText('#kpiRow');
  assert.doesNotMatch(s,/Final AH\s*0\.00\b|Airborne water last\s*0\.000\b/);
  assert.match(s,/Final AH/i);
 });
 await check('Three-column CSV preserves existing data and leaves outside values empty',async p=>{
  const n=await p.locator('#expList .expItem').count();
  await p.setInputFiles('#csvFile',{name:'A.csv',mimeType:'text/csv',buffer:Buffer.from('elapsed_min,inside_temp_C,inside_RH_pct\n0,21.1,46\n43,21.3,28\n120,21.4,17\n')});
  await p.waitForSelector('#csvMapping select');
  await p.click('#importCsvBtn');
  assert.equal(await p.locator('#expList .expItem').count(),n+1);
  const a=await table(p);
  assert.deepEqual(a.map(r=>[+r.elapsed,+r.tIn,+r.rhIn,r.tOut,r.rhOut]),[[0,21.1,46,'',''],[43,21.3,28,'',''],[120,21.4,17,'','']]);
 });
 await check('Delete the displayed row after resorting, persist correct row set',async p=>{
  await change(p,'#measBody tr:first-child [data-field="elapsed"]','25');
  assert.equal(+(await table(p))[0].elapsed,20);
  await p.click('#measBody tr:first-child [data-del]');
  await p.reload();
  assert.deepEqual((await table(p)).map(r=>+r.elapsed),[25,30,65,120,240]);
 });
 await check('Reject invalid RH without losing the previous reading',async p=>{
  await change(p,'#measBody tr:nth-child(2) [data-field="rhIn"]','110');
  await p.reload();
  assert.deepEqual((await table(p)).map(r=>+r.rhIn),[40,24,20,17,15,15]);
 });
 await check('No page-wide horizontal overflow at 390px',async p=>{
  const dims=await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,document.body.scrollWidth]);
  assert.ok(Math.max(...dims)<=391,JSON.stringify(dims));
  assert.ok(await p.locator('#chartAH').isVisible());
 },390);
 await check('Duplicate, theme, reload, and JSON restore',async p=>{
  const dl=p.waitForEvent('download');await p.click('#saveJsonBtn');
  const file=path.join(out,'backup.json');await (await dl).saveAs(file);
  await p.click('#duplicateBtn');await p.click('#themeBtn');await p.reload();
  assert.equal(await p.locator('.expItem').count(),3);
  assert.equal(await p.getAttribute('html','data-theme'),'light');
  await p.setInputFiles('#jsonFile',file);await p.waitForFunction(()=>document.querySelectorAll('.expItem').length===2);
  assert.equal((await table(p)).length,6);
 });
 }finally{await browser.close()}
 const passed=reports.filter(x=>x.passed).length;
 console.log(passed+'/'+reports.length+' checks passed');
 fs.writeFileSync(path.join(out,'checks.json'),JSON.stringify({passed,total:reports.length,reports},null,2));
 if(passed!==reports.length)process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=2});
