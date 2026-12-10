"""Build a KIC-separated experiment. The catalog supplies coordinates, never flux labels."""
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
def lobe(q):
 x=q**(1/3);return .49*x*x/(.6*x*x+math.log1p(x))
def number(r,k,default=None):
 try:
  x=float(r[k]);return x if math.isfinite(x) else default
 except (KeyError,TypeError,ValueError):return default
DOMAINS={
 'detached':dict(inclination=(35,90),mass_ratio=(.10,2),radius_primary=(.015,.32),radius_secondary=(.015,.29),temperature_ratio=(.40,1.4),period=(.2,100),eccentricity=(0,.5),omega=(0,360),primary_teff=(3900,11000),primary_mass=(.55,4.5)),
 'contact':dict(inclination=(0,90),mass_ratio=(.14,1.5),shape=(.05,.67),temperature_ratio=(.48,1.26),period=(.2,3),primary_teff=(4300,8500),primary_mass=(.65,3)),
 'semi_secondary':dict(inclination=(30,90),mass_ratio=(.14,1.5),shape=(.05,.94),temperature_ratio=(.40,1.26),period=(.20,15),primary_teff=(4300,10000),primary_mass=(.65,3.5)),
}
def row(r):
 mode={'semidetached':'semi_secondary','contact':'contact','detached':'detached'}.get(r['selected_geometry'])
 if not mode:return None
 keys={'inclination':'model_incl_deg','mass_ratio':'model_q','radius_primary':'model_r1_over_a','radius_secondary':'model_r2_over_a','temperature_ratio':'model_teff_ratio','primary_teff':'model_T1_fixed_K','period':'period','eccentricity':'model_ecc','omega':'model_per0_deg'}
 p={k:number(r,v,90 if k=='omega' else 0 if k=='eccentricity' else None) for k,v in keys.items()}
 if any(v is None for v in p.values()):return None
 p['omega']%=360
 conditional=number(r,'model_m1_conditional_msun')
 if r.get('mass_constraint','').startswith('SB2') and conditional and .55<=conditional<=4.5:
  p['primary_mass']=conditional; scale='conditional_sb2'
 else:p['primary_mass']=1.2; scale='reference_not_measured'
 p.update(contact=mode=='contact',semidetached=mode.startswith('semi'),donor='secondary',
          distortion=True,irradiation=False,fillout_factor=.2,epoch=0)
 if mode=='contact':p['shape']=.2
 if mode.startswith('semi'):p['shape']=p['radius_primary']/lobe(1/p['mass_ratio'])
 flags=r.get('model_flags','')
 return {'id':r['ephem_id'],'kic':r['kic'],'mode':mode,'p':p,'scale':scale,
         'mass_conditional':conditional,'q_assumed':'q_assumed' in flags,
         'poor':r['poor_fit'].lower()=='true','fourier':r['beats_fourier_holdout'].lower()=='true',
         'constant':r['beats_constant_holdout'].lower()=='true'}
def eligible(item,strict=False):
 p=item['p'];m=item['mode']
 if any(not a<=p[k]<=b for k,(a,b) in DOMAINS[m].items()):return False
 if not 2900<=p['primary_teff']*p['temperature_ratio']<=15000:return False
 if m=='detached':
  cap=(.94 if strict else .994)*(1-p['eccentricity'])
  return p['radius_primary']<cap*lobe(1/p['mass_ratio']) and p['radius_secondary']<cap*lobe(p['mass_ratio'])
 return True
def split(kic):
 i=int(hashlib.sha256(('cabbage-20261201:'+kic).encode()).hexdigest()[:8],16)%10
 return 'test' if i<2 else 'tune' if i<4 else 'train'
def main():
 a=argparse.ArgumentParser();a.add_argument('summary',type=Path);a.add_argument('directory',type=Path);p=a.parse_args()
 p.directory.mkdir(exist_ok=True,parents=True)
 rows=[t for r in csv.DictReader(p.summary.open()) if (t:=row(r))]
 print('mapped',len(rows),flush=True)
 (p.directory/'catalog.json').write_text(json.dumps(rows))
 rng=np.random.default_rng(92117);jobs=[]
 for mode in DOMAINS:
  samples=[x for x in rows if x['mode']==mode and eligible(x,True)]
  samples.sort(key=lambda x:(int(hashlib.sha256(x['id'].encode()).hexdigest()[:12],16)))
  print(mode,len(samples),{s:sum(split(x['kic'])==s for x in samples) for s in ['train','tune','test']},flush=True)
  for label, limit in [('train',95),('tune',22),('test',32)]:
   pool=[x for x in samples if split(x['kic'])==label]
   # Stratify by inclination and preserve remaining P/q/temperature correlations.
   order=list(rng.permutation(len(pool)));groups={}
   for j in order:
    x=pool[j];i=x['p']['inclination'];groups.setdefault(sum(i>=edge for edge in [15,45,65,75,82,86]),[]).append(x)
   chosen=[]
   while len(chosen)<limit and groups:
    for j in sorted(groups):
     if len(chosen)>=limit:break
     chosen.append(groups[j].pop())
    groups={j:v for j,v in groups.items() if v}
   for n,x in enumerate(chosen):
    q=x['p'].copy()
    if label=='train' and n%2:
     if mode=='contact':q['shape']=q['fillout_factor']=float(rng.uniform(.09,.62))
     if mode!='detached':q['mass_ratio']=float(np.clip(q['mass_ratio']*rng.uniform(.42,1.65),.14,1.5))
     if mode.startswith('semi'):q['radius_primary']=q['shape']*lobe(1/q['mass_ratio'])
     q['primary_mass']=float(rng.uniform(.85,2.4))
    jobs.append(dict(x,id=f"{mode}:{label}:{x['id']}",split=label,p=q))
    if mode=='detached' and (label!='train' or n%2==0):
     jobs.append(dict(x,id=f"sphere:{label}:{x['id']}",mode='sphere',split=label,p=q|{'distortion':False}))
    if label=='test' and n<7 and q['inclination']>=40:
     jobs.append(dict(x,id=f"{mode}:sweep:{x['id']}",split='sweep',p=q|{'inclination':q['inclination']+(-1.2 if q['inclination']>88 else 1.2)}))
 # Interleave mixed geometry jobs (do not wait for any one geometry).
 rng.shuffle(jobs)
 (p.directory/'design.json').write_text(json.dumps(jobs))
 print(len(jobs),'native jobs',flush=True)
if __name__=='__main__':main()
