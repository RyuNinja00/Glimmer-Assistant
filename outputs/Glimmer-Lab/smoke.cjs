const {chromium}=require('../../work/tools/node_modules/playwright'),{pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch();const issues=[];
 try {
 for (let width of [360,390,1280]){
  const ctx=await b.newContext({offline:true,serviceWorkers:'block',acceptDownloads:false,viewport:{width,height:850}});
  const page=await ctx.newPage();
  page.on('pageerror',e=>issues.push(e.message));page.on('dialog',d=>d.dismiss());
  await page.goto(pathToFileURL(process.argv[2]).href,{timeout:12000});
  await page.waitForTimeout(300);
  const state=await page.evaluate(()=>[document.body.innerText.trim().length,document.documentElement.scrollWidth]);
  if(!state[0])issues.push('No visible text');
  if(state[1]>width+1)issues.push('Page wider than '+width+'px ('+state[1]+')');
  await ctx.close();
 }
 }finally{await b.close()}
 console.log(issues.length?[...new Set(issues)].join('\n'):'Offline page loaded at 360, 390 and 1280 px without uncaught exceptions or page overflow.');process.exitCode=issues.length?1:0
})().catch(e=>{console.error(e.message);process.exitCode=2})
