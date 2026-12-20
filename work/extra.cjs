const {chromium}=require('./tools/node_modules/playwright');
const {pathToFileURL}=require('node:url'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const rows=p=>p.locator('#measBody tr').evaluateAll(rs=>rs.map(r=>Object.fromEntries([...r.querySelectorAll('input[data-field]')].map(i=>[i.dataset.field,i.value]))));
async function change(p,i,key,value){
 const el=p.locator('#measBody tr').nth(i).locator('[data-field="'+key+'"]');
 await el.fill(String(value));await el.dispatchEvent('change');
}
async function csv(p,data){
 await p.setInputFiles('#csvFile',{name:'measurements.csv',mimeType:'text/csv',buffer:Buffer.from(data)});
 await p.waitForSelector('#csvMapping select');await p.click('#importCsvBtn');await p.reload();
 return (await rows(p)).map(r=>[r.elapsed,r.tIn,r.rhIn,r.tOut,r.rhOut].map(x=>x===''?'':Number(x)));
}
async function main(){
 const browser=await chromium.launch();
 try{for(const arg of process.argv.slice(2)){
 const file=path.resolve(__dirname,arg,'index.html');
 const hash=()=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
 const sha256=hash(),checks=[];
 async function test(name,fn,width=1440){
 const c=await browser.newContext({offline:true,viewport:{width,height:800},serviceWorkers:'block'});
 try{
 const p=await c.newPage();p.setDefaultTimeout(6000);p.on('dialog',d=>d.accept());
 const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(file).href);await p.waitForSelector('#measBody tr');
 await fn(p);assert.deepEqual(errors,[]);checks.push({name,pass:true});
 }catch(e){checks.push({name,pass:false,error:e.message.slice(0,300)})}
 finally{await c.close()}
 }
 await test('sortedEdit',async p=>{
 await change(p,0,'elapsed',47);await change(p,0,'rhIn',56);await p.reload();
 assert.deepEqual((await rows(p)).map(r=>[+r.elapsed,+r.rhIn]),[[20,56],[30,20],[47,40],[65,17],[120,15],[240,15]]);
 });
 await test('duplicateDelete',async p=>{
 await change(p,0,'elapsed',20);const before=await rows(p);
 assert.equal(before.length,6);assert.equal(+before[1].elapsed,20);assert.equal(+before[0].elapsed,20);
 await p.locator('#measBody tr').nth(1).locator('[data-del]').click();await p.reload();
 before.splice(1,1);assert.deepEqual(await rows(p),before);
 });
 await test('outsideRH',async p=>{
 await change(p,1,'rhOut',42);await p.reload();assert.equal(+(await rows(p))[1].rhOut,42);
 await change(p,1,'rhOut',-1);await p.reload();assert.equal(+(await rows(p))[1].rhOut,42);
 });
 await test('fiveColumn',async p=>{
 assert.deepEqual(await csv(p,'elapsed_min,inside_temp_C,inside_RH_pct,outside_temp_C,outside_RH_pct\n0,18,0,12,81\n52,20,35,14,65\n'),[[0,18,0,12,81],[52,20,35,14,65]]);
 });
 await test('reordered',async p=>{
 assert.deepEqual(await csv(p,'inside_RH_pct,elapsed_min,inside_temp_C\n70,0,18\n35,52,20\n'),[[0,18,70,'',''],[52,20,35,'','']]);
 });
 await test('mobile360',async p=>{
 const widths=await p.evaluate(()=>[innerWidth,document.body.scrollWidth,document.documentElement.scrollWidth]);
 assert.ok(Math.max(...widths)<=361,JSON.stringify(widths));assert.ok(await p.locator('#chartAH').isVisible())
 },360);
 assert.equal(sha256,hash());
 const result={arg,sha256,checks,passed:checks.filter(x=>x.pass).length};
 console.log(arg,result.passed,checks.filter(x=>!x.pass).map(x=>x.name).join(','));
 fs.writeFileSync(path.join(__dirname,'extra-'+arg+'.json'),JSON.stringify(result,null,2));
 }}finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
