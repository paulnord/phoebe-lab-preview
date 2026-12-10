"""Fit native residuals; select on tune only, report separate KIC holdouts."""
import argparse,base64,gzip,json,subprocess
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from design import DOMAINS,ROOT

def rms(a):return np.sqrt(np.mean(a*a,axis=-1))
def stats(y,pred,mask):
 d=pred[mask]-y[mask];r=rms(d);p=np.max(np.abs(d),axis=1)
 return dict(covered=int(mask.sum()), rms_median=float(np.median(r)),rms_p95=float(np.quantile(r,.95)),
             rms_max=float(max(r)), peak_p95=float(np.quantile(p,.95)),peak_max=float(max(p))) if len(d) else dict(covered=0)
def fit(items,*,bounds=None):
 refs=np.asarray([r['flux'] for r in items]); which=np.array([r['split'] for r in items]); mode=items[0]['mode']
 tr=which=='train';tu=which=='tune';te=which=='test'
 if min(tr.sum(),tu.sum(),te.sum())<8:return None,{'finite_train':int(tr.sum()),'finite_tune':int(tu.sum()),'finite_test':int(te.sum())}
 basis=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('basis.mjs'))],input=json.dumps(items),text=True))
 base=np.asarray([r['base'] for r in basis])
 atmosphere=np.asarray([r['atmosphere'] for r in basis])
 best=None
 for variant,key in [('scale','x'),('photo','z')]:
  f=np.asarray([r[key] for r in basis]);d=cdist(f,f[tr],'sqeuclidean');near=np.min(d,axis=1)**.5
  distcuts=[float(np.quantile(near[tu],q)) for q in [.55,.70,.85,.95,1]]
  for kind in ['base','residual','flat']:
   offset=base if kind!='flat' else np.ones_like(base)
   y=refs[tr]-offset[tr]
   profiles=[(0,0)] if kind=='base' else [(g,r) for g in (.35,.8,1.5,3,6) for r in (.001,.01,.09,.35)]
   for gamma,ridge in profiles:
    if kind=='base':pred=base;w=None
    else:
     k=np.exp(-gamma*d);w=np.linalg.solve(k[tr]+ridge*np.eye(tr.sum()),y)
     pred=offset+k@w;pred=pred/np.median(pred,axis=1)[:,None]
    delta=pred-refs;error=rms(delta);peak=np.max(np.abs(delta),axis=1)
    for cap in distcuts:
     mask=tu&atmosphere&(near<=cap)&(pred.min(axis=1)>0)
     if mask.sum()<max(8,.50*tu.sum()):continue
     # Prefer coverage, but explicitly penalize severe eclipse/phase errors.
     e=error[mask];pk=peak[mask]
     if np.quantile(e,.95)>.028 or np.quantile(pk,.95)>.10:continue
     score=float(np.mean(e)+.50*np.quantile(e,.90)+.12*np.quantile(pk,.9)+.018*(1-mask.sum()/tu.sum()))
     if best is None or score<best[0]:
      best=(score,variant,kind,gamma,ridge,f[tr],w,pred,near,cap,mask)
 if best is None:return None,{'finite_train':int(tr.sum()),'finite_tune':int(tu.sum()),'finite_test':int(te.sum()),'failure':'tuning gate'}
 score,variant,kind,gamma,ridge,centers,w,pred,near,cap,tumask=best
 covered=atmosphere&(near<=cap)&(pred.min(axis=1)>0)
 check=stats(refs,pred,te&covered)
 sweep=[]
 ix={r['id']:j for j,r in enumerate(items)}
 for j,row in enumerate(items):
  if row['split']!='sweep':continue
  i=ix.get(row['id'].replace(':sweep:',':test:'))
  if i is None or not (covered[i] and covered[j]):continue
  a=refs[j]-refs[i];b=pred[j]-pred[i]
  if rms(a)>.0006:sweep.append([float(rms(a-b)),float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-20))])
 catalog=te&np.array([':synthetic-' not in r['id'] for r in items])
 check['catalog_test']=dict(finite=int(catalog.sum()),**stats(refs,pred,catalog&covered))
 if np.any(te&~catalog):
  check['supplemental_test']=dict(finite=int((te&~catalog).sum()),**stats(refs,pred,te&~catalog&covered))
 check.update(finite_train=int(tr.sum()),finite_tune=int(tu.sum()),finite_test=int(te.sum()),
              tuning=stats(refs,pred,tumask),basis=kind,variant=variant,maxDistance=cap,
              sweep_count=len(sweep),sweep_median_cosine=float(np.median(np.asarray(sweep)[:,1])) if sweep else None,
              sweep_median_rms=float(np.median(np.asarray(sweep)[:,0])) if sweep else None)
 accepted=bool(check['covered']>=max(11,.45*te.sum()) and check.get('rms_p95',1)<=.028 and check.get('peak_p95',1)<=.10 and check.get('rms_max',1)<=.05 and
               (len(sweep)<2 or check['sweep_median_cosine']>=.65))
 check['accepted']=accepted
 curve_rows=[dict(id=r['id'],covered=bool(covered[j]),rms=float(rms(pred[j]-refs[j])),
                  peak=float(max(abs(pred[j]-refs[j])))) for j,r in enumerate(items) if te[j]]
 check['test_rows']=curve_rows
 if not accepted:return None, check
 bounds=bounds if bounds is not None else DOMAINS['detached' if mode=='sphere' else mode]
 out=dict(kind=kind,variant=variant,centers=centers.tolist(),bounds=bounds,gamma=gamma,maxDistance=cap)
 if w is not None:out['weights_f32le']=base64.b64encode(w.astype('<f4').tobytes()).decode()
 return out,check

def main():
 cli=argparse.ArgumentParser();cli.add_argument('dir',type=Path);cli.add_argument('--supplement',type=Path);a=cli.parse_args()
 design=json.loads((a.dir/'design.json').read_text())
 actual={x['id']:x for line in (a.dir/'native.jsonl').read_text().splitlines() if line and (x:=json.loads(line))}
 if a.supplement:
  design+=json.loads((a.supplement/'design.json').read_text())
  actual.update(x for line in (a.supplement/'native.jsonl').read_text().splitlines() if line and (r:=json.loads(line)) for x in [(r['id'],r)])
 spec=dict(schema=1,passband='Johnson:V',modes={});report={}
 for mode in ['contact','semi_secondary','detached','sphere']:
  rows=[r|actual[r['id']] for r in design if r['mode']==mode and r['id'] in actual]
  items=[r for r in rows if 'flux' in r]
  model,check=fit(items) if items else (None,{})
  report[mode]=dict(check,attempted=len(rows),native_failures=Counter(x['error'] for x in rows if 'error' in x).most_common())
  if model:spec['modes'][mode]=model
 (a.dir/'metrics.json').write_text(json.dumps(report,indent=2)+'\n')
 (a.dir/'cabbage-range-model.json.gz').write_bytes(gzip.compress((json.dumps(spec,separators=(',',':'))+'\n').encode(),mtime=0))
 print(json.dumps({k:{x:y for x,y in v.items() if x not in ('test_rows','native_failures')} for k,v in report.items()},indent=2))
if __name__=='__main__':main()
