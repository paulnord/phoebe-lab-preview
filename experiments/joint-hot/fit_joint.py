"""Fit one continuous hot-wide model per atmosphere to both frozen training corpora."""
import collections
import math
from joint_context import *
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.distance import cdist
import assess as wide_work
import learn as bridge
import model
from metrics import assess, reason

GRID = bridge.GRID
CORE_LENGTHS = (.9, 1.5)
RESIDUAL_LENGTHS = (None, .45, .8, 1.2)
ASSETS = ROOT/"site/experiment/hot-wide"

def cell(p):
    return f"{int(p['radius_primary']/.012)}/{int(p['radius_secondary']/.012)}"

def physical_key(r):
    p=r["parameters"]; mode=p["hot_atmosphere"]
    return [mode, *(p[k] for k in FIELDS), p["hot_loghefrac"] if mode=="tmap_sdO" else None, p.get("omega",90)]

def corpus():
    old=wide_work.work()
    for r in old:
        r.update(source="hot-wide", zone=r["star"], group="wide/"+cell(r["parameters"]))
        if r["ok"] and r["split"]=="dev":
            r["horizon"]=read(WIDE/"runs/horizon"/(r["id"]+".json"))
    new=bridge.records("train")
    for r in new: r["source"]="M31"
    approved=set(read(WIDE/"runs/freeze.json")["training_ids"])
    approved_bridge=set(read(BRIDGE/"results/candidate-lock.json")["train_ids"])
    assert approved=={r["id"] for r in old if r["ok"]} and approved_bridge=={r["id"] for r in new if r["ok"]}
    assert len(approved)==2400 and len(approved_bridge)==1200 and approved.isdisjoint(approved_bridge)
    work=sorted(old+new,key=lambda r:r["id"])
    usable=[r for r in work if r["ok"]]
    assert len({(geometry(r["parameters"]),r["parameters"]["hot_atmosphere"]) for r in usable})==len(usable)
    held_ids={r["id"] for r in rows(WIDE/"runs/manifest.jsonl") if r["split"]=="final"}
    assert not ({r["id"] for r in usable} & held_ids)
    return work,usable

def partitions(work):
    # Hold complete radius cells in the old run and complete physical pairs / sweeps in the new one.
    special={r["group"] for r in work if (r["source"]=="hot-wide" and r["split"]=="dev") or
             (r["source"]=="M31" and bool(r.get("horizon")))}
    tune={g for g in special if int(hashlib.sha256(("joint-v1/"+g).encode()).hexdigest()[:8],16)%3==0}
    return tune,special-tune

def native_depths(r):
    z=np.array(r["horizon"]["flux"],dtype=float)
    z[-1]=z[0]=(z[-1]+z[0])/2
    grid=np.array(r["phases"])[:-1]
    delta=CubicSpline(np.linspace(-.5,.5,len(z)),z,bc_type="periodic")(grid)-np.array(r["relative_flux"])[:-1]
    return np.array([max(0.,np.max(delta[np.abs((grid-k+.5)%1-.5)<.11])) for k in (0.,.5)])

def core_values(core,p):
    x,night=model.physical(p)
    values=[np.r_[1.,x]@b+np.exp(-.5*np.sum((a-x)**2,axis=1)/w**2)@alpha for a,b,alpha,w in core[p["hot_atmosphere"]]]
    c,one,two=values
    a1=max(.005,c.sum()/(1+night));a2=max(.005,c@((-1.)**np.arange(len(c)))-a1)
    h,e1,e2,_=model.terms(p,GRID)
    loss=a1*(e1@one)+a2*(e2@two)
    signed=h@c-loss
    median=np.median(signed[:-1])
    if not np.isfinite(median) or median<=0: raise ValueError("Unusable core median")
    normalized=signed/median
    # A smooth positive flux prior lets all native curves contribute to the residual.
    positive=.01*np.logaddexp(0.,normalized/.01)
    return positive,[max(0.,loss[128]/median),max(0.,loss[0]/median)]

def residual_models(core,batch,widths):
    estimates=np.array([core_values(core,r["parameters"])[0] for r in batch])
    if not np.isfinite(estimates).all(): raise ValueError("Nonfinite work prediction")
    delta=np.array([bridge.aligned(r) for r in batch])-estimates
    targets=np.fft.rfft(delta[:,:-1],axis=1).real[:,:bridge.HARMONICS+1]*(2/256)
    targets[:,0]*=.5
    points=np.array([bridge.x_for(r["parameters"]) for r in batch])
    return {w:model.fit_function(points,targets,w) for w in widths if w is not None}

