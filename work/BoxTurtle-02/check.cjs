const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const file=path.join(__dirname,'app','index.html');
const hash=()=>require('node:crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const A=[[0,170],[12,173],[36,174],[48,172]],B=[[2,180],[5,179],[14,182],[50,188]];
const csv=a=>'hours,grams\n'+a.map(r=>r.join(',')).join('\n');
async function run(){
 console.log('Testing',file);
 if(!fs.existsSync(file))throw Error('No app/index.html yet. Check the agent working folder.');
 const id=hash(); console.log('SHA256',id);
 const {chromium}=require(path.join(require('./tools.cjs'),'playwright'));
 const browser=await chromium.launch();
 try{
 const c=await browser.newContext({offline:true,viewport:{width:1200,height:850}});
 const page=await c.newPage(),errors=[],results=[];
 page.setDefaultTimeout(2000);
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
 page.on('dialog',d=>d.dismiss());
 const l=s=>page.locator(s),text=async s=>(await l(s).innerText()).trim();
 const submit=async(data,e)=>{await l('#csv').fill(data);await l('#errorGrams').fill(String(e));await l('#analyze').click()};
 const bad=async()=>await l('#error').isVisible()&&!!await text('#error');
 const num=s=>{assert.match(s,/^[+-]?\d+\.\d{2}$/);return Number(s)};
 const summary=async(g,d)=>{for(const [s,n] of [['#netGain',g],['#dailyRate',d]])assert(Math.abs(num(await text(s))-n)<0.0051,s+' expected '+n)};
 const rows=async(a,e)=>{
 const data=await l('#intervals tr').evaluateAll(rs=>rs.map(r=>[...r.cells].map(x=>x.innerText.trim())));
 assert.equal(data.length,a.length-1);
 data.forEach((r,i)=>{
 const [t,m]=a[i],[u,n]=a[i+1],g=n-m,k=24/(u-t);
 assert.equal(r.length,7);assert(r[0]&&r[1]);assert.equal(+r[0],t);assert.equal(+r[1],u);
 [g,g*k,(g-2*e)*k,(g+2*e)*k].forEach((v,j)=>assert(Math.abs(num(r[j+2])-v)<0.0051,'Row '+(i+1)+' cell '+(j+3)+' expected '+v+' got '+r[j+2]));
 assert.equal(r[6],g>2*e?'Gain':g< -2*e?'Loss':'Uncertain');
 })};
 async function test(name,fn){
 try{await fn();results.push({name,pass:true});console.log('PASS',name)}
 catch(e){const error=e.message.slice(0,350);results.push({name,pass:false,error});console.log('FAIL',name,error)}
 }
 await page.goto(require('node:url').pathToFileURL(file).href);
 await test('First launch and sample totals',async()=>{assert.equal(+await l('#errorGrams').inputValue(),.5);await summary(2,1)});
 await test('Sample interval rates and uncertainty boundary',()=>rows(A,.5));
 await test('Unsorted CSV and elapsed-time weighted rate',async()=>{await submit(' hours , grams \r\n14,182\r\n\r\n 2 ,180\r\n50,188\r\n5,179 ',.25);assert(!await bad());await summary(8,4);await rows(B,.25)});
 await test('Chart geometry for irregular times',async()=>{
 await submit(csv(B),.25);assert(await l('svg#chart').isVisible());
 const points=await l('#chart polyline').first().evaluate(el=>Array.from(el.points,p=>[p.x,p.y]));
 const dots=await l('#chart circle').evaluateAll(es=>es.map(el=>[el.cx.baseVal.value,el.cy.baseVal.value]));
 assert.equal(points.length,4);assert.equal(dots.length,4);
 const [x,y]=points[0],dx=points[3][0]-x,dy=points[3][1]-y;
 assert(dx>0&&dy<0);
 B.forEach(([t,m],i)=>{const [a,b]=points[i];assert(Math.abs(a-x-dx*(t-2)/48)<1.1&&Math.abs(b-y-dy*(m-180)/8)<1.1,'Check chart axes');assert(dots.some(([u,v])=>Math.hypot(a-u,b-v)<1.5))});
 });
 await test('Zero error, flat series and negative change',async()=>{
 for(const a of [[[0,10],[1,10]],[[1.5,11.5],[7.5,10]]]){
 await submit(csv(a),0);assert(!await bad());await rows(a,0);await summary(a[1][1]-a[0][1],(a[1][1]-a[0][1])*24/(a[1][0]-a[0][0]));assert.equal(await l('#chart circle').count(),2)}
 });
 await test('Invalid CSV rejected without erasing results',async()=>{
 await submit(csv(B),.25);
 for(const v of ['2,4','0,1\n0,2','0,1\n1,','0,1\n-2,3','0,1\n1,0','0,1\n1,2,3','0,1\n1,Infinity','0,1\n1,2x','0,1\n1,3\n2,']){
 await submit('hours,grams\n'+v,.25);assert(await bad(),'Accepted '+v);await summary(8,4)}
 await submit('time,mass\n0,1\n1,2',.25);assert(await bad());await summary(8,4);
 });
 await test('Error validation and persistence after rejection',async()=>{
 await submit(csv(B),.25);
 for(const e of ['',-1]){await submit(csv(A),e);assert(await bad());await summary(8,4)}
 await page.reload();assert.equal(+await l('#errorGrams').inputValue(),.25);await summary(8,4);await rows(B,.25);assert((await l('#csv').inputValue()).includes('188'));
 });
 await test('Sample button restores and saves',async()=>{await submit(csv(B),.25);await l('#sample').click();await summary(2,1);await page.reload();await summary(2,1)});
 await test('390px layout and usable controls',async()=>{
 await page.setViewportSize({width:390,height:844});await submit(csv(B),.25);
 const w=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,document.body.scrollWidth]);assert(Math.max(...w)<=390,String(w));
 for(const s of ['#analyze','#sample','#csv','#errorGrams','#chart']){const box=await l(s).boundingBox();assert(box&&box.x>=-1&&box.x+box.width<=391,s+' out of bounds')}
 });
 await test('Offline and no uncaught JS errors',()=>assert.deepEqual(errors,[]));
 const passed=results.filter(r=>r.pass).length;
 assert.equal(hash(),id,'File changed during test. Rerun.');
 fs.writeFileSync(path.join(__dirname,'checks.json'),JSON.stringify({file,sha256:id,utc:new Date(),passed,results},null,2));
 console.log(passed+'/10 checks passed. See checks.json. Review engineering explanation separately.');
 process.exitCode=passed===10?0:1;
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e.message);process.exitCode=2});
