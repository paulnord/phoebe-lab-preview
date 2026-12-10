"""Compare the three frozen runtimes on common physical cases, including blanks and refusals."""
import argparse
import collections
import subprocess
from joint_context import *
import numpy as np
from metrics import assess, reason

METHODS=("baseline","separate","joint")
CALIBRATED=("good","caution")

def cases(part):
    if part=="blind":
        plan=read(OUT/"blind-designs.json")
        assert digest(OUT/"blind-designs.json")==read(OUT/"fit-lock.json")["blind"]
        for d in plan:
            pair=read(OUT/"blind-native"/(d["id"]+".json"))
            assert {r["parameters"]["hot_atmosphere"] for r in pair}==set(MODES)
            for r in pair: yield "blind",d["star"],d,r
        return
    anchors=read(BRIDGE/"results/design-lock.json")["anchors"]
    for panel,split,file in (("bridge-replay","final","sealed"),("sweep","sweep","sweeps"),
                             ("sweep","sweep","micro"),("anchor","pilot","pilot")):
        for d in read(BRIDGE/"results"/(file+"-designs.json")):
            if panel=="anchor" and d["kind"] not in ("centerline","starting model"): continue
            for r in read(BRIDGE/"results/records"/split/(d["id"]+".json")):
                yield panel,"m31",d,r
                if panel in ("sweep","anchor"): yield panel+"-atlas",anchors[d["path"]]["star"],d,r
    for r in rows(WIDE/"runs/curves.jsonl"):
        if r["split"]!="final": continue
        path=WIDE/"runs/horizon"/(r["id"]+".json")
        if path.is_file(): r["horizon"]=read(path)
        yield "hot-final",r["star"],dict(id=r["id"],zone=r["star"],group=r["id"],kind=r["regime"]),r
    for case in read(WIDE/"dev-validation/manifest.json")["rows"]:
        r=read(WIDE/"dev-validation/records"/(case["id"]+".json"))
        yield "hot-independent",r["star"],dict(id=r["id"],zone=r["star"],group=r["id"],kind=r["regime"]),r

def lock_check():
    lock=read(OUT/"evaluation-lock.json")
    assert digest(OUT/"fit-lock.json")==lock["candidate"]
    for path,h in lock["files"].items(): assert digest(ROOT/path)==h,path

def summarize(rs):
    counts=dict(attempts=len(rs),native_ok=sum(r["native"] for r in rs),
                refusals=dict(collections.Counter(r["reason"] for r in rs if not r["native"])))
    for mode in METHODS:
        res=[r[mode] for r in rs]
        calibrated=[r for r in res if r["tier"] in CALIBRATED]
        all_metrics=[r["metric"] for r in res if r["metric"]]
        valid=[r["metric"] for r in calibrated if r["metric"]]
        metrics={}
        for key in ("rms","depth","width","timing"):
            vals=[m[key] for m in valid if m[key] is not None]
            metrics[key]={k:float(np.quantile(vals,q)) if vals else None for k,q in (("median",.5),("p95",.95),("max",1.))}
        certified=sum(m["method"]=="native horizon" and m["good"] for m in valid)
        missed=sum(m["missed"] for m in valid); invented=sum(m["invented"] for m in valid)
        on_refusal=sum(r[mode]["tier"] in CALIBRATED and not r["native"] for r in rs)
        counts[mode]=dict(tiers=dict(collections.Counter(r["tier"] for r in res)),drawn=sum(r["tier"]!="blank" for r in res),
            green_yellow=len(calibrated),certified=certified,all_numeric_pass=sum(m["good"] for m in all_metrics),
            scored=len(all_metrics),missed=missed,invented=invented,calibrated_on_refusal=on_refusal,
            any_on_refusal=sum(r[mode]["tier"]!="blank" and not r["native"] for r in rs),
            all_missed=sum(m["missed"] for m in all_metrics),all_invented=sum(m["invented"] for m in all_metrics),
            gate=bool(certified>=5 and certified>=.9*len(calibrated) and not (missed or invented or on_refusal)),
            calibrated_errors=metrics)
    baseline=[r for r in rs if r["baseline"]["metric"] and r["baseline"]["metric"]["good"]]
    counts["regression"]=dict(previously_passing=len(baseline),
        still_passing=sum(bool(r["joint"]["metric"] and r["joint"]["metric"]["good"]) for r in baseline),
        now_blank=sum(r["joint"]["tier"]=="blank" for r in baseline),
        now_failing=sum(bool(r["joint"]["metric"] and not r["joint"]["metric"]["good"]) for r in baseline),
        previous_calibrated=sum(r["baseline"]["tier"] in CALIBRATED for r in baseline),
        still_calibrated_passing=sum(r["baseline"]["tier"] in CALIBRATED and r["joint"]["tier"] in CALIBRATED and
                   bool(r["joint"]["metric"] and r["joint"]["metric"]["good"]) for r in baseline))
    return counts