def batch_model(rows,mode,length):
    batch=[r for r in rows if r["parameters"]["hot_atmosphere"]==mode]
    spec=model.build(batch,length)
    return spec,model.prepare(spec),batch

def predict(core, residual, r):
    p=r["parameters"]
    y=core_values(core,p)[0]+bridge.residual(residual,bridge.x_for(p))
    return y/np.median(y[:-1]) if np.isfinite(y).all() and min(y)>0 else None

def select_model(training,tuning):
    choices={};trials={}
    for mode in MODES:
        scores={}
        cases=[r for r in tuning if r["parameters"]["hot_atmosphere"]==mode and "flux" in r.get("horizon",{})]
        for length in CORE_LENGTHS:
            _,core,batch=batch_model(training,mode,length)
            residuals=residual_models(core,batch,RESIDUAL_LENGTHS)
            for width in RESIDUAL_LENGTHS:
                res=bridge.bake(residuals.get(width)); by=collections.defaultdict(list)
                for r in cases:
                    y=predict(core,res,r)
                    m=assess(r,y,r["horizon"])
                    value=(bridge.loss(y,bridge.aligned(r)) + .035*(m["missed"]+m["invented"]) + .02*(not m["good"])) if m else 1.
                    by[(r["source"],r["zone"])].append(value)
                scores[(length,width)] = float(np.mean([np.mean([np.mean(v) for (s,k),v in by.items() if s==source])
                                                       for source in ("hot-wide","M31")]))
        choices[mode]=min(scores,key=scores.get)
        trials[mode]={str(k):v for k,v in scores.items()}
        print(mode,"development choice",choices[mode],"on",len(cases),"native horizons",flush=True)
    return choices,trials

def fit(rows,choices):
    models={}; correction={}
    for mode,(length,width) in choices.items():
        base,core,batch=batch_model(rows,mode,length)
        models[mode]=base["models"][mode]
        correction[mode]=residual_models(core,batch,(width,))[width] if width else None
        if width: assert len(correction[mode]["x"])==len(batch)
    return models,correction

def calibration(cases,models,residuals):
    core=model.prepare(dict(models=models))
    fs={m:bridge.bake(f) for m,f in residuals.items()}
    records=[]
    for r in cases:
        if not r["ok"] or "flux" not in r.get("horizon",{}): continue
        p=r["parameters"]; mode=p["hot_atmosphere"]
        y=predict(core,fs[mode],r); m=assess(r,y,r["horizon"])
        good=bool(m and m["good"])
        records.append(dict(id=r["id"],source=r["source"],mode=mode,group=r["group"],cell=cell(p),regime=bridge.geom(p),
                     x=bridge.x_for(p).tolist(),good=good,strict=bool(good and m["rms"]<=.005 and m["depth"]<=.01 and (m["width"] or 0)<=.01),
                     estimated=core_values(core,p)[1],true_depth=native_depths(r).tolist(),metrics=m))
    return records

def depth_margins(cal):
    margins={}; diagnostic={}
    for mode in MODES:
        margins[mode]=[]
        for j in range(2):
            selected=[r for r in cal if r["mode"]==mode and .0005<r["estimated"][j]<.018]
            errors=[abs(r["estimated"][j]-r["true_depth"][j]) for r in selected]
            assert len(errors)>=5,(mode,j,len(errors))
            margin=max(.0015,float(np.quantile(errors,.95)))
            margins[mode].append(margin)
            diagnostic[mode+str(j)]=dict(cases=len(errors),margin=margin)
    return margins,diagnostic

def make_policy(work,cal):
    work_refusals=[]
    for r in work:
        if not r["ok"]:
            if not r.get("refusal_class"): r["refusal_class"]=reason(r)
            work_refusals.append(physical_key(r))
    # Retain the shipped table-specific native status records as physical vetoes and direct native evidence.
    shipped=json.loads(gzip.decompress((ASSETS/"native-support.json.gz").read_bytes()))
    groups=collections.defaultdict(list)
    for c in cal:
        groups[c["mode"]+"/"+c["regime"]].append([c["x"],c["group"],c["cell"],c["good"],c["strict"]])
    margins,margin_audit=depth_margins(cal)
    policy=dict(evidence=groups,radius=.9,threshold=.005,margin=margins,
        nativeGuard=bridge.guard_points(work),
        supported=[physical_key(r) for r in work if r["ok"]]+[x[1:] for x in shipped["supported"]],
        refused=work_refusals+[x[1:] for x in shipped["refused"]])
    return policy,margin_audit

