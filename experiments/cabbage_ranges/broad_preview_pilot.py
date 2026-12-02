"""Independent KIC split for low-inclination contact and middle-inclination semi-detached."""
import argparse, json, math, hashlib, random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch
from simulate import native,install
import numpy as np

DOMAINS={
 'contact':dict(period=(.22,3),inclination=(0,40),mass_ratio=(.15,1.48),fillout_factor=(.075,.61),primary_mass=(.65,2.8),primary_teff=(3600,10000),temperature_ratio=(.4,1.4)),
 'semi_secondary':dict(period=(.6,15),inclination=(40,72),mass_ratio=(.15,1.48),radius_primary=(.015,.32),primary_mass=(.6,3.6),primary_teff=(3500,13000),temperature_ratio=(.40,1.40)),
}

def lobe(q):
 a=q**(1/3);return .49*a*a/(.6*a*a+math.log1p(a))

def split(kic):
 code=int(hashlib.sha256(('preview-66-v1:'+kic).encode()).hexdigest()[:12],16)%10
 return 'train' if code<6 else 'tune' if code<8 else 'test'

def design(d):
 rows=json.loads((d/'rows.json').read_text())
 old={x['id']:x for x in json.loads((d/'coverage.json').read_text())}
 rng=np.random.default_rng(1797)
 selected=[]
 for mode,b in DOMAINS.items():
  pool=[]
  for q in rows:
   k=old[q['id']];p=q['p']
   if q['mode']!=mode or k['supported'] or k['blocking'] or k['physical']:continue
   if not all(lo<=p[k]<=hi for k,(lo,hi) in b.items()):continue
   t=p['primary_teff']*p['temperature_ratio']
   if not 1800<=t<=16000:continue
   pool.append(q)
  print(mode,len(pool))
  for label,n in [('train',72),('tune',16),('test',26)]:
   groups={}
   for q in pool:
    if split(q['kic'])!=label:continue
    p=q['p']; strata=(math.floor(math.log2(p['period'])),int(p['inclination']/10),p['temperature_ratio']>=.75)
    groups.setdefault(strata,[]).append(q)
   for g in groups.values():rng.shuffle(g)
   picked=[]
   while len(picked)<n and groups:
    for g in sorted(list(groups)):
     if len(picked)>=n:break
     picked.append(groups[g].pop())
     if not groups[g]:del groups[g]
   for j,x in enumerate(picked):
    p=x['p'].copy()
    if label=='train' and j%3==0:
     old_q=p['mass_ratio'];p['mass_ratio']=float(np.clip(old_q*rng.uniform(.52,1.5),.15,1.48))
     p['primary_mass']=float(np.clip(p['primary_mass']*rng.uniform(.75,1.5),*b['primary_mass']))
     if mode=='contact':p['fillout_factor']=float(rng.uniform(.09,.60))
     else:
      fill=p['radius_primary']/lobe(1/old_q)
      p['radius_primary']=float(np.clip(fill*lobe(1/p['mass_ratio']),*b['radius_primary']))
    selected.append(dict(id=x['id'],kic=x['kic'],mode=mode,split=label,p=p))
 assert all(len({x['split'] for x in selected if x['kic']==k})==1 for k in {x['kic'] for x in selected})
 print(Counter((x['mode'],x['split']) for x in selected),flush=True)
 (d/'training-design.json').write_text(json.dumps(selected))

def independent(d):
 rows=json.loads((d/'rows.json').read_text())
 old={x['id']:x for x in json.loads((d/'coverage.json').read_text())}
 a=json.loads((d/'training-design.json').read_text())
 # Exclude the earlier native-feasibility probe as well as all development KICs.
 probe_rng=random.Random(3823066); probe=[]
 for mode in ('detached','semi_secondary','contact'):
  legal=[x for x in rows if x['mode']==mode and not any(old[x['id']][k] for k in ('supported','physical','blocking'))]
  for j in range(3):
   group=[x for x in legal if (0 if x['p']['inclination']<40 else 1 if x['p']['inclination']<72 else 2)==j]
   probe.extend(probe_rng.sample(group,min(8,len(group))))
 exclude={x['kic'] for x in a+probe}
 out=[];rng=random.Random(573911)
 for mode,b in DOMAINS.items():
  pool=[x for x in rows if x['kic'] not in exclude and x['mode']==mode
        and not any(old[x['id']][k] for k in ('supported','physical','blocking'))
        and all(lo<=x['p'][k]<=hi for k,(lo,hi) in b.items())
        and 1800<=x['p']['primary_teff']*x['p']['temperature_ratio']<=16000]
  rng.shuffle(pool);used=set()
  for x in pool:
   if x['kic'] in used:continue
   used.add(x['kic'])
   out.append({k:x[k] for k in ('id','p','mode','kic')}|{'split':'test'})
   if len(used)==26:break
  if len(used)!=26:raise ValueError('Insufficient independent KICs')
 target=d/'second';target.mkdir(exist_ok=True)
 (target/'training-design.json').write_text(json.dumps(out))

def simulate(row):
 import phoebe
 cls=phoebe.frontend.bundle.Bundle
 old=cls.run_compute
 def blackbody(b,*a,**kw):
  b.set_value_all('atm',context='compute',value='blackbody')
  for name,val in [('ld_mode','manual'),('ld_func','linear'),('ld_coeffs',[.5])]:
   b.set_value_all(name,context='dataset',dataset='observed_lc',value=val)
  return old(b,*a,**kw)
 with patch.object(cls,'run_compute',blackbody):
  mesh0=1400 if row['split']=='test' else 800
  for n in (mesh0,1800,2400):
   try:
    _,flux=native.ENGINE._raw_model(row['p'],'preview',phases=np.linspace(-.5,.5,129),ntriangles=n)
    return dict(id=row['id'],flux=flux.tolist(),mesh=n)
   except Exception as err:
    native.ENGINE._reset_curve_bundle(row['p'])
    error=str(err).split(' Runtime diagnostic:')[0][:320]
    if 'mesh failed or incomplete' not in error.lower():break
 return dict(id=row['id'],error=error)

def run(d,workers):
 path=d/'training-native.jsonl'
 done={r['id'] for l in path.read_text().splitlines() if (r:=json.loads(l))} if path.exists() else set()
 rows=[r for r in json.loads((d/'training-design.json').read_text()) if r['id'] not in done]
 # Interleave families and splits to catch problems early.
 np.random.default_rng(1278).shuffle(rows)
 print('Starting',len(rows),'remaining native PHOEBE curves',flush=True)
 with path.open('a',buffering=1) as f,ProcessPoolExecutor(max_workers=workers,initializer=install) as pool:
  for n,future in enumerate(as_completed([pool.submit(simulate,x) for x in rows]),1):
   f.write(json.dumps(future.result(),separators=(',',':'))+'\n')
   if n%20==0 or n==len(rows):print(n,'of',len(rows),flush=True)

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('dir',type=Path);a.add_argument('stage',choices=['design','independent','run']);a.add_argument('--workers',type=int,default=3);p=a.parse_args()
 if p.stage=='design':design(p.dir)
 elif p.stage=='independent':independent(p.dir)
 else:run(p.dir,p.workers)
