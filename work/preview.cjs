const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),{chromium}=require('./tools/node_modules/playwright');
const root=path.resolve(__dirname,'../outputs'),html=path.join(root,'CAD-preview.html'),data=['DryBox-Tray/body','DryBox-Tray/lid','Plate/plate'].map(s=>fs.readFileSync(path.join(root,s+'.stl')).toString('base64'));
fs.writeFileSync(html,fs.readFileSync(path.join(__dirname,'view.html'),'utf8').replace('DATA_HERE',JSON.stringify(data)));
(async()=>{const b=await chromium.launch({args:['--enable-unsafe-swiftshader']});try{
const p=await b.newPage({offline:true,viewport:{width:1000,height:800}});p.on('pageerror',e=>console.error(e.message));
await p.goto(pathToFileURL(html).href);
for(const name of ['tray','plate']){
 await p.click('#'+name);
 const r=await p.evaluate(()=>{const a=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,a);return [gl.getError(),a.filter((v,i)=>i%4===3&&v>0).length,parts.map(m=>m.n/3)]});
 console.log(name,r);if(r[0]||r[1]<20000)throw Error('render failed');
 if(name==='tray'){await p.screenshot({path:path.join(root,'Tray-preview.png')});await p.locator('#gap').fill('0');if(await p.innerText('#mm')!=='0 mm')throw Error('lid');}
 await p.selectOption('#view',{label:'Top'});await p.click('#reset')
}
}finally{await b.close()}})()
