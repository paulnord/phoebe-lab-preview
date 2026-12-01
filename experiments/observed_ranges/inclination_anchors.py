"""Orthogonal, evaluation-only native tests at published inclination anchors."""
import argparse, concurrent.futures as cf,json,math
from pathlib import Path
from generate import DEFAULTS,install,native,lobe
# Representative angles and stellar parameters, not exact replications of
# published solutions (spots/transferred material intentionally not modeled).
CASES=[
 ('GO Cyg','semi_primary',75.67,.71776,.428,10_350,6478,2.8,.83),
 ('V388 Cyg','semi_primary',80.247,.85904,.3653,8750,5543,2.5,.83),
 ('RZ Cas','semi_secondary',83.1,1.1952592,.77/2.28,8600,4480,2.28,.49),
 ('SZ Her','semi_secondary',87.566,.8180837,.4715,7262,4881,1.58,.72),
]
a=argparse.ArgumentParser();a.add_argument('out',type=Path); args=a.parse_args()
tasks=[]
for name,mode,i,P,q,T1,T2,M1,shape in CASES:
 for delta in (-2,-1,0,1,2,):
  if i+delta>90:continue
  p=DEFAULTS|dict(inclination=i+delta,period=P,mass_ratio=q,primary_teff=T1,
      temperature_ratio=T2/T1,primary_mass=M1,shape=shape)
  tasks.append((mode,f'{name}:{delta}',p))
with cf.ProcessPoolExecutor(max_workers=2,initializer=install) as pool:
 with args.out.open('w',buffering=1) as f:
  for task,result in zip(tasks,pool.map(native,tasks)):
   result['mode']=task[0]
   f.write(json.dumps(result,separators=(',',':'))+'\n')