def make_model(models,residuals,rows):
    legacy=json.loads(gzip.decompress((ASSETS/"candidate.json.gz").read_bytes()))
    prior=json.loads(gzip.decompress((BRIDGE/"results/bridge-candidate.json.gz").read_bytes()))
    bounds={k:[min(v[0],prior["limits"][k][0]),max(v[1],prior["limits"][k][1])] for k,v in legacy["limits"].items()}
    return dict(models=models,residuals=residuals,limits=bounds,tables=legacy["tables"],
                support={m:[bridge.x_for(r["parameters"]).tolist() for r in rows if r["parameters"]["hot_atmosphere"]==m] for m in MODES})

def pack(path,obj):
    payload=(json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n").encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(payload,compresslevel=6,mtime=0))
    return hashlib.sha256(payload).hexdigest()

def main():
    if (OUT/"fit-lock.json").exists(): raise RuntimeError("This joint fit is frozen. Use a new JOINT_RESULTS directory to repeat it.")
    blind=read(OUT/"blind-design-lock.json")
    assert digest(OUT/"blind-designs.json")==blind["sha256"]
    work,training=corpus()
    with gzip.GzipFile(filename=str(OUT/"training-curves.jsonl.gz"),mode="wb",mtime=0) as f:
        for r in training:
            f.write((json.dumps({k:r[k] for k in ("id","source","zone","group","split","parameters","phases","relative_flux")},separators=(",",":"))+"\n").encode())
    tune,cal=partitions(training)
    fit_rows=[r for r in training if r["group"] not in tune|cal]
    choices,trials=select_model(fit_rows,[r for r in training if r["group"] in tune])
    cvbase,cvres=fit([r for r in training if r["group"] not in cal],choices)
    cv=calibration([r for r in training if r["group"] in cal],cvbase,cvres)
    models,residuals=fit(training,choices)
    pilot_groups={d["id"] for d in read(BRIDGE/"results/pilot-designs.json") if d["kind"] not in ("starting model","centerline")}
    pilot=[dict(r,source="bridge pilot") for r in bridge.records("pilot") if r["design"] in pilot_groups]
    cv+=calibration(pilot,models,residuals)
    policy,margins=make_policy(work,cv);spec=make_model(models,residuals,training)
    out=ASSETS/"joint"
    weights_hash=pack(out/"weights.json.gz",spec);policy_hash=pack(out/"policy.json.gz",policy)
    tables=read(BRIDGE/"results/official-fingerprints.json")
    assert all(digest(Path(data["file"]))==data["sha256"]==spec["tables"][k] for k,data in tables.items())
    write(OUT/"calibration.json",cv)
    pack(OUT/"development-trials.json.gz",trials)
    write(OUT/"fit-lock.json",dict(weights=weights_hash,policy=policy_hash,
          packed_weights=digest(out/"weights.json.gz"),packed_policy=digest(out/"policy.json.gz"), choices=choices,
          thresholds=margins,folds=dict(tuning=sorted(tune),calibration=sorted(cal)),calibration_ids=[r["id"] for r in cv],
          ids=[r["id"] for r in training],counts=dict(collections.Counter(r["source"]+"/"+r["parameters"]["hot_atmosphere"] for r in training)),
          source_locks={str(p):digest(p) for p in [WIDE/"runs/freeze.json",WIDE/"runs/curves.jsonl",WIDE/"runs/manifest.jsonl",
            BRIDGE/"results/candidate-lock.json",BRIDGE/"results/native-curves.jsonl.gz",BRIDGE/"results/sealed-designs.json",
            WIDE/"dev-validation/manifest.json",HERE/"fit_joint.py",HERE/"joint_context.py",HERE/"full-corpus-protocol.json",WIDE/"src/model.py",BRIDGE/"learn.py"]},
          blind=blind["sha256"],training_corpus=digest(OUT/"training-curves.jsonl.gz"),table_sha256=spec["tables"]))
    print("Frozen",weights_hash,policy_hash,"calibrators",len(cv),"threshold margins",margins,flush=True)

if __name__=="__main__": main()
