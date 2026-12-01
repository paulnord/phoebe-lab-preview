"""Run synthetic reference curves at the workbench's own settings."""
import argparse,concurrent.futures as cf,json,os,sys,warnings
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
os.environ.update(PHOEBE_ENABLE_MPI='FALSE',PHOEBE_ENABLE_ONLINE_PASSBANDS='FALSE',PHOEBE_ENABLE_PLOTTING='FALSE',PHOEBE_MULTIPROC_NPROCS='0')
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'observed_ranges'))
from generate import install
import generate as native
GRID=np.linspace(-.5,.5,129)
def compute(row):
 p=row['p']; mode=row['mode']; dense=row['split'] in ('test','sweep')
 try:
  _,y=native.ENGINE._raw_model(p,'preview',phases=GRID,ntriangles=(1500 if dense else 800) if mode not in ('sphere','detached') else (800 if dense else 500))
  return {'id':row['id'],'flux':y.tolist()}
 except Exception as e:
  native.ENGINE._reset_curve_bundle(p)
  return {'id':row['id'],'error':str(e).split(' Runtime diagnostic:')[0][:330]}
def main():
 p=argparse.ArgumentParser();p.add_argument('dir',type=Path);p.add_argument('--workers',type=int,default=7);a=p.parse_args()
 out=a.dir/'native.jsonl';ids={json.loads(x)['id'] for x in out.read_text().splitlines()} if out.exists() else set()
 items=[r for r in json.loads((a.dir/'design.json').read_text()) if r['id'] not in ids]
 print(len(items),'to run',flush=True)
 with out.open('a',buffering=1) as f,cf.ProcessPoolExecutor(max_workers=a.workers,initializer=install) as pool:
  submitted={pool.submit(compute,x) for x in items}
  for i,future in enumerate(cf.as_completed(submitted),1):
   f.write(json.dumps(future.result(),separators=(',',':'))+'\n')
   if i%20==0 or i==len(items):print(i,'/',len(items),flush=True)
if __name__=='__main__':main()
