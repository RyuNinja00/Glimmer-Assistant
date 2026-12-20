from pathlib import Path
import os,sys
w=Path(__file__).parent.resolve()
sys.path.insert(0,str(w.parent/'outputs/Glimmer-Lab'))
os.environ['GLIMMER_DESK_STATE']=str(w/'testdeskstate')
import desk
root=w/'testinbox'
root.mkdir(exist_ok=True)
def run(mode,task,**kwargs):
 r=desk.work(dict(project=str(root),mode=mode,task=task,**kwargs))
 print(mode,r['folder'],r['answer'][:260],len(r['sources']),flush=True)
print(desk.checkstudio(),flush=True)
run('app','Build a simple offline unit converter for grams to ounces with a numeric input and live result. Include a reset button. Use fewer than 100 lines.',targets='index.html')
run('design','Make an L bracket. Use 60 x 32 x 4 base plate centered at (0,0,2). Vertical plate 60 by 4 by 26 centered at (0,14,17). Cut 5 mm diameter through holes vertically at (-20,-3) and (20,-3). One 8 mm through hole along Y through the upright centered at (0,14,17).',kind='part',**{'continue':False})
run('web','Summarize the supported uses in two sentences with numbered citations.',term='https://cadquery.readthedocs.io/en/latest/',**{'continue':False})
run('github','Give a two-sentence status with numbered references.',term='CadQuery/cadquery',**{'continue':False})
