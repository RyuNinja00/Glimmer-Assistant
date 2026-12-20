const fs=require('node:fs'),p=require('node:path');
const paths=[process.env.DRYBOX_ROOT,p.resolve(__dirname,"..")].filter(Boolean);
const root=paths.find(d=>fs.existsSync(p.resolve(d,'tools/node_modules/playwright/package.json')));
if(!root)throw Error('Cannot find installed tools. Set DRYBOX_ROOT to the original folder containing 1-Setup.cmd. Tried '+paths.join(', '));
module.exports=p.resolve(root,'tools/node_modules');
