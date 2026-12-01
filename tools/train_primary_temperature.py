"""Build Johnson V preview tracks along absolute T1 and inclination.

Train on native PHOEBE curves with the remaining physical parameters fixed.
Independently score between-grid points against higher-resolution native meshes.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.environ.update(PHOEBE_ENABLE_PLOTTING="FALSE", PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE",
                  PHOEBE_ENABLE_MPI="FALSE", PHOEBE_MULTIPROC_NPROCS="0",
                  OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(ROOT / "site/engine"))

GRID = np.linspace(-.5, .5, 129)
TEMPS = [4500, 5200, 6300, 7600, 9500, 12000, 16000, 20000, 25000]
HOLDOUTS = [4800, 5750, 7000, 8400, 11000, 13750, 18000, 22500]

def presets():
    from model import DEFAULTS
    def example(name):
        d = json.loads((ROOT / f"site/examples/{name}.json").read_text())
        return d.get("starting_parameters", d.get("truth"))
    kic = example("kepler-4544587-time")
    return {key: {**DEFAULTS, **changes} for key,changes in {
        "Original detached": {},
        "KIC 4544587": kic,
        "KIC 4544587 (folded)": example("kepler-4544587"),
        "KIC 4544587 (tuned)": {**kic, "eccentricity": .268, "mass_ratio": .84,
            "temperature_ratio": .935, "primary_mass": 1.89, "distortion": True, "irradiation": True},
        "Primary-donor semi-detached": dict(semidetached=True, donor="primary", radius_secondary=.195),
        "Secondary-donor semi-detached": dict(semidetached=True, donor="secondary", radius_primary=.222),
        "SZ Her": dict(semidetached=True, donor="secondary", inclination=87.566, radius_primary=.318,
                       temperature_ratio=4881/7262, mass_ratio=.4715, period=.8180837),
        "V1128 Tau": dict(contact=True, inclination=86., fillout_factor=.134,
                          temperature_ratio=6400/6200, mass_ratio=.534, period=.305371),
        "V2612 Oph": example("observed-v2612-oph"),
    }.items()}

def fit_one(job):
    from model import _raw_model
    label,p,t,i,ref=job
    try:
        _,curve=_raw_model({**p,"primary_teff":t,"inclination":i},
                           "refined" if ref else "preview", phases=GRID, ntriangles=1500 if ref else 800)
        return label,t,i,ref,curve,None
    except Exception as e:
        return label,t,i,ref,None,str(e)[:200]

def span(x, axis):
    j=int(np.clip(np.searchsorted(axis, x)-1,0,len(axis)-2))
    return j, (x-axis[j])/(axis[j+1]-axis[j])

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--cache",type=Path)
    args=cli.parse_args()
    tracks=presets()
    axes={key:[p["inclination"]-2,p["inclination"], min(90,p["inclination"]+2)] for key,p in tracks.items()}
    jobs=[(label,p,t,i,ref)
          for label,p in tracks.items()
          for ref,ts in [(False,TEMPS),(True,HOLDOUTS)]
          for k,t in enumerate(ts)
          for i in ([(axes[label][k%2]+axes[label][k%2+1])/2] if ref else axes[label])]
    if args.cache and args.cache.exists():
        import pickle
        with args.cache.open("rb") as f: results=pickle.load(f)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            results=[]
            for j,item in enumerate(pool.map(fit_one,jobs),1):
                results.append(item)
                if item[-1]: print("invalid",*item[:4],item[-1],flush=True)
                if j%12==0: print(j,"/",len(jobs),flush=True)
        if args.cache:
            import pickle
            with args.cache.open("wb") as f: pickle.dump(results,f)
    out=[]
    stored={(key,t,i,ref):y for key,t,i,ref,y,_ in results}
    for label,p in tracks.items():
        inclinations=axes[label]
        # Keep only a *contiguous* validated temperature interval containing 6300 K.
        by_temp={t:[stored[label,t,i,False] for i in inclinations] for t in TEMPS}
        valid=[all(y is not None for y in by_temp[t]) for t in TEMPS]
        lo=hi=TEMPS.index(6300)
        if not valid[lo]: continue
        while lo>0 and valid[lo-1]: lo-=1
        while hi<len(TEMPS)-1 and valid[hi+1]: hi+=1
        ts=TEMPS[lo:hi+1]
        train=np.array([by_temp[t] for t in ts])
        def predict(t,i):
            # Interpolate in log T to resolve the temperature response at the cool end.
            j,ft=span(np.log(t),np.log(ts))
            k,fi=span(i,inclinations)
            both=(1-ft)*train[j]+ft*train[j+1]
            pred=(1-fi)*both[k]+fi*both[k+1]
            return pred/np.median(pred)
        stats=[]
        for key,t,i,ref,y,_ in results:
            if key!=label or not ref or not ts[0]<t<ts[-1]: continue
            delta=predict(t,i)-y if y is not None else np.full(len(GRID),np.inf)
            stats.append((t,float(np.sqrt(np.mean(delta**2))),float(np.max(np.abs(delta)))))
        print(label,ts,stats,flush=True)
        if len(ts)<4 or len(stats)!=len(ts)-1 or any(r>.012 or peak>.035 for _,r,peak in stats):
            print("Rejected",label,flush=True)
            continue
        # Store normalized flux as fixed-point unsigned 16-bit, 2e-5 flux per step.
        import base64
        quantized=np.rint(train*50000)
        if (quantized>65535).any() or (quantized<1).any(): raise ValueError("flux out of encoding range")
        out.append(dict(name=label,fixed={k:v for k,v in p.items() if k not in ("epoch","primary_teff","inclination")},
                        temperatures=ts,inclinations=inclinations,curves=base64.b64encode(quantized.astype("<u2").tobytes()).decode(),
                        validation=[dict(temperature=t,rms=round(r,7),peak=round(peak,7)) for t,r,peak in stats]))
    (ROOT/"site/experiment/primary-temperature-model.json").write_text(json.dumps(
        dict(phoebe="2.5.4",passband="Johnson:V",phases=len(GRID),tracks=out),separators=(",",":"))+"\n")

if __name__=="__main__":
    main()
