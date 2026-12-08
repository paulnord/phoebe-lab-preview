"""Geometry-first synthetic Johnson V reference batch; CPython 3.11+."""
import argparse, concurrent.futures as futures, multiprocessing, hashlib, json, math, os, random, sys, time, urllib.request
from pathlib import Path
os.environ.update(OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
BASE=Path(__file__).resolve().parent
TABLES={
 "Bolometric:900-40000":("bolometric.fits","f26d83cffda340f3f3daeb482c0689cb4380b19abd94ac58bfda1ab1134e906e"),
 "Johnson:V":("johnson_v.fits","90df54d131cd770628a6d06d7ec9c2c9206bd2b41449820f0d713610bdf0f469")}
def sha(path):
 with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def roc(q):
 x=q**(1/3)
 return .49*x*x/(.6*x*x+math.log1p(x))
def plan():
 anchors={}
 for line in (BASE/"geometry_screen.jsonl").read_text().splitlines():
  r=json.loads(line)
  if r["case"]=="atlas_anchor" and r["ok"]: anchors[r["name"]]=r["p"]
 r=json.loads((BASE/"hen211_blackbody_screen.json").read_text()); assert r["ok"]
 anchors[r["name"]]=r["p"]
 rows=[]
 bounds={"no_eclipse":(1.045,1.265),"onset":(.945,1.04),"partial":(.66,.94),"deep":(.03,.65)}
 splits={"train":[("no_eclipse",7),("onset",15),("partial",8),("deep",10)],
         "holdout":[("no_eclipse",2),("onset",4),("partial",2),("deep",2)]}
 for star,anchor in sorted(anchors.items()):
  for k,(split,g) in enumerate(splits.items()):
   rng=random.Random(f"20261208-v1:{star}:{split}")
   for regime,n in g:
    for j in range(n):
     for _ in range(1000):
      p=dict(anchor)
      d1=rng.uniform(.82,1.18)
      d2=rng.uniform(.86,1.12)
      # Reserve both altered radius corners for out-of-sample, not IID repeats.
      corner=(d1<.94 and d2<.98) or (d1>1.06 and d2>1.02)
      if corner != bool(k): continue
      p["radius_primary"]*=d1; p["radius_secondary"]*=d2
      p["mass_ratio"]*=rng.uniform(.88,1.12)
      p["primary_mass"]*=rng.uniform(.90,1.10)
      p["period"]*=rng.uniform(.92,1.08)
      p["primary_teff"]*=rng.uniform(.95,1.05)
      p["primary_teff"]=min(140000,p["primary_teff"])
      t2=max(3550,anchor["primary_teff"]*anchor["temperature_ratio"]*rng.uniform(.95,1.05))
      p["temperature_ratio"]=t2/p["primary_teff"]
      p["hot_efficiency"]=min(1,max(.35,anchor["hot_efficiency"]+rng.uniform(-.20,.04)))
      q=p["mass_ratio"]; a,b=p["radius_primary"],p["radius_secondary"]
      if not (.18<=q<=1.15 and .30<=p["primary_mass"]<=.75 and .14<=p["period"]<=.65 and .03<=a<=.32 and .15<=b<=.33): continue
      if a>=.985*roc(1/q) or b>=.985*roc(q): continue
      f0,f1=bounds[regime]
      if regime=="deep" and j%2:
       # Add samples near the approximate start of full coverage when possible.
       center=abs(a-b)/(a+b); f0,f1=max(.015,center-.06),min(.94,center+.06)
      x=f0+(f1-f0)*(j+rng.random())/n if regime!="deep" or not j%2 else rng.uniform(f0,f1)
      c=x*(a+b)
      if c>math.cos(math.radians(50)):continue
      p["inclination"]=math.degrees(math.acos(c))
      rows.append(dict(id=f"{star}-{split}-{regime}-{j:02}",star=star,split=split,regime=regime,impact_seed=x,parameters=p,ntriangles=3500 if split=="holdout" else 1500,phase_count=513 if split=="holdout" else 257,passband="Johnson:V",purpose="synthetic geometry test; not a photometric refit"))
      break
     else: raise ValueError(f"could not draw physical proposal: {star} {split} {regime} {j}")
 return rows
def preflight(tables,download):
 tables.mkdir(parents=True,exist_ok=True)
 for name,(fn,digest) in TABLES.items():
  p=tables/fn
  if not p.exists() and download:
   tmp=p.with_suffix(".part")
   url=f"https://tables.phoebe-project.org/pbs/{name}/all?phoebe_version=2.5.4&gzipped=False"
   with urllib.request.urlopen(url,timeout=90) as src,tmp.open("wb") as dst:
    while data:=src.read(1048576): dst.write(data)
   if sha(tmp)!=digest: raise ValueError(f"{name} download hash changed; stop and record the new fingerprint")
   tmp.replace(p)
  if not p.exists() or sha(p)!=digest: raise ValueError(f"missing or mismatched {p}; use matching files, or --download-tables if absent")
 os.environ.update(PHOEBE_PBDIR=str(tables.resolve()),PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE",PHOEBE_ENABLE_PLOTTING="FALSE")
def worker_init():
 global engine,np
 import phoebe
 import numpy as np
 import native_model as engine
 if phoebe.__version__!="2.5.4": raise RuntimeError(f"Expected PHOEBE 2.5.4, found {phoebe.__version__}")
 phoebe.multiprocessing_off()
 actual=phoebe.list_installed_passbands(full_dict=True)
 for name,(fn,_) in TABLES.items():
  if Path(actual[name]["fname"]).resolve()!=(Path(os.environ["PHOEBE_PBDIR"])/fn).resolve():
   raise RuntimeError(f"Wrong passband file actually in use: {name}")
def simulate(row):
 t=time.perf_counter()
 try:
  phase=np.linspace(-.5,.5,row["phase_count"])
  p={**engine.DEFAULTS,**row["parameters"]}
  x,f=engine._hot_primary_flux(p,"refined",phases=phase,ntriangles=row["ntriangles"])
  f=f/np.median(f[:-1])
  if not np.all(np.isfinite(f)) or not np.all(f>0): raise ValueError("nonpositive/nonfinite flux")
  return dict(**row,ok=True,phases=x.tolist(),relative_flux=f.tolist(),seconds=time.perf_counter()-t)
 except Exception as e:
  return dict(**row,ok=False,error=str(e),seconds=time.perf_counter()-t)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument("--stage",choices=("plan","smoke","batch"),default="plan")
 ap.add_argument("--tables",type=Path,default=BASE/"tables")
 ap.add_argument("--download-tables",action="store_true")
 ap.add_argument("--workers",type=int,default=2)
 ap.add_argument("--out",type=Path,default=BASE/"runs")
 cfg=ap.parse_args()
 if not 1<=cfg.workers<=32: ap.error("--workers must be 1–32")
 rows=plan(); assert len(rows)==250 and len({r["id"] for r in rows})==250
 cfg.out.mkdir(parents=True,exist_ok=True)
 manifest=cfg.out/"manifest.json"
 data={"phoebe":"2.5.4","native_model_sha256":sha(BASE/"native_model.py"),
       "table_sha256":{name:h for name,(_,h) in TABLES.items()},"cases":rows}
 if manifest.exists() and json.loads(manifest.read_text())!=data: raise ValueError("manifest differs; choose a new --out directory")
 manifest.write_text(json.dumps(data,indent=2)+"\n")
 print(f"Plan: {len(rows)} rows, {sum(r['split']=='holdout' for r in rows)} held out; {manifest}",flush=True)
 if cfg.stage=="plan":return
 preflight(cfg.tables,cfg.download_tables)
 cache=cfg.out.resolve()/"cache"; cache.mkdir(exist_ok=True)
 os.environ.setdefault("XDG_CACHE_HOME",str(cache)); os.environ.setdefault("MPLCONFIGDIR",str(cache))
 worker_init()
 if cfg.stage=="smoke": rows=[r for r in rows if r["regime"]=="onset" and r["id"].endswith("-01")]
 out=cfg.out/"curves.jsonl"
 seen={}
 if out.exists():
  for l in out.read_text().splitlines():
   r=json.loads(l); seen[r["id"]]=r["ok"]
 todo=[r for r in rows if r["id"] not in seen]
 with out.open("a",buffering=1) as f, futures.ProcessPoolExecutor(max_workers=cfg.workers,mp_context=multiprocessing.get_context("fork")) as pool:
  for r in pool.map(simulate,todo):
   f.write(json.dumps(r,separators=(",",":"))+"\n")
   seen[r["id"]]=r["ok"]
   print(r["id"], "PASS" if r["ok"] else "REFUSED",f"{r['seconds']:.2f}s",flush=True)
 n=sum(seen[r["id"]] for r in rows)
 print(f"{n}/{len(rows)} native curves passed; failures retained in {out}",flush=True)
 if n!=len(rows): sys.exit(2)
if __name__=="__main__":main()
