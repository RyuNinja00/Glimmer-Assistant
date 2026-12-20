import sys
from pathlib import Path
W=Path(__file__).resolve().parent
sys.path.append(str(W))
import v2_trials as t
from studio_admin import profile,read,T,active
import versions
p=profile()
assert p==read(T/'baseline.json')['profile']
for tag in ['lid','fit']:t.run(tag,'repeat')
try:
    versions.switch(1)
    assert 'revise_project' not in active()['description']
    for tag in ['lid','fit']:t.run(tag,'oldrepeat')
finally:
    versions.switch(2)
assert profile()==p and 'revise_project' in active()['description']
print('Rollback and restoration verified. Profile unchanged.',flush=True)
t.cases['repair']='My Inbox/RateDemo app gives 24 instead of 48 when I enter 12 grams and 6 hours. It also scrolls sideways on my phone. Diagnose it in a staged copy, run the browser checks, repair both problems and retest the same calculation at 360, 390 and 1280 px. Tell me where the fixed copy is and what passed.'
t.run('repair','blind')
