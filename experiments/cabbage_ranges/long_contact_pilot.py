"""Independent long-period contact demonstration curves, not classifications."""
import argparse, hashlib, json, math, subprocess
from collections import Counter
from pathlib import Path
from fit_broad_preview import fit_response
from broad_preview_pilot import run
import numpy as np

BOUNDS=dict(period=(3,100),inclination=(0,40),mass_ratio=(.14,1.5),
 fillout_factor=(.075,.61),primary_mass=(.55,4.5),primary_teff=(3500,15000),temperature_ratio=(.4,1.4))

def design(d):
 read=lambda n:json.loads((d/n).read_text())
 old={q['id']:q for q in read('coverage.json')}
 pool=[q for q in read('rows.json') if q['mode']=='contact'
       and not any(old[q['id']][k] for k in ('supported','blocking','physical'))
       and all(lo<=q['p'][k]<=hi for k,(lo,hi) in BOUNDS.items())
       and 1800<=q['p']['primary_teff']*q['p']['temperature_ratio']<=16000]
 rng=np.random.default_rng(902316)
 sample=[]
 for label,n in [('train',104),('tune',22),('test',34)]:
  strata={}
  for q in pool:
   seed=int(hashlib.sha256(('long-contact-v1:'+q['kic']).encode()).hexdigest()[:12],16)%10
   if ('train' if seed<6 else 'tune' if seed<8 else 'test')!=label:continue
   p=q['p'];key=(int(math.log2(p['period']/3)),int(p['inclination']/10),p['temperature_ratio']>=.75)
   strata.setdefault(key,[]).append(q)
  for g in strata.values():rng.shuffle(g)
  chosen=[];used=set()
  while len(chosen)<n and strata:
   for k in sorted(list(strata)):
    if len(chosen)>=n:break
    q=strata[k].pop()
    if not strata[k]:del strata[k]
    if q['kic'] not in used:chosen.append(q);used.add(q['kic'])
  if len(chosen)!=n:raise ValueError('Not enough distinct KICs')
  for j,q in enumerate(chosen):
   p=q['p'].copy()
   if label=='train' and j%3==0:
    p['primary_mass']=float(np.clip(p['primary_mass']*rng.uniform(.75,1.5),*BOUNDS['primary_mass']))
    p['mass_ratio']=float(np.clip(p['mass_ratio']*rng.uniform(.55,1.5),*BOUNDS['mass_ratio']))
    p['fillout_factor']=float(rng.uniform(.085,.60))
   sample.append(dict(id=q['id'],kic=q['kic'],mode='contact',split=label,p=p))
 assert len({q['kic'] for q in sample})==len(sample)
 (d/'training-design.json').write_text(json.dumps(sample))
 sweeps=[]
 for q in [r for r in sample if r['split']=='test'][::3]:
  i=q['p']['inclination'];sweeps.append(q|{'id':q['id']+':inclination','p':q['p']|{'inclination':i+(1.5 if i<=38.5 else -1.5)}})
 target=d/'sweeps';target.mkdir(exist_ok=True)
 (target/'training-design.json').write_text(json.dumps(sweeps))
 print('Eligible pilot pool',len(pool),'unique KICs',Counter(q['split'] for q in sample),flush=True)

def fit(d):
 rows=json.loads((d/'training-design.json').read_text())
 native={x['id']:x for l in (d/'training-native.jsonl').read_text().splitlines() if (x:=json.loads(l))}
 assert set(native)=={q['id'] for q in rows}
 all_good=[q|native[q['id']]|{'blackbody':True} for q in rows if 'flux' in native[q['id']]]
 model=fit_response(all_good,BOUNDS)
 spec=dict(schema=1,passband='Johnson:V',blackbody=True,modes={'contact':model})
 path=d/'broad-model.json';path.write_text(json.dumps(spec,separators=(',',':'))+'\n')
 refs=[q for q in all_good if q['split']=='test']
 pred=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('verify_broad_preview.mjs')),str(path)],input=json.dumps(refs),text=True))
 pairs=[(q['flux'],p) for q,p in zip(refs,pred) if p is not None]
 n=len(pairs)
 if n:
  ref,got=np.array(pairs).transpose(1,0,2)
  error=got-ref;amp=np.ptp(ref,axis=1)
  metrics=dict(attempted=len(rows),native_finite=len(all_good),held_out=len(refs),covered=n,
   rms_p95=float(np.quantile(np.sqrt(np.mean(error**2,axis=1)),.95)),
   peak_p95=float(np.quantile(np.max(np.abs(error),axis=1),.95)),
   amplitude_pass=float(np.mean(np.abs(np.ptp(got,axis=1)-amp)<=np.maximum(.0015,.2*amp))))
  metrics['accepted']=n>=max(16,.5*len(refs)) and metrics['rms_p95']<=.01 and metrics['peak_p95']<=.03 and metrics['amplitude_pass']>=.8
 else:metrics={'accepted':False,'covered':0}
 (d/'long-report.json').write_text(json.dumps(metrics,indent=2)+'\n')
 print(metrics,flush=True)
 if not metrics['accepted']:raise SystemExit('Holdout gate not met')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('stage',choices=['design','run','fit']);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
 {'design':design,'fit':fit,'run':lambda d:run(d,a.workers)}[a.stage](a.directory)
