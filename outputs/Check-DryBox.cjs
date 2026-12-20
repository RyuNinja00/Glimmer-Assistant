// Run in this workspace. Only the copied index.html is loaded in offline Chromium.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),crypto=require('node:crypto');
const hash=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
function run(){
  if(!process.argv[2])throw Error('Supply a trusted DryBox folder or index.html');
  const input=path.resolve(process.argv[2]),src=fs.statSync(input).isDirectory()?path.join(input,'index.html'):input;
  if(path.basename(src).toLowerCase()!=='index.html')throw Error('Expected index.html');
  const root=path.resolve(__dirname,'../work'),verify=path.join(root,'DryBox-original','verify.cjs');
  if(hash(verify)!=='e3fc84818dd5dbbf48ee0fc1e991ecaf88624830af8d8ad3f9e0e456d8d2b7b3')throw Error('Original verifier changed');
  const trial=fs.mkdtempSync(path.join(root,'dry-check-')),copy=path.join(trial,'index.html'),sha256=hash(src);
  fs.copyFileSync(src,copy);fs.copyFileSync(verify,path.join(trial,'verify.cjs'));
  const env={...process.env};delete env.NODE_OPTIONS;
  for(const [cmd,args] of [[path.join(trial,'verify.cjs'),[]],[path.join(root,'extra.cjs'),[path.basename(trial)]]]){
    const r=cp.spawnSync(process.execPath,[cmd,...args],{cwd:trial,env,encoding:'utf8',timeout:150000});
    if(r.error || r.status!==0 && !(cmd.endsWith('verify.cjs') && r.status===1))throw Error(String(r.error||r.stderr).slice(0,600));
  }
  const core=JSON.parse(fs.readFileSync(path.join(trial,'results/checks.json'),'utf8'));
  const extra=JSON.parse(fs.readFileSync(path.join(root,'extra-'+path.basename(trial)+'.json'),'utf8'));
  if(hash(src)!==sha256||hash(copy)!==sha256||extra.sha256!==sha256)throw Error('File changed during checks. Run again.');
  if(core.reports.length!==10||extra.checks.length!==6)throw Error('Incomplete report');
  const report=path.join(trial,'verification.json');
  fs.writeFileSync(report,JSON.stringify({sha256,core,extra},null,2));
  console.log('Original suite '+core.passed+'/10    Additional checks '+extra.passed+'/6');
  for(const x of [...core.reports,...extra.checks])if(!(x.pass??x.passed))console.log('FAIL '+x.name+'\n'+x.error);
  console.log('Report '+report);
  return core.passed===10 && extra.passed===6?0:1;
}
try{process.exitCode=run()}catch(e){console.error(e.message);process.exitCode=2}
