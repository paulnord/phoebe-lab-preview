"""Independent native PHOEBE reference curves and paired slider-response tests."""
import os
for k,v in dict(PHOEBE_ENABLE_ONLINE_PASSBANDS='FALSE',PHOEBE_ENABLE_MPI='FALSE',PHOEBE_MULTIPROC_NPROCS='0',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1').items(): os.environ[k]=v
import argparse,base64,concurrent.futures as cf,gzip,itertools,json,math,sys,time
from pathlib import Path
import numpy as np
from scipy.stats import qmc

ROOT=Path(__file__).resolve().parents[2]
PHASES=np.linspace(-.5,.5,129)
# Keep circular Roche constraints for both constrained models. Detached first
# targets nearly spherical small-radius systems, not strong distortion.
DOMAINS={
 'semi_primary': dict(inclination=(50,90),mass_ratio=(.15,1.30),shape=(.18,.84),temperature_ratio=(.50,1.14),period=(.6,5),primary_mass=(1.2,3.5),primary_teff=(6300,10000)),
 'semi_secondary': dict(inclination=(50,90),mass_ratio=(.15,1.30),shape=(.18,.84),temperature_ratio=(.50,1.14),period=(.6,5),primary_mass=(1.2,3.5),primary_teff=(6300,10000)),
 'contact': dict(inclination=(40,90),mass_ratio=(.14,1.50),shape=(.05,.67),temperature_ratio=(.63,1.10),period=(.22,3)),
 'detached': dict(inclination=(65,90),mass_ratio=(.5,1.10),radius_primary=(.03,.30),radius_secondary=(.025,.28),temperature_ratio=(.70,1.10),period=(1,15),eccentricity=(0,.5),omega=(0,360)),
}
SPLITS={'train':(256,17003),'tune':(32,22111),'test':(64,43853)}
STEPS={'inclination':1.25,'mass_ratio':.025,'shape':.025,'temperature_ratio':.025,
       'period':.045,'radius_primary':.006,'radius_secondary':.006,
       'eccentricity':.015,'omega':5.}
DEFAULTS={'primary_mass':1.2,'primary_teff':6300,'eccentricity':0,'omega':90}
ENGINE=None
def lobe(q):
 a=q**(1/3);return .49*a*a/(.6*a*a+math.log1p(a))
def approximate_onset(mode,p):
 q=p['mass_ratio'];L={'primary':lobe(1/q),'secondary':lobe(q)}
 if mode.startswith('semi'):
  d=mode.split('_')[1];o='primary' if d=='secondary' else 'secondary'
  ratio=L[d]+L[o]*p['shape']
 elif mode=='contact':
  ratio=(L['primary']+L['secondary'])*(1+.15*p['shape'])
 else:
  e=p['eccentricity']; w=math.radians(p['omega'])
  ratio=(p['radius_primary']+p['radius_secondary'])*(1+abs(e*math.sin(w)))/(1-e*e)
 return math.degrees(math.acos(min(.99,ratio)))
def decoded(mode,z):
 d=DOMAINS[mode]
 r={k:float((a*(b/a)**u if k=='period' else a+(b-a)*u)) for (k,(a,b)),u in zip(d.items(),z)}
 return DEFAULTS|r
def design(mode,size):
 bounds=DOMAINS[mode];n=len(bounds);shift=list(DOMAINS).index(mode)*7919
 for split,(count,seed) in SPLITS.items():
  if size=='pilot':count={'train':128,'tune':32,'test':32}[split]
  zs=qmc.Sobol(n+1,scramble=True,seed=seed+shift).random_base2(int(math.log2(count)))
  for i,z in enumerate(zs):
   p=decoded(mode,z)
   # Interleave the fixed reference slice with the variable-scale design.
   if mode.startswith('semi') and i%2==0:
    p|={'primary_mass':1.2,'primary_teff':6300}
   if mode=='detached' and z[-1]<.72:
    top=approximate_onset(mode,p)
    p['inclination']=float(min(90,max(65,top)+(90-max(65,top))*z[0]))
   yield (f'{split}:{i}',p)
 # Edge sweeps are evaluation only and never weighted into training.
 z=qmc.Sobol(n,scramble=True,seed=67933+shift).random_base2(3)
 for i,r in enumerate(z):
  p=decoded(mode,.16+.68*r)
  if mode.startswith('semi') and i%2==0:p|={'primary_mass':1.2,'primary_teff':6300}
  if i<5: p['inclination']=float(np.clip(approximate_onset(mode,p)+[-1.3,-.4,.4,1.3,3][i],bounds['inclination'][0]+1.25,88.75))
  elif i in (5,6):p['inclination']=87.0
  if i in (5,6) and mode.startswith('semi'):p['shape']=.80
  if i in (5,6) and mode=='contact':p['shape']=.09 if i==5 else .62
  if i==7 and mode=='detached':p|={'radius_primary':.05,'radius_secondary':.043,'inclination':87.2}
  yield (f'stress:{i}:center',p)
  for k in bounds:
   if k not in STEPS:continue
   if mode=='detached' and k not in ('inclination','radius_primary','radius_secondary','temperature_ratio','eccentricity'):continue
   h=STEPS[k];a,b=bounds[k]
   for s in (-1,1):
    v=p[k]*math.exp(s*h) if k=='period' else p[k]+s*h
    if a<=v<=b:yield (f'stress:{i}:{k}:{s}',p|{k:float(v)})
def install():
 global ENGINE
 import logging
 import phoebe
 from importlib.util import spec_from_file_location,module_from_spec
 doc=json.loads((ROOT/'notebooks/PHOEBE-Lab-Fit-and-Timing.ipynb').read_text())
 import ast
 t=ast.parse(''.join(doc['cells'][3]['source']))
 p=next(ast.literal_eval(l.value) for l in t.body if isinstance(l,ast.Assign) and isinstance(l.targets[0],ast.Subscript) and ast.literal_eval(l.targets[0].slice)=='engine/native_planck.py')
 ns={};exec(gzip.decompress(base64.b85decode(p)),ns);ns['install_low_temperature_planck']()
 # Suppress only the existing known clamped-to-critical roundoff message.
 f=ns['_CriticalVolumeRoundoffFilter']()
 for logger in ('PHOEBE','PHOEBE.BACKEND','PHOEBE.BACKEND.UNIVERSE'):
  for h in logging.getLogger(logger).handlers:h.addFilter(f)
 s=spec_from_file_location('range_engine',ROOT/'site/engine/model.py')
 ENGINE=module_from_spec(s);s.loader.exec_module(ENGINE)

def native(task):
 mode,ident,p=task;start=time.monotonic()
 pars=ENGINE.DEFAULTS|dict(p)
 pars['contact']=mode=='contact';pars['semidetached']=mode.startswith('semi')
 if pars['semidetached']: pars['donor']=mode.split('_')[1]
 if pars['contact']:pars['fillout_factor']=p['shape']
 if mode=='detached':
  q=p['mass_ratio']
  if any(p[k]>.93*(1-p['eccentricity'])*lobe(t) for k,t in [('radius_primary',1/q),('radius_secondary',q)]):
   return dict(id=ident,p=p,error='preflight: not safely detached at periastron')
 for ntri in ([400,800] if mode=='detached' else [800,1500]):
  try:
   if pars['semidetached']:
    # Bootstrap native engine's bundle once; use exact (not approximate Eggleton) lobe radius.
    b=ENGINE._semi_bundles.get(pars['donor'])
    if b is None:
     with_context=pars|{'radius_primary':.17,'radius_secondary':.14}
     try:ENGINE._physical_flux(with_context,'preview',phases=PHASES[::32],ntriangles=ntri)
     except Exception:pass
     b=ENGINE._semi_bundles[pars['donor']]
    b.set_value('mass',component='primary',value=p['primary_mass'])
    b.set_value('period',component='binary',value=p['period'])
    b.set_value('q',component='binary',value=p['mass_ratio'])
    free='primary' if pars['donor']=='secondary' else 'secondary'
    sma=b.get_value('sma',component='binary',context='component')
    r=b.get_value('requiv_max',component=free,context='component')
    pars['radius_'+free]=float(p['shape']*r/sma)
    # The current released engine fixes T1; use the same initialized
    # PHOEBE bundle directly with the specified absolute temperatures.
    b.set_value('requiv',component=free,context='component',value=p['shape']*r)
    b.set_value('teff',component='primary',value=p['primary_teff'])
    b.set_value('teff',component='secondary',value=p['primary_teff']*p['temperature_ratio'])
    b.set_value('incl',component='binary',value=p['inclination'])
    b.set_value('compute_phases',dataset='observed_lc',context='dataset',value=PHASES)
    b.set_value_all('ntriangles',value=ntri)
    b.run_compute(model='ui_model',overwrite=True,progressbar=False)
    flux=np.asarray(b.get_value('fluxes',dataset='observed_lc',model='ui_model'),dtype=float)
   else:
    _,flux=ENGINE._physical_flux(pars,'preview',phases=PHASES,ntriangles=ntri,_retry_invalid=False)
   if flux.shape!=PHASES.shape or not np.all(np.isfinite(flux)&(flux>0)):raise ValueError('nonfinite/nonpositive native flux')
   flux=flux/np.median(flux)
   return dict(id=ident,p=p,ntri=ntri,flux=flux.tolist(),seconds=time.monotonic()-start)
  except Exception as exc:
   err=str(exc)[:320];ENGINE._reset_curve_bundle(pars)
 return dict(id=ident,p=p,error=err,seconds=time.monotonic()-start)
def main():
 a=argparse.ArgumentParser();a.add_argument('output',type=Path);a.add_argument('--workers',type=int,default=6)
 a.add_argument('--size',choices=('pilot','full'),default='full')
 a.add_argument('--mode',choices=DOMAINS,action='append');a.add_argument('--limit',type=int)
 args=a.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 from multiprocessing import get_context
 modes=args.mode or DOMAINS
 tasks=[];files={}
 for mode in modes:
  path=args.output/(mode+'.jsonl')
  done={json.loads(l)['id'] for l in path.read_text().splitlines()} if path.exists() else set()
  files[mode]=path.open('a',buffering=1)
  items=list(design(mode,args.size))
  # Spread all parameter modes and validation splits across the run.
  # Preserve the exact manifest regardless of completion order.
  seq=np.random.default_rng(43212).permutation(len(items))
  tasks.append([(mode,*items[i]) for i in seq if items[i][0] not in done][:args.limit])
 tasks=[x for item in itertools.zip_longest(*tasks) for x in item if x is not None]
 print(f'{len(tasks)} pending',flush=True)
 with cf.ProcessPoolExecutor(max_workers=args.workers,mp_context=get_context('fork'),initializer=install) as pool:
  pending={pool.submit(native,t):t for t in tasks}
  for i,f in enumerate(cf.as_completed(pending),1):
   mode,_,_=pending[f]; files[mode].write(json.dumps(f.result(),separators=(',',':'))+'\n')
   if i%25==0 or i==len(tasks):print(f'{i}/{len(tasks)} completed',flush=True)
if __name__=='__main__':main()
