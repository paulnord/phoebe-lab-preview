"""Generate and validate the bounded KIC 4544587 tides+heating preview."""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.environ.update(PHOEBE_ENABLE_PLOTTING="FALSE", PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE",
                  PHOEBE_MULTIPROC_NPROCS="0", PHOEBE_ENABLE_MPI="FALSE",
                  OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(ROOT / "site/engine"))

CENTER = dict(inclination=87.9, radius_primary=.168, radius_secondary=.146,
              eccentricity=.268, omega=329, temperature_ratio=.935,
              mass_ratio=.84, period=2.1890973, primary_mass=1.89, primary_teff=6300)
STEPS = dict(inclination=1.5, radius_primary=.012, radius_secondary=.012,
             eccentricity=.015, omega=5, temperature_ratio=.035,
             mass_ratio=.10, period=.16, primary_mass=.25, primary_teff=300)
PHASES = np.linspace(-.5,.5,257)
TEST_PHASES = np.linspace(-.5,.5,129)
RADIUS_KEYS = ("radius_primary", "radius_secondary", "inclination", "eccentricity", "omega")
MODES = [(True, True)]


def native(task):
    from model import DEFAULTS, _raw_model
    mode, point, tri, phases = task
    p = {**DEFAULTS, **{k: CENTER[k]+STEPS[k]*x for k,x in zip(CENTER, point)},
         "distortion": mode[0], "irradiation": mode[1]}
    return _raw_model(p,"refined",phases=phases,ntriangles=tri)[1]


def secondary_phase(p):
    e=p["eccentricity"]
    w=np.deg2rad(p["omega"])
    def mean(v):
        E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2))
        return E-e*np.sin(E)
    return ((mean(1.5*np.pi-w)-mean(.5*np.pi-w))/(2*np.pi)+.5)%1-.5


def parameters(point):
    return {k:CENTER[k]+STEPS[k]*x for k,x in zip(CENTER,point)}


def preview(x, curves, secs, phases):
    sec=secondary_phase(parameters(x))
    distance=np.abs((phases-sec+.5)%1-.5)
    weight=np.clip((.20-distance)/.125,0,1)
    def aligned(index):
        phi=(phases+weight*(secs[index]-sec)+.5)%1-.5
        return np.interp(phi,PHASES,curves[index])
    base=aligned(0)
    pred=base.copy()
    for i,v in enumerate(x):
        if v:
            k=1+i+(len(x) if v>0 else 0)
            pred+=abs(v)*(aligned(k)-base)
    return pred/np.median(pred)


def main():
    # Interpolate the two sides of each axis through the native center.
    # Limit simultaneous motion: multiaxis cross terms are not fitted.
    n=len(CENTER)
    rng=np.random.default_rng(4544587)
    axes=np.eye(n)
    train=np.concatenate(([np.zeros(n)],-axes,axes))
    singles=np.concatenate((-.63*axes,.63*axes))
    pairs=[]
    for _ in range(32):
        x=np.zeros(n)
        idx=rng.choice(n,2,replace=False)
        x[idx]=rng.choice((-1,1),2)*rng.uniform(.25,.85,2)
        if np.sum(abs(x))>1.35:x*=1.35/np.sum(abs(x))
        pairs.append(x)
    stress=[]
    for sign in (-1,1):
        for key, other in zip(RADIUS_KEYS, RADIUS_KEYS[1:]+RADIUS_KEYS[:1]):
            x=np.zeros(n)
            x[list(CENTER).index(key)]=sign*.70
            x[list(CENTER).index(other)]=-sign*.65
            stress.append(x)
    test=np.concatenate((singles,pairs,stress))
    mode=MODES[0]
    with ProcessPoolExecutor(max_workers=int(os.environ.get("KIC_TRAIN_WORKERS","8"))) as pool:
        def batch(points,tri,phases):
            out=[]
            for i,y in enumerate(pool.map(native,((mode,x,tri,phases) for x in points))):
                out.append(y)
                if i%5==0:print(f"{len(out)}/{len(points)} at {tri} triangles",flush=True)
            return np.array(out)
        y=batch(train,800,PHASES)
        z=batch(test,1500,TEST_PHASES)
    if os.environ.get("KIC_TRAIN_CACHE"):
        np.savez(os.environ["KIC_TRAIN_CACHE"], y=y, z=z, train=train, test=test)
    secs=[secondary_phase(parameters(x)) for x in train]
    pred=np.array([preview(x,y,secs,TEST_PHASES) for x in test])
    rms=np.sqrt(np.mean((pred-z)**2,axis=1))
    peak=np.max(np.abs(pred-z),axis=1)
    print("RMS",rms.mean(),rms.max(),"peak",peak.max(), "worst",test[np.argmax(peak)],flush=True)
    out=dict(system="KIC 4544587", phoebe="2.5.4",passband="Johnson:V",center=CENTER,steps=STEPS,
             maxL1=1.35,phases=PHASES.tolist(),curves=y.round(7).tolist(),
             secondaryPhases=secs,validation=dict(count=len(test),training_mesh=800,
                                                     reference_mesh=1500,rms=float(rms.mean()),
                                                     worst_rms=float(rms.max()),peak=float(peak.max())))
    if rms.max()>.003 or peak.max()>.022:
        raise RuntimeError("Holdouts exceeded the local-model error budget")
    (ROOT/"site/experiment/kic-surface-model.json").write_text(json.dumps(out,separators=(",",":"))+"\n")


if __name__=="__main__":
    main()
