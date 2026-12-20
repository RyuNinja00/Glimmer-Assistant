import os,sys,json,shutil,tempfile
from pathlib import Path
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'outputs/Glimmer-Lab'))
os.environ['GLIMMER_DESK_STATE']=str(w/'testrepair')
import desk,lab
root=Path(tempfile.mkdtemp(prefix='dry-stage-',dir=w))
src=w/'DryBox-original/index.html'
shutil.copy(src,root)
recipe=next(x for x in desk.prefs()['favorites'] if 'DryBox repair' in x['name'])
output=desk.work(dict(**recipe,project=str(root)))
print(output['folder'],output['answer'][:380],flush=True)
assert src.read_bytes()==(root/'index.html').read_bytes()
child=desk.api(dict(action='continue',project=str(root),folder=output['folder']))['project']
print(desk.api(dict(action='project',project=child))['count'],'indexed after continuation',desk.checkstudio())
