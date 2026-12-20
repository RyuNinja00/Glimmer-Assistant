const {chromium}=require('./tools/node_modules/playwright'),path=require('path'),{pathToFileURL}=require('url'),assert=require('node:assert/strict');
(async()=>{let b=await chromium.launch({args:['--enable-unsafe-swiftshader']});
try{
 const p=await b.newPage({offline:true});p.on('pageerror',e=>console.error(e.message));
 await p.goto(pathToFileURL(path.join(__dirname,'glimmer-state/session-vrmxyh15/copy/index.html')).href);
 await p.fill('#grams','28.349523125');assert.match(await p.innerText('#result'),/1\.0000 oz/);
 await p.fill('#grams','0');assert.match(await p.innerText('#result'),/0\.0000 oz/);
 await p.click('#resetBtn');await p.waitForFunction(()=>document.querySelector('#grams').value==='');console.log('converter passed');
 await p.goto(pathToFileURL(path.resolve(__dirname,'../outputs/Bracket/Preview.html')).href);
 let n=await p.evaluate(()=>{const x=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,x);return x.filter((b,i)=>b&&i%4===3).length});
 assert.ok(n>5000);await p.screenshot({path:path.resolve(__dirname,'../outputs/Bracket/preview.png')});console.log('bracket viewer',n);
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
