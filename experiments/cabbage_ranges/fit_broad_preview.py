"""Tune on one KIC partition, then evaluate once on never-trained KICs."""
import argparse, base64, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from fit import rms
from scipy.spatial.distance import cdist
from broad_preview_pilot import DOMAINS

def fit_response(items,bounds):
 """Select curve and amplitude accuracy on tune only; return no test outputs."""
 train=[r for r in items if r['split']=='train'];tune=[r for r in items if r['split']=='tune']
 group=train+tune;n=len(train)
 basis=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('basis.mjs'))],input=json.dumps(group),text=True))
 ref=np.array([r['flux'] for r in group],dtype=float)
 denom=np.maximum(.0015,.2*np.ptp(ref[n:],axis=1))
 sin2=np.sin(np.deg2rad([r['p']['inclination'] for r in group]))**2
 best=None
 for variant,key in [('scale','x'),('photo','z')]:
  coords=np.array([r[key] for r in basis]);d=cdist(coords,coords[:n],'sqeuclidean')
  distance=np.sqrt(d[n:].min(axis=1));caps=np.quantile(distance,[.75,.9,1])
  for kind in ('flat','residual'):
   base=np.ones_like(ref) if kind=='flat' else np.array([r['base'] for r in basis])
   for choice in ('none','sin2'):
    signal=sin2 if choice=='sin2' else np.ones(len(group))
    scaled=(ref[:n]-base[:n])/np.maximum(.01,signal[:n,None])
    for gamma in (.35,.8,1.5,3,6,12):
     k=np.exp(-gamma*d)
     for reg in (.0003,.001,.004,.01,.035,.09,.25):
      weight=np.linalg.solve(k[:n]+reg*np.eye(n),scaled)
      guess=base[n:]+signal[n:,None]*(k[n:]@weight)
      guess=guess/np.median(guess,axis=1)[:,None]
      residual=rms(guess-ref[n:])
      amp=np.abs(np.ptp(guess,axis=1)-np.ptp(ref[n:],axis=1))/denom
      for cap in caps:
       valid=(distance<=cap)&(guess.min(axis=1)>0)
       if valid.sum()<max(8,.7*len(tune)):continue
       score=(.4*np.mean(amp[valid]>1)+.13*np.mean(np.minimum(amp[valid],4))
              +18*np.mean(residual[valid])+8*np.quantile(residual[valid],.9)+.7*(1-np.mean(valid)))
       if best is None or score<best[0]:
        best=(score,dict(kind=kind,variant=variant,signalScale=choice,gamma=gamma,
          centers=coords[:n].tolist(),bounds=bounds,maxDistance=float(cap),
          weights_f32le=base64.b64encode(weight.astype('<f4').tobytes()).decode()))
 return best[1] if best else None

def main():
 a=argparse.ArgumentParser();a.add_argument('dir',type=Path);arg=a.parse_args();d=arg.dir
 rows=json.loads((d/'training-design.json').read_text())
 native={r['id']:r for l in (d/'training-native.jsonl').read_text().splitlines() if (r:=json.loads(l))}
 if set(native)!={r['id'] for r in rows}:raise RuntimeError('development simulation batch incomplete')
 rows=[r for r in rows if r['split']!='test']
 new=d/'second'
 independent=json.loads((new/'training-design.json').read_text())
 indep_native={r['id']:r for l in (new/'training-native.jsonl').read_text().splitlines() if (r:=json.loads(l))}
 if set(indep_native)!={r['id'] for r in independent}:raise RuntimeError('fresh holdout simulation batch incomplete')
 assert not ({r['kic'] for r in rows}&{r['kic'] for r in independent})
 rows+=independent;native.update(indep_native)
 spec=dict(schema=1,passband='Johnson:V',blackbody=True,modes={});result={}
 for mode,bounds in DOMAINS.items():
  group=[r|native[r['id']]|{'blackbody':True} for r in rows if r['mode']==mode]
  finite=[r for r in group if 'flux' in r]
  tests=[r for r in finite if r['split']=='test']
  candidate=fit_response(finite,bounds)
  result[mode]=dict(fit={k:candidate[k] for k in ('signalScale','kind','variant') } if candidate else None,attempts=len(group),native_success=len(finite))
  if not candidate:continue
  with tempfile.TemporaryDirectory() as temp:
   f=Path(temp)/'candidate.json';f.write_text(json.dumps(spec|{'modes':{mode:candidate}}))
   test=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('verify_broad_preview.mjs')),str(f)],input=json.dumps(tests),text=True))
  out=[(np.array(r['flux']),np.array(y)) for r,y in zip(tests,test) if y is not None]
  if not out:continue
  native_flux,preview=np.array(out).transpose(1,0,2)
  delta=preview-native_flux
  amp=np.ptp(native_flux,axis=1);amp_error=np.abs(np.ptp(preview,axis=1)-amp)
  metrics=dict(covered=len(out),finite_holdouts=len(tests),rms_p95=float(np.quantile(rms(delta),.95)),
    peak_p95=float(np.quantile(np.max(np.abs(delta),axis=1),.95)),
    amplitude_pass=float(np.mean(amp_error<=np.maximum(.0015,.20*amp))))
  metrics['accepted']=(metrics['covered']>=max(12,.5*len(tests)) and metrics['rms_p95']<=.01
                        and metrics['peak_p95']<=.03 and metrics['amplitude_pass']>=.8)
  result[mode]['rendered_test']=metrics
  if metrics['accepted']:spec['modes'][mode]=candidate
 (d/'broad-model.json').write_text(json.dumps(spec,separators=(',',':'))+'\n')
 (d/'broad-report.json').write_text(json.dumps(result,indent=2)+'\n')
 for m,r in result.items():print(m,{k:v for k,v in r.items() if k!='fit'},flush=True)
if __name__=='__main__':main()
