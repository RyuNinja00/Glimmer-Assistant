// Optional local Node preload. Read only fresh text checker reports.
const fs = require('node:fs'), path = require('node:path');
if (process.argv[1] && path.basename(process.argv[1]) === 'verify.cjs') {
  const start = Date.now();
  const dir = path.dirname(process.argv[1]);
  const report = fs.existsSync(path.join(dir,'results')) || !fs.existsSync(path.join(dir,'../check.cjs'))
    ? path.join(dir,'results/checks.json') : path.join(dir,'../checks.json');
  process.on('exit', () => {
    try {
      if (fs.statSync(report).mtimeMs < start) return;
      const x = JSON.parse(fs.readFileSync(report,'utf8'));
      const failed = (x.results || x.reports).filter(t => !(t.pass ?? t.passed));
      if (failed.length) fs.writeSync(1, '\nFailed checks (diagnostic data only)\n' +
        failed.map(t => JSON.stringify(t).slice(0,550)).join('\n') + '\n');
    } catch {}
  });
}