def sweeps(scored,waves):
    groups=collections.defaultdict(list)
    for r in scored:
        if r["panel"] in ("sweep","sweep-atlas"): groups[(r["group"],r["mode"],r["panel"])].append(r)
    grid=np.linspace(-.5,.5,513)
    def wave(v):
        if v is None: return None
        y=np.interp(grid,v["ph"],v["y"]);return y/np.median(y[:-1])
    out={}
    for key,members in groups.items():
        ordered=sorted(members,key=lambda r:r["step"]); steps=[]
        for left,right in zip(ordered,ordered[1:]):
            a=waves[left["id"]];b=waves[right["id"]]
            truth=wave(b["native"])-wave(a["native"]) if a["native"] and b["native"] else None
            step=dict(left=left["id"],right=right["id"])
            for m in METHODS:
                u=wave(a[m]);v=wave(b[m])
                err=None if u is None or v is None or truth is None else float(np.max(np.abs((v-u)-truth)))
                step[m]=dict(error=err,jump=err is not None and err>.02,dropout=u is not None and v is None,
                             arrival=u is None and v is not None)
            steps.append(step)
        out["/".join(key)]=dict(summary=summarize(ordered),steps=steps)
    return out

def main(part):
    lock_check()
    records=list(cases(part))
    requests=[dict(id=f"{panel}/{star}/{r['id']}",star=star,parameters=r["parameters"]) for panel,star,_,r in records]
    assert len({r["id"] for r in requests})==len(records)
    proc=subprocess.run(["node",str(HERE/"routes.mjs")],input=json.dumps(requests),capture_output=True,text=True,check=True)
    outputs=map(json.loads,proc.stdout.splitlines())
    scored=[];waves={}
    for (panel,star,d,r),request,result in zip(records,requests,outputs,strict=True):
        assert request["id"]==result["id"]
        uid=request["id"]
        row=dict(id=uid,panel=panel,star=star,design=d["id"],group=d["group"],zone=d["zone"],step=d.get("step"),
                 kind=d["kind"],path=d.get("path"),mode=r["parameters"]["hot_atmosphere"],native=r["ok"],
                 reason=None if r["ok"] else r.get("refusal_class") or reason(r),identity=result["identity"],ms=result["ms"])
        plot=dict(id=uid,native=dict(ph=r["phases"],y=r["relative_flux"]) if r["ok"] else None)
        for key in METHODS:
            v=result[key]; plot[key]=v
            flux=np.interp(r["phases"],v["ph"],v["y"]) if v and r["ok"] else None
            m=assess(r,flux,r.get("horizon",{})) if flux is not None else None
            row[key]=dict(tier=v["tier"] if v else "blank",metric=m)
        scored.append(row);waves[uid]=plot
    for filename,items in (("scores",scored),("curves",waves.values())):
        with gzip.GzipFile(filename=str(OUT/(part+"-"+filename+".jsonl.gz")),mode="wb",mtime=0) as fp:
            for r in items: fp.write((json.dumps(r,separators=(",",":"),allow_nan=False)+"\n").encode())
    by=collections.defaultdict(list)
    for r in scored: by[r["panel"]+"/"+r["zone"]+"/"+r["mode"]].append(r)
    summary=dict(by_zone={k:summarize(v) for k,v in by.items()},panels={p:summarize([r for r in scored if r["panel"]==p])
                for p in sorted({r["panel"] for r in scored})},route_comparisons=sum(r["identity"] for r in scored))
    if part=="replay":
        hist=[r for r in scored if r["panel"].startswith("hot-")]
        summary["historical"]=summarize(hist)
        summary["historic_losses"]=[r["id"] for r in hist if r["baseline"]["metric"] and r["baseline"]["metric"]["good"] and
                                    not(r["joint"]["metric"] and r["joint"]["metric"]["good"])]
        write(OUT/"sweeps.json",sweeps(scored,waves))
    write(OUT/(part+"-summary.json"),summary)
    print(part,len(records),"cases,",summary["route_comparisons"],"identical cross-example comparisons",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("part",choices=("replay","blind"));main(p.parse_args().part)
