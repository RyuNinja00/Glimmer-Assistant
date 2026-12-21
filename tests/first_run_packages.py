"""Reproduce package installation in a clean hosted profile with dependency diagnostics."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("Use a disposable GitHub-hosted runner.")
root=Path(os.environ["LOCALAPPDATA"])/"GlimmerWorkshop"
tools=root/"work/tools"
tools.mkdir(parents=True)
shutil.copy("work/tools/package.json",tools)
node=Path("C:/Program Files/nodejs/node.exe")
npm=node.parent/"node_modules/npm/bin/npm-cli.js"
print("Node",node.exists(),node.resolve(),"npm",npm.exists(),shutil.which("npm"))
print("Python",sys.executable,sys.version)
env=dict(os.environ,npm_config_cache=str(root/"npm-cache"),PIP_NO_CACHE_DIR="1")
def check(args):
    return subprocess.run(args,cwd=root,env=env,stdin=subprocess.DEVNULL).returncode
check([node,"--version"])
check([node,npm,"--version"])
code=check([node,npm,"install","--prefix",tools,"--ignore-scripts","--no-fund","--no-audit"])
print("NPM result",code)
cad=check([sys.executable,"-m","pip","install","--dry-run","--quiet","--only-binary=:all:","-r",
           Path("outputs/Glimmer-Lab/cad-requirements.txt").resolve()])
print("CAD resolver result",cad)
assert not code and not cad
