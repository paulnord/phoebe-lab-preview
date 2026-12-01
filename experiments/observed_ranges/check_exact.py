"""Scientific integration check through the patched native notebook kernel."""
import argparse,ast,base64,gzip,json,math,tempfile,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
doc=json.loads((ROOT/'notebooks/PHOEBE-Lab-Fit-and-Timing.ipynb').read_text())
ctx=types.ModuleType('range_native_bridge')
exec(''.join(doc['cells'][2]['source']),ctx.__dict__)
# The wide contact notebook already carries the reviewed Planck module.
stage=Path(tempfile.mkdtemp(prefix='phoebe-range-exact-'))
(stage/'engine').mkdir()
(stage/'engine/model.py').write_bytes((ROOT/'site/engine/model.py').read_bytes())
t=ast.parse(''.join(doc['cells'][3]['source']))
encoded=next(ast.literal_eval(l.value) for l in t.body if isinstance(l,ast.Assign) and isinstance(l.targets[0],ast.Subscript) and ast.literal_eval(l.targets[0].slice)=='engine/native_planck.py')
(stage/'engine/native_planck.py').write_bytes(gzip.decompress(base64.b85decode(encoded)))
kernel=ctx.NativeKernel(stage)
p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=1); a=p.parse_args()
params=kernel.model.DEFAULTS
D={'x_kind':'phase','y_kind':'flux','x':[i/32-.5 for i in range(33)],'y':[1.]*33}
cases=[
 ('SZ Her secondary donor (existing starting state)',dict(semidetached=True,donor='secondary',period=.8180837,inclination=87.566,mass_ratio=.4715,temperature_ratio=4881/7262,radius_primary=.318)),
 ('RZ Cas secondary donor (catalog scale; orbital only)',dict(semidetached=True,donor='secondary',period=1.1952592,inclination=83.1,mass_ratio=.77/2.28,primary_mass=2.28,primary_teff=8600,temperature_ratio=4480/8600,radius_primary=1.62/6.869)),
 ('V388 Cyg primary donor (catalog-like scale, near-lobe)',dict(semidetached=True,donor='primary',period=.85904,inclination=80.247,mass_ratio=.3653,primary_mass=2.5,primary_teff=8750,temperature_ratio=5543/8750,radius_secondary=.275)),
 ('Detached smaller radii',dict(period=6.11,inclination=88.6,radius_primary=.07,radius_secondary=.05,mass_ratio=.65,eccentricity=.08,omega=150)),
 ('Contact lower ratio and deeper fill',dict(contact=True,period=.35,inclination=80.,mass_ratio=.18,temperature_ratio=.98,fillout_factor=.59)),
 ('Detached default once',{}),
 ('Detached edited primary temperature and mass',dict(primary_mass=2.28,primary_teff=8600.)),
 ('Detached default again',{}),
]
failures=[];answers={}
try:
 for name,q in cases:
  data=dict(parameters=params|q,dataset=D,quality='preview',plot_phases=129,workers=min(a.workers,kernel.supported_workers))
  try:
   result=[r['result'] for r in kernel.stream(name,'compute',data) if r['type']=='result'][-1]
   f=result['model'];assert len(f)==129 and all(math.isfinite(v) and v>0 for v in f)
   for k in ['primary_mass','primary_teff']:assert result['parameters'][k]==data['parameters'][k]
   answers[name]=f
   print('PASS',name, 'range', round(min(f),5), round(max(f),5),flush=True)
  except Exception as e:
   print('FAIL',name,repr(e),flush=True);failures.append(name)
 assert answers['Detached default once']==answers['Detached default again']
 assert answers['Detached default once']!=answers['Detached edited primary temperature and mass']
finally:kernel.close()
if failures: raise SystemExit(str(failures))
