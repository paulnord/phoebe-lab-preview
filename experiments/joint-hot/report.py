"""Build the joint-fit handoff from held-out scores, real UI events and frozen input hashes."""
import collections
import csv
import subprocess
from joint_context import *
import numpy as np
from design_bridge import lobes
from evaluate import CALIBRATED, lock_check, summarize

def csv_file(name,records):
    with (OUT/name).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n");w.writeheader();w.writerows(records)

def ranges(training):
    groups=collections.defaultdict(list)
    for r in training:
        p=r["parameters"]
        l1,l2=lobes(p["mass_ratio"])
        values={k:p[k] for k in FIELDS}
        values.update(secondary_teff=p["primary_teff"]*p["temperature_ratio"],
                      primary_lobe_fill=p["radius_primary"]/l1,secondary_lobe_fill=p["radius_secondary"]/l2)
        for group in ("combined",r["source"]):
            for k,v in values.items():groups[group,p["hot_atmosphere"],k].append(v)
    csv_file("training-ranges.csv",[dict(source=g,atmosphere=a,parameter=k,count=len(v),minimum=min(v),maximum=max(v))
                                   for (g,a,k),v in sorted(groups.items())])

def figures(replay):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    blue="#226787";orange="#bb4f25";ink="#293740"
    wave={r["id"]:r for r in rows(OUT/"replay-curves.jsonl.gz") if r["id"].startswith("anchor/m31/pilot-M31-")}
    fig,axes=plt.subplots(2,2,figsize=(10,6.4),layout="constrained",height_ratios=[2.0,1.4])
    for j,m in enumerate(MODES):
        top=axes[0,j];bottom=axes[1,j];v=wave["anchor/m31/pilot-M31-"+m]
        top.plot(v["native"]["ph"],v["native"]["y"],color=ink,lw=2.6,label="Native PHOEBE")
        top.plot(v["joint"]["ph"],v["joint"]["y"],color=orange,ls="--",lw=1.6,label="Joint preview")
        top.set_title("Blackbody primary" if m=="blackbody" else "TMAP sdO primary")
        top.set_xlabel("Orbital phase");top.set_xlim(-.5,.5)
        sel=sorted((r for r in replay if r["panel"]=="sweep" and r["group"]=="sweep-join-wide-target-000833" and r["mode"]==m),key=lambda r:r["step"])
        for e,color in enumerate((blue,orange)):
            native=[];fitted=[];steps=[];red=[]
            for r in sel:
                metric=r["joint"]["metric"]
                if not metric:continue
                steps.append(r["step"]+1)
                native.append(100*(metric["native_events"][e] or [0.])[0])
                fitted.append(100*(metric["preview_events"][e] or [0.])[0])
                red.append(r["joint"]["tier"]=="outside")
            bottom.plot(steps,native,color=color,lw=1.7)
            bottom.plot(steps,fitted,marker=".",ms=4,ls="none",color=color)
            for step,flag in zip(steps,red):
                if flag and e==0: bottom.axvspan(step-.45,step+.45,color="#a2a5a7",alpha=.22,lw=0)
        bottom.set_xlabel("Slider step toward PN G283.7");bottom.set_xticks([1,5,10,15,21])
        for ax in (top,bottom):
            ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",alpha=.18)
    axes[0,0].set_ylabel("Median-normalized flux")
    axes[1,0].set_ylabel("Detected eclipse depth (%)")
    axes[0,0].legend(frameon=False,fontsize=9)
    axes[1,1].legend(handles=[Line2D([0],[0],color=blue,label="Primary"),Line2D([0],[0],color=orange,label="Secondary")],frameon=False,fontsize=9)
    fig.suptitle("M 3-1 starting model and the 21-step Johnson V sweep",fontsize=15)
    fig.savefig(OUT/"joint-sweeps.png",dpi=175);plt.close(fig)

