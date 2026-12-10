"""Reproducible paired grazing references from native PHOEBE 2.5.4.

Run with a writable HOME that already contains .phoebe/atmospheres/tables/passbands.
Only the eclipse algorithm changes between the two curves. Johnson V, no irradiation.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import sys

os.environ.setdefault("PHOEBE_ENABLE_ONLINE_PASSBANDS", "FALSE")
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
from scipy.optimize import minimize_scalar, brentq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site/engine"))
from model import parameters, _physical_flux
import model

# Fixed before computing a reference. Anchors, not individual inclinations, are split.
# r1 or r2 for a lobe-filling donor is computed by PHOEBE and ignored in the UI.
DET = [
    (.084,.061,.83,.79,1.4,6200,1.1,0,90), (.13,.086,.73,.9,2.3,7000,1.4,0,90),
    (.107,.099,1.03,1.16,1.1,6100,1.02,0,90), (.172,.108,.78,.7,3.5,6600,1.17,0,90),
    (.092,.065,.87,.62,2.1,6700,1.28,.24,46), (.102,.095,.9,1.05,2.9,6600,1.3,.18,311),
    (.116,.092,.91,.83,1.8,6500,1.22,0,90), (.159,.092,.8,.76,3.1,6800,1.27,0,90),
    (.094,.078,.86,.89,2.3,6550,1.26,.21,26), (.121,.081,.81,.92,2.7,6750,1.24,.16,310),
]
SEMI = [ # donor, free radius / estimated lobe, T2/T1, q, period, T1, M1
    ("secondary",.50,.75,.50,2.10,6900,1.30), ("secondary",.67,.82,.81,1.55,6550,1.23),
    ("secondary",.48,.89,.67,2.40,7350,1.45), ("primary",.55,.78,.62,1.05,6600,1.05),
    ("primary",.66,.9,.89,1.65,6950,1.22), ("primary",.48,.83,1.02,1.35,7200,1.41),
    ("secondary",.58,.79,.65,1.80,6750,1.27), ("secondary",.54,.86,.72,2.15,7160,1.39),
    ("primary",.58,.86,.75,1.23,6900,1.15), ("primary",.46,.88,.88,1.48,7090,1.29),
]
def lobe(q):
    a=q**(1/3)
    return .49*a*a/(.6*a*a+np.log1p(a))
def design():
    for kind in ("sphere","roche"):
        for j,(r1,r2,tr,q,period,teff,m,e,w) in enumerate(DET):
            if kind=="roche" and e: continue
            yield f"{kind}-{j}", "train" if j<6 else "test", dict(
                radius_primary=r1,radius_secondary=r2,temperature_ratio=tr,mass_ratio=q,
                period=period,primary_teff=teff,primary_mass=m,eccentricity=e,omega=w,
                distortion=kind=="roche",irradiation=False)
    for j,(donor,fill,tr,q,period,teff,m) in enumerate(SEMI):
        r1,r2=lobe(1/q),lobe(q)
        if donor=="primary": r2*=fill
        else: r1*=fill
        yield f"semi-{j}", "train" if j<6 else "test", dict(
            radius_primary=r1,radius_secondary=r2,temperature_ratio=tr,mass_ratio=q,
            period=period,primary_teff=teff,primary_mass=m,semidetached=True,donor=donor,
            distortion=True,irradiation=False)
# Stage two adds calibration systems and a second, untouched confirmation set.
DET2 = [
    (.112,.090,.93,.80,1.80,6510,1.21), (.146,.077,.84,.84,2.95,6620,1.25),
    (.103,.098,.93,.92,1.54,6400,1.19), (.142,.088,.84,.81,2.91,6740,1.23),
    (.119,.092,.93,.82,1.84,6520,1.25), (.166,.100,.80,.73,3.20,6730,1.26),
]
SEMI2 = [
    ("secondary",.56,.83,.66,1.94,6950,1.34), ("secondary",.60,.81,.59,1.75,6790,1.24),
    ("primary",.56,.85,.77,1.27,6970,1.22), ("primary",.52,.86,.91,1.43,7080,1.29),
    ("secondary",.57,.82,.63,1.80,6800,1.28), ("secondary",.55,.87,.71,2.10,7170,1.38),
    ("secondary",.54,.83,.66,1.98,6925,1.32), ("primary",.54,.85,.78,1.25,6895,1.18),
    ("primary",.51,.89,.91,1.45,7110,1.30), ("primary",.56,.85,.74,1.25,6910,1.14),
]
def design2():
    for kind in ("sphere","roche"):
        for j,(r1,r2,tr,q,period,teff,m) in enumerate(DET2):
            yield f"confirm-{kind}-{j}", "refine" if j<3 else "confirm", dict(
                radius_primary=r1,radius_secondary=r2,temperature_ratio=tr,mass_ratio=q,
                period=period,primary_teff=teff,primary_mass=m,eccentricity=0,omega=90,
                distortion=kind=="roche",irradiation=False)
    for j,(donor,fill,tr,q,period,teff,m) in enumerate(SEMI2):
        r1,r2=lobe(1/q),lobe(q)
        if donor=="primary": r2*=fill
        else: r1*=fill
        yield f"confirm-semi-{j}", "refine" if j<4 else "confirm", dict(
            radius_primary=r1,radius_secondary=r2,temperature_ratio=tr,mass_ratio=q,
            period=period,primary_teff=teff,primary_mass=m,semidetached=True,donor=donor,
            distortion=True,irradiation=False)
def make_orbit(p):
    e,w=p["eccentricity"],math.radians(p["omega"])
    def mean(lon):
        nu=lon-w
        E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2))
        return E-e*math.sin(E)
    m0=mean(math.pi/2)
    def sep(phase,i):
        M=m0+2*math.pi*np.asarray(phase);E=M.copy()
        for _ in range(8): E-=(E-e*np.sin(E)-M)/(1-e*np.cos(E))
        x,y=np.cos(E)-e,math.sqrt(1-e*e)*np.sin(E)
        return np.hypot(x*math.cos(w)-y*math.sin(w),(x*math.sin(w)+y*math.cos(w))*math.cos(math.radians(i)))
    phase2=(mean(3*math.pi/2)-m0)/(2*math.pi)
    phase2%=1
    return sep, (0.,phase2)
def tasks(study):
    for anchor,split,raw in (design() if study=="pilot" else design2()):
        radius=raw["radius_primary"]+raw["radius_secondary"]
        raw=raw.copy()
        if raw.get("semidetached"): raw["radius_"+raw["donor"]]=.20
        p=parameters(raw); sep,centers=make_orbit(p)
        def closest(i,center):
            return minimize_scalar(lambda t:sep(t,i),bounds=(center-.075,center+.075),method="bounded").fun
        for ref,center in enumerate(centers if p["eccentricity"] else centers[:1]):
            levels=(-.058,-.026,.005,.036,.071) if split in ("refine","confirm") else (-.055,-.022,.004,.03,.065) if split=="train" else (-.051,-.024,.002,.026,.061)
            for j,overlap in enumerate(levels):
                # Separation is monotone with inclination in each conjunction window.
                i=brentq(lambda i: closest(i,center)-radius*(1-overlap),30,90)
                yield dict(id=f"{anchor}-{ref}-{j}",anchor=anchor,split=split,
                           nominal_overlap=overlap,ref=ref,p=dict(p,inclination=i))
def worker(row):
    try:
        p=row["p"]; sep,centers=make_orbit(p)
        wrap=lambda x:(x+.5)%1-.5
        global_grid=np.linspace(-.5,.5,49)
        n=21 if row["split"] in ("train","refine") else 45
        width=.048 if p["eccentricity"] else .044
        local=[wrap(c+d) for c in centers for d in np.linspace(-width,width,n)]
        phases=np.array(sorted(set(np.round(np.r_[global_grid,local],12))))
        triangles=900 if row["split"] in ("train","refine") else 1500
        _, flux=_physical_flux(p,"refined",phases=phases,ntriangles=triangles,_retry_invalid=False)
        b=model._semi_bundles[p["donor"]] if p["semidetached"] else model._bundle
        try:
            b.set_value("eclipse_method",context="compute",value="only_horizon")
            b.run_compute(model="ui_horizon",overwrite=True,progressbar=False)
            baseline=np.asarray(b.get_value("fluxes",dataset="observed_lc",model="ui_horizon"))
        finally:
            b.set_value("eclipse_method",context="compute",value="native")
        if not np.all(np.isfinite(baseline) & (baseline>0)):
            raise ValueError("Invalid horizon baseline")
        norm=np.median(baseline[np.searchsorted(phases,np.round(global_grid,12))])
        return dict(row,phases=phases.tolist(),flux=(flux/norm).tolist(),horizon=(baseline/norm).tolist())
    except Exception as exc:
        model._reset_curve_bundle(row["p"])
        return dict(row,error=str(exc)[:400])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--modes",choices=("all","circular"),default="circular")
    p.add_argument("--study",choices=("pilot","confirmation"),default="pilot")
    a=p.parse_args()
    rows=[r for r in tasks(a.study) if a.modes=="all" or not r["p"]["eccentricity"]]
    if a.smoke: rows=[rows[k] for k in (0,4,40,89) if k<len(rows)]
    with a.output.open("w") as f, mp.Pool(a.workers) as pool:
        for r in pool.imap_unordered(worker,rows,chunksize=1):
            print(json.dumps(r,separators=(",",":")),file=f,flush=True)
            print(r["id"],r.get("error","ok")[:100],flush=True)
if __name__=="__main__":main()
