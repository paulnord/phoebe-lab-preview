"""Fit only on train; select with tune; audit independent systems and slider pairs."""
import argparse,base64,gzip,json,subprocess
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from generate import DOMAINS,ROOT
def as_array(x):
 return np.asarray(x,dtype=float)
def fit_mode(mode,rows,report):
 src={'mode':mode,'bounds':DOMAINS[mode],'rows':[r['p'] for r in rows]}
 basis=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('bases.mjs'))],input=json.dumps(src),text=True))
 exact=as_array([r['flux'] for r in rows])
 flags={s:np.array([r['id'].startswith(s+':') for r in rows]) for s in ('train','tune','test','stress')}
 tr,tu,te=map(flags.get,('train','tune','test'))
 if min(tr.sum(),tu.sum(),te.sum())<8:return None
 eps=1e-12
 rms=lambda x:np.sqrt(np.mean(x*x,axis=-1))
 norm=lambda x:x/np.median(x,axis=1)[:,None]
 by_id={r['id']:j for j,r in enumerate(rows)}
 pairs=[]
 for id,idx in by_id.items():
  if id.startswith('stress:') and id.endswith(':-1'):
   j=by_id.get(id[:-2]+'1')
   if j is not None and rows[idx]['ntri']==rows[j]['ntri']:pairs.append((id.split(':')[2],idx,j))
 best=None
 for feat in ('raw','geometry') if mode!='detached' else ('raw',):
  f=as_array([y[feat] for y in basis]);dist=cdist(f,f[tr],metric='sqeuclidean')
  for base in (('discs','physical','flat') if mode=='detached' else ('physical','flat')):
   usable=np.array([y[base] is not None for y in basis])
   z=as_array([y[base] if y[base] is not None else [1.]*129 for y in basis])
   train=tr&usable;tune=tu&usable
   if train.sum()<8 or tune.sum()<8:continue
   d=dist[:,usable[tr]]
   y=exact[train]-z[train]
   for gamma in (.12,.24,.5,.95,1.5):
    k=np.exp(-gamma*d)
    for ridge in (.0003,.003,.02,.12,1.5):
     w=np.linalg.solve(k[train]+ridge*np.eye(train.sum()),y)
     pred=norm(z+k@w)
     curve=rms(pred[tune]-exact[tune])
     # Penalize a candidate that gives up known coverage to look accurate.
     score=float(np.mean(curve)+.35*np.quantile(curve,.90)+.03*(1-tune.sum()/tu.sum()))
     if best is None or score<best[0]:
      best=(score,feat,base,gamma,ridge,f[train],w,pred,usable,np.sqrt(np.min(d,axis=1)),z)
 if best is None:return None
 score,feat,base,gamma,ridge,centers,w,pred,usable,nearest,z=best
 cap=float(np.quantile(nearest[tu&usable],.95)*1.08)
 covered=usable&(nearest<=cap)&(pred.min(axis=1)>0)&np.all(np.isfinite(pred),axis=1)
 valid=te&covered
 curve=np.array(rms(pred[valid]-exact[valid]))
 rs=defaultdict(list)
 for key,i,j in pairs:
  if not (covered[i] and covered[j]):continue
  rr=exact[j]-exact[i]; pp=pred[j]-pred[i]
  if rms(rr)>4e-4:
   rs[key].append([float(rms(pp-rr)),float(rms(rr)),float(np.dot(pp,rr)/(eps+np.linalg.norm(pp)*np.linalg.norm(rr)))])
 stats={k:dict(n=len(a),mean_error=float(np.mean(as_array(a)[:,0])),median_cosine=float(np.median(as_array(a)[:,2]))) for k,a in rs.items()}
 stats0=dict(train=int(tr.sum()),tune=int(tu.sum()),test=int(te.sum()),covered=int(valid.sum()),
  test_mean=float(np.mean(curve)) if len(curve) else None,test_p95=float(np.quantile(curve,.95)) if len(curve) else None,
  baseline_mean=float(np.mean(rms(norm(z[valid])-exact[valid]))) if len(curve) else None,
  stress=stats,stress_pairs_raw=len(pairs),basis=base,features=feat,median_dist_cap=cap)
 incl=stats.get('inclination',{})
 # Provisional release gate: 70% coverage, 1% mean / 2.5% p95
 # normalized flux RMS, correct inclination trend on measurable held-out pairs.
 accepted=bool(len(curve)>=max(16,.70*te.sum()) and np.mean(curve)<=.01 and np.quantile(curve,.95)<=.025 and
  incl.get('n',0)>=2 and incl.get('median_cosine',-1)>=.8 and incl.get('mean_error',1)<=.018)
 report.update(stats0|{'accepted':accepted})
 return dict(accepted=accepted,bounds=DOMAINS[mode],features=feat,base=base,gamma=gamma,
  centers=np.round(centers,8).tolist(),weights=np.round(w,8).tolist(),ridge=ridge,maxDistance=cap)
def main():
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 spec={'schema':'observed-ranges-v1','modes':{},'lobes':json.loads(Path(__file__).with_name('lobes.json').read_text())}; report={}
 for mode in DOMAINS:
  allrows=[json.loads(l) for l in (a.run/(mode+'.jsonl')).read_text().splitlines() if l]
  rows=sorted((r for r in allrows if 'flux' in r),key=lambda r:r['id'])
  report[mode]={'attempted':len(allrows),'finite':len(rows),'failures':Counter(r['error'].split(' at time=')[0] for r in allrows if 'error' in r).most_common()}
  if rows:
   ans=fit_mode(mode,rows,report[mode])
   if ans is not None and ans['accepted']:
    weights=as_array(ans.pop('weights')).astype('<f4')
    ans['weights_f32le']=base64.b64encode(weights.tobytes()).decode('ascii')
    spec['modes'][mode]=ans
 print(json.dumps(report,indent=2))
 (a.output/'metrics.json').write_text(json.dumps(report,indent=2)+'\n')
 data=(json.dumps(spec,separators=(',',':'))+'\n').encode()
 (a.output/'observed-range-model.json.gz').write_bytes(gzip.compress(data,mtime=0,compresslevel=7))
if __name__=='__main__':main()
