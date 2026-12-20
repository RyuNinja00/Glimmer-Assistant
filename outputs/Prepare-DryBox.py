"""Prepare a separate DryBox copy. No model calls or project edits."""
import argparse,hashlib,shutil,tempfile,sys
from pathlib import Path
here=Path(__file__).resolve().parent
w=here.parent/'work'
sys.path.insert(0,str(w))
from navigation import supplement
def prepare():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,help='trusted DryBox index.html or containing folder')
    parser.add_argument('--profile',choices=['base','memo','map','mapmemo'],default='mapmemo')
    args=parser.parse_args()
    src=args.source.resolve(strict=True)
    if src.is_dir():src=src/'index.html'
    if src.name.lower()!='index.html':parser.error('Select a DryBox index.html')
    data=src.read_bytes()
    if not all(x in data for x in (b'dryboxlab_v1',b'measBody',b'runDiagnostics')):parser.error('Expected the DryBox Lab fixture layout')
    original=w/'DryBox-original'
    if hashlib.sha256((original/'verify.cjs').read_bytes()).hexdigest()!='e3fc84818dd5dbbf48ee0fc1e991ecaf88624830af8d8ad3f9e0e456d8d2b7b3':raise ValueError('Verifier changed')
    app=Path(tempfile.mkdtemp(prefix='dry-copy-',dir=w))
    (app/'index.html').write_bytes(data)
    for file in ('verify.cjs','AGENTS.md'):shutil.copyfile(original/file,app/file)
    shutil.copyfile(w/'DryBox-OpenCode-Medium/opencode.jsonc',app/'opencode.jsonc')
    supplement(app,args.profile)
    print(app)
if __name__=='__main__':prepare()
