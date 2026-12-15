"""Score actual predictions. Produce curve-level flags, coverage, common-cohort comparisons, and uncertainty."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import argparse
from common import *
from metrics import EVENTS, compare_events, morphology
from regress import prediction

METHODS=("classic","corrected","direct")
ERROR_KEYS=[e+"_"+k for e in EVENTS for k in ("flag","depth_abs","width_abs","timing_abs")]


def evaluate(job):
    data,models,group,split=job
    out=[]
    with np.load(data/split/(group+".npz"),allow_pickle=False) as z:
        ids,areas,blocks=z["ids"],z["region"],z["neighborhood"]
        x,prior,cv,truth=z["x"],z["prior"],z["classic"],z["y"]
        seconds,tiers,reasons,routes=z["secondary"],z["tier"],z["reason"],z["route"]
        cache={}
        for b,band in enumerate(z["band"].tolist()):
            with np.load(models/model_name(group,band),allow_pickle=False) as spec:
                preds={m:prediction(spec,x,prior,cv,m) for m in METHODS if b or m!="corrected"}
            for i,ref in enumerate(truth[:,b]):
                native=morphology(ref,seconds[i])
                for method,preds_batch in preds.items():
                    y=preds_batch[i]
                    ok=np.isfinite(y).all() and (y>0).all()
                    reason="" if ok else str(reasons[i]) if method!="direct" and reasons[i] else "invalid model flux"
                    row=dict(id=str(ids[i]),neighborhood=str(blocks[i]),region=str(areas[i]),family=group,
                             band=band,method=method,returned=int(ok),reason=reason,classic_tier=str(tiers[i]),
                             classic_route=str(routes[i]),rms="",native_primary=int(native[0][1] is not None),
                             native_secondary=int(native[1][1] is not None))
                    if ok:
                        row["rms"]=float(np.sqrt(np.mean((y-ref)**2)))
                        if method=="classic":
                            if i not in cache:
                                cache[i]=morphology(y,seconds[i])
                            events=cache[i]
                        else:
                            events=morphology(y,seconds[i])
                        row.update(compare_events(native,events))
                    else:
                        row.update(dict.fromkeys(ERROR_KEYS,""))
                    out.append(row)
    return out


def summarize(rows,common):
    accepted=[r for r in rows if r["returned"] and (common is None or r["id"] in common)]
    rms=np.asarray([r["rms"] for r in accepted])
    ans=dict(eligible=len(rows),returned=sum(r["returned"] for r in rows),scored=len(accepted),
             flux_rms=float(np.sqrt(np.mean(rms*rms))) if len(rms) else "",
             p95_system_rms=float(np.quantile(rms,.95)) if len(rms) else "")
    for e in EVENTS:
        for flag in ("matched","missed","invented","absent"):
            ans[e+"_"+flag]=sum(r[e+"_flag"]==flag for r in accepted)
        for k in ("depth","width","timing"):
            values=[r[e+"_"+k+"_abs"] for r in accepted if r[e+"_"+k+"_abs"]!=""]
            ans[e+"_"+k+"_mae"]=float(np.mean(values)) if values else ""
    return ans


def gains(matched):
    """Bootstrap physical neighborhoods, preserving paired errors and their group sizes."""
    by=defaultdict(list)
    for a,b,c in matched:
        by[a["neighborhood"]].append([a["rms"]**2,b["rms"]**2,c["rms"]**2])
    keys=["classic_gain","direct_gain","classic_gain_lo","classic_gain_hi","direct_gain_lo","direct_gain_hi"]
    if not by:
        return dict.fromkeys(keys,"")|dict(neighborhoods=0)
    groups=np.array([[len(v),*np.sum(v,axis=0)] for _,v in sorted(by.items())])
    def compute(s):
        rms=np.sqrt(s[...,1:]/s[...,:1])
        return np.stack((rms[...,0]-rms[...,1],rms[...,2]-rms[...,1]),axis=-1)
    dif=compute(groups.sum(axis=0))
    rng=np.random.default_rng(20261215)
    samples=groups[rng.integers(len(groups),size=(1000,len(groups)))].sum(axis=1)
    ci=np.quantile(compute(samples),[.025,.975],axis=0)
    return dict(zip(keys,[*dif,ci[0,0],ci[1,0],ci[0,1],ci[1,1]],strict=True))|dict(neighborhoods=len(groups))


def summarize_all(rows):
    cells=defaultdict(lambda:defaultdict(list))
    for r in rows:
        cells[(r["band"],r["region"],r["family"])][r["method"]].append(r)
        cells[(r["band"],"all","all")][r["method"]].append(r)
    metrics,comparisons=[],[]
    for (band,region,group),methods in sorted(cells.items()):
        key=dict(band=band,region=region,family=group)
        maps={m:{r["id"]:r for r in v if r["returned"]} for m,v in methods.items()}
        common=set.intersection(*(set(v) for v in maps.values()))
        for method,block in methods.items():
            for cohort,mask in (("available",None),("common",common)):
                metrics.append(key|dict(method=method,cohort=cohort)|summarize(block,mask))
        if band == "Johnson:V":
            continue
        matched=[tuple(maps[m][i] for m in METHODS) for i in sorted(common)]
        ci=gains(matched)
        n=len(matched)
        def changes(m):
            return sum(r[m][e+"_flag"] in ("missed","invented") for r in matched for e in EVENTS)
        delta=changes(1)-changes(0)
        delta_direct=changes(1)-changes(2)
        # Decision thresholds apply to validation only. Test is a descriptive comparison.
        if n<20 or ci["neighborhoods"]<5:
            verdict="insufficient paired coverage"
        elif ci["classic_gain_lo"]<=0 or ci["direct_gain_lo"]<=0:
            verdict="no demonstrated gain over both controls"
        elif max(delta,delta_direct)>max(2, .02*2*n):
            verdict="excess eclipse disagreements"
        else:
            verdict="earned on validation"
        comparisons.append(key|dict(eligible=len(methods["classic"]),common=n)|ci|
                           dict(extra_event_errors_vs_classic=delta,extra_event_errors_vs_direct=delta_direct,
                                validation_decision=verdict))
    return metrics,comparisons


def score_all(data,models,split,out):
    if split=="test":
        from lock import verify
        verify()
    with ProcessPoolExecutor(max_workers=6) as pool:
        pieces=pool.map(evaluate,[(data,models,g,split) for g in GROUPS])
        rows=[r for piece in pieces for r in piece]
    metrics,comp=summarize_all(rows)
    if split=="test":
        import csv
        with (out/"validation-decisions.csv").open() as f:
            frozen={(r["band"],r["region"],r["family"]):r["validation_decision"] for r in csv.DictReader(f)}
        for c in comp:
            c["validation_decision"]=frozen[c["band"],c["region"],c["family"]]
    write_csv(out/(split+"-curves.csv.gz"),rows)
    write_csv(out/(split+"-metrics.csv"),metrics)
    write_csv(out/(split+("-decisions" if split=="validation" else "-comparison")+".csv"),comp)
    return rows,metrics,comp


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("split",choices=["validation","test"])
    args=parser.parse_args()
    score_all(WORK/"full",MODELS,args.split,RESULTS)