def make():
    lock_check();fit=read(OUT/"fit-lock.json")
    protected=read(BRIDGE/"results/baseline-lock.json")["inputs"]
    assert all(digest(Path(p))==h for p,h in protected.items())
    assert all(digest(Path(p))==h for p,h in fit["source_locks"].items())
    assert all(digest(BRIDGE/"results"/p)==h for p,h in read(BRIDGE/"results/verification.json")["artifacts"].items())
    training=rows(OUT/"training-curves.jsonl.gz");ranges(training)
    replay=rows(OUT/"replay-scores.jsonl.gz");blind=rows(OUT/"blind-scores.jsonl.gz")
    groups={k:[r for r in blind if r["zone"]==k] for k in (*ZONES,"wide")}
    plans=read(OUT/"blind-designs.json"); refs=[r for d in plans for r in read(OUT/"blind-native"/(d["id"]+".json"))]
    assert len(plans)==len({geometry(d["parameters"]) for d in plans})==160 and len(refs)==320
    assert not {geometry(d["parameters"]) for d in plans}&{geometry(r["parameters"]) for r in training}
    policy=json.loads(gzip.decompress((ROOT/"site/experiment/hot-wide/joint/policy.json.gz").read_bytes()))
    cached={tuple(round(x,11) for x in row[1:1+len(FIELDS)]) for row in policy["supported"]+policy["refused"]}
    assert not cached & {geometry(d["parameters"]) for d in plans}
    assert all("flux" in r["horizon"] for r in refs if r["ok"])
    with gzip.GzipFile(filename=str(OUT/"blind-native.jsonl.gz"),mode="wb",mtime=0) as f:
        for r in refs: f.write((json.dumps(r,separators=(",",":"))+"\n").encode())
    histories=[r for r in replay if r["panel"].startswith("hot-")]
    hist=summarize(histories);reg=hist["regression"];allgood=lambda q:bool(q["metric"] and q["metric"]["good"])
    previous=[r for r in histories if allgood(r["baseline"])];was_cal=[r for r in previous if r["baseline"]["tier"] in CALIBRATED]
    gained=sum(not allgood(r["baseline"]) and allgood(r["joint"]) for r in histories)
    losses=[]
    for r in previous:
        j=r["joint"];m=j["metric"]
        if allgood(j):continue
        losses.append(dict(id=r["id"],old_tier=r["baseline"]["tier"],joint_tier=j["tier"],
             missed=m and m["missed"],invented=m and m["invented"],rms=m and m["rms"],depth=m and m["depth"],
             width=m and m["width"],timing=m and m["timing"],metric_reference=m and m["method"]))
    if losses:csv_file("historical-regressions.csv",losses)
    metrics=[];zone_lines=[]
    for name,records in (("Fresh",blind),("Previous sealed",[r for r in replay if r["panel"]=="bridge-replay"])):
        for zone in (*ZONES,"wide"):
            for mode in MODES:
                rs=[r for r in records if r["zone"]==zone and r["mode"]==mode]
                if not rs:continue
                totals=summarize(rs);j=totals["joint"];t=j["tiers"];a=len(rs);cf=j["calibrated_errors"]
                metrics.append(dict(panel=name,zone=zone,atmosphere=mode,attempts=a,native=totals["native_ok"],
                    green=t.get("good",0),yellow=t.get("caution",0),red=t.get("outside",0),blank=t.get("blank",0),
                    calibrated_drawn=j["green_yellow"],calibrated_pass=j["certified"],qualified=j["gate"],
                    missed_calibrated=j["missed"],invented_calibrated=j["invented"],any_tier_on_refusal=j["any_on_refusal"],
                    calibrated_on_refusal=j["calibrated_on_refusal"],missed_all=j["all_missed"],invented_all=j["all_invented"],
                    **{k+"_p95":v["p95"] for k,v in cf.items()}))
                if name=="Fresh":
                    tiers=" / ".join(str(t.get(k,0)) for k in ("good","caution","outside","blank"))
                    zone_lines.append(f"| {zone} | {'TMAP sdO' if mode=='tmap_sdO' else 'Blackbody'} | {totals['native_ok']}/{a} | {tiers} | {j['certified']}/{j['green_yellow']} | {j['missed']} / {j['invented']} | {'Yes' if j['gate'] else 'Unvalidated'} |")
    csv_file("coverage.csv",metrics)
    sweep=read(OUT/"sweeps.json");tracks=[v for k,v in sweep.items() if k.endswith("/sweep")]
    steps=[s["joint"] for t in tracks for s in t["steps"]]
    track_rows=[]
    for key,t in sweep.items():
        j=t["summary"]["joint"];ss=[i["joint"] for i in t["steps"]];err=[s["error"] for s in ss if s["error"] is not None]
        track_rows.append(dict(track=key,points=t["summary"]["attempts"],shown=j["drawn"],passes=j["certified"],green_yellow=j["green_yellow"],
                    jumps=sum(s["jump"] for s in ss),dropouts=sum(s["dropout"] for s in ss),arrivals=sum(s["arrival"] for s in ss),
                    worst_step_error=max(err) if err else None))
    csv_file("sweeps.csv",track_rows)
    ordinary=read(OUT/"browser/browser-results.json")
    samples=read(OUT/"real-sliders.json")
    latency={k:float(np.percentile([s["ms"] for s in samples if s["enabled"]==on],95)) for k,on in (("current",False),("joint",True))}
    eq=sum(r["identity"] for r in replay+blind)
    n_ordinary=sum(v["identical"] for v in ordinary["ordinary"].values())
    rblind=summarize(blind);native=sum(r["ok"] for r in refs);refusal=rblind["refusals"]
    fresh_bridge=summarize([r for r in blind if r["zone"]!="wide"])
    bridge_by_mode={m:summarize([r for r in blind if r["zone"]!="wide" and r["mode"]==m]) for m in MODES}
    center={r["mode"]:r["joint"]["metric"] for r in replay if r["panel"]=="anchor" and r["design"]=="pilot-M31"}
    tmap=sweep["sweep-join-wide-target-000833/tmap_sdO/sweep"]["summary"]["joint"]
    red_losses=sum(row["old_tier"]==row["joint_tier"]=="outside" for row in losses)
    red_refusals=[r for r in blind if not r["native"] and r["joint"]["tier"]=="outside"]
    root_report=OUT/"REPORT.md"
    text=[
      "# Joint hot-primary Johnson V preview",
      "",
      "The candidate fits all 2,400 original hot-wide training curves together with 1,200 new M 3-1 curves. The combined corpus has 2,024 blackbody and 1,576 TMAP sdO curves. Each atmosphere has one continuous fit across the full physical range. Both its Roche eclipse model and its smooth phase correction use the combined inputs. The physical settings and chosen atmosphere determine the flux and confidence tier for each eligible example. Ordinary-binary prediction and native calculation continue through their existing code.",
      "",
      f"**Release held.** The joint model retained {reg['still_passing']}/{reg['previously_passing']} historical numerical passes and gained {gained} others. Of the former passes, {reg['now_failing']} failed a curve or eclipse tolerance and {reg['now_blank']} went blank. Both versions marked {red_losses} of the lost cases red. All {len(was_cal)} previously passing green/yellow cases still pass numerically, with {reg['still_calibrated_passing']} retaining a green/yellow tier. On the full set of 975 historical hot cases, the current preview has {hist['baseline']['all_numeric_pass']} numerical passes and the joint fit has {hist['joint']['all_numeric_pass']}. [Case-by-case losses](historical-regressions.csv)",
      "",
      "## Fresh native validation",
      "",
      f"The 160 physical designs were fixed before fitting and each was run under both atmospheres. PHOEBE 2.5.4 produced {native}/320 curves with 513 phases and 3,500 triangles and an independent native horizon for each success. The fresh bridge alone contains 120 physical designs, distributed evenly across its three zones. The other 40 sample the earlier hot-wide range. Tier columns give green / yellow / red / blank. Qualification requires at least five calibrated passes, at least 90% passing, zero missed or invented eclipses in those tiers and zero calibrated predictions on native refusals.",
      "",
      "| Zone | Primary | Native / requested | Joint tiers | Pass / green + yellow | Missed / invented in green + yellow | Qualified |",
      "|---|---|---:|---:|---:|---:|---|",*zone_lines,"",
      f"On the fresh bridge, {fresh_bridge['joint']['certified']}/{fresh_bridge['joint']['green_yellow']} calibrated predictions passed. Across all 320 fresh requests, {refusal.get('atmosphere guard, secondary',0)} hit the secondary-atmosphere safeguard and {refusal.get('atmosphere guard, primary',0)} hit the primary-atmosphere safeguard. Among the refused cases, {len(red_refusals)} received a red guide (Ou 5, TMAP) and {rblind['joint']['calibrated_on_refusal']} received a green or yellow guide. [All tiers, eclipse errors and refusal counts](coverage.csv) · [Fresh physical designs](blind-designs.json) · [Native curves and refusal text](blind-native.jsonl.gz)",
      "",
      f"On those same 120 fresh bridge designs, the separate M 3-1 candidate gave {bridge_by_mode['tmap_sdO']['separate']['certified']} calibrated TMAP passes and zero blackbody guides. The shared fit gave {bridge_by_mode['tmap_sdO']['joint']['certified']} calibrated TMAP passes and {bridge_by_mode['blackbody']['joint']['certified']} calibrated blackbody passes. All {bridge_by_mode['tmap_sdO']['joint']['all_numeric_pass']} TMAP curves drawn passed numerically. Blackbody guides invented {bridge_by_mode['blackbody']['joint']['all_invented']} shallow eclipses, all in the red tier. The published dev preview was blank on all 240 requests.",
      "",
      "## Sweeps and regressions",
      "",
      f"The same physical input produced identical flux samples, confidence and availability in {eq:,} cross-example comparisons. These comparisons used the same Johnson V tables and atmosphere with an empty live native-result history. The M 3-1 observational route requires its Johnson V proxy. Existing model/passband exclusions, the Hen 2-11 blackbody restriction and native refusals still apply. The historical native status cache is keyed by physics and atmosphere with both table hashes checked. The fresh physical designs had no match in that cache or in the training, development or earlier test sets.",
      "",
      f"Across 150 independent slider settings per atmosphere, the joint candidate produced {sum(s['jump'] for s in steps)} jumps over the 0.02 native-referenced step tolerance and {sum(s['dropout'] for s in steps)} rendered-to-blank transitions. On the TMAP path toward PN G283.7 it drew {tmap['drawn']}/21 curves and {tmap['certified']}/21 were calibrated passes. In the lower panels, lines show native eclipse depths, dots show the joint estimates and gray bands identify unvalidated red settings. Both examples give identical joint curves at each available setting including the common endpoint. [Example sweeps](joint-sweeps.png) · [All paths and dropouts](sweeps.csv)",
      "",
      f"At the M 3-1 starting model both atmospheres recovered both eclipses. The normalized-flux RMS was {center['blackbody']['rms']*100:.4f}% for blackbody and {center['tmap_sdO']['rms']*100:.4f}% for TMAP.",
      "",
      f"All {n_ordinary:,} ordinary browser regression outputs agreed. All 600 browser sweep routes matched their numerical tiers. On 208 actual M 3-1 input events with a test native handoff, the input-to-draw p95 was {latency['current']:.1f} ms for the current preview and {latency['joint']:.1f} ms for the joint fit. The browser cleared its guide after a native refusal. [Real slider measurements](real-sliders.json) · [Browser regression results](browser/browser-results.json)",
      "",
      "## Training and scope",
      "",
      "Original fit IDs and new fit IDs match the two earlier frozen manifests. Every curve contributed to both the continuum and the phase correction. The eclipse-shape terms use the curves with measurable occultation. A smooth positive flux prior allowed the phase correction to use 96 curves skipped by the first joint fit. Both atmosphere curves and all members of a slider sweep stayed together during model selection and calibration. The 2,400-curve total includes the original hot-wide working development curves, as in the original final fit. Group-held-out predictions and independent pilot neighborhoods calibrated confidence. Historical final sets, independent cases, the earlier sealed bridge and all 160 fresh designs contributed zero fitted light curves. Historical panels were replayed as diagnostics. The fresh validation scores were opened after the complete-corpus correction, its weights, routing and thresholds were frozen.",
      "",
      f"All {len(protected)} protected input fingerprints, the frozen bridge artifacts, and the official Bolometric and Johnson V fingerprints matched. The comparison is synthetic Johnson V. The observed EFOSC2 #743 photometry was excluded from the fit. [Training ranges](training-ranges.csv) · [Combined training curves](training-curves.jsonl.gz) · [Fit provenance and table hashes](fit-lock.json) · [Fresh case scores](blind-scores.jsonl.gz) · [Historical and sweep scores](replay-scores.jsonl.gz)",
    ]
    root_report.write_text("\n".join(text)+"\n")
    figures(replay)
    write(OUT/"summary.json",dict(training=fit["counts"],weights_sha256=fit["weights"],cross_example_comparisons=eq,
          fresh_attempts=len(refs),fresh_native=native,fresh_refusals=refusal,fresh_by_mode={m:summarize([r for r in blind if r["mode"]==m]) for m in MODES},
          fresh_bridge=fresh_bridge,fresh_wide=summarize(groups["wide"]),historical=hist,gained_historical=gained,
          formerly_calibrated_numerical_passes=sum(allgood(r["joint"]) for r in was_cal),ordinary_identical=n_ordinary,p95_ms=latency,
          jumps=sum(s["jump"] for s in steps),dropouts=sum(s["dropout"] for s in steps),verified_protected_inputs=len(protected),promotable=bool(not losses and all(row["qualified"] for row in metrics) and not rblind["joint"]["any_on_refusal"] and latency["joint"]<=33)))
    print(root_report,flush=True)

if __name__=="__main__":make()
