"""Build the short results table and the band-by-geometry report from locked paired comparisons."""
import csv
from collections import Counter
from common import *

LABELS={"broad-detached":"Detached","broad-contact":"Contact","broad-semi-primary":"Semi-detached, primary donor",
        "broad-semi-secondary":"Semi-detached, secondary donor","broad-hot":"Broad hot","m31-overlap":"M 3-1",
        "eccentric-grazing":"Eccentric grazing","all":"All systems"}


def csv_rows(file):
    with (RESULTS/file).open() as f:return list(csv.DictReader(f))


def label(area,group):
    return LABELS[area]+(" · "+group if group in ("blackbody","tmap_sdO") else "")


def number(x):
    return f"{float(x):.5f}" if x not in ("",None) else "—"


def event_summary(row):
    n=int(row["scored"])
    if n==0:return ["—"]*4
    depth=sum(float(row[e+"_depth_mae"]) for e in ("primary","secondary"))/2
    def pooled(field):
        pairs=[(int(row[e+"_matched"]),row[e+"_"+field+"_mae"]) for e in ("primary","secondary")]
        return sum(k*float(v) for k,v in pairs if k)/sum(k for k,_ in pairs) if sum(k for k,_ in pairs) else None
    missed=sum(int(row[e+"_missed"]) for e in ("primary","secondary"))
    invented=sum(int(row[e+"_invented"]) for e in ("primary","secondary"))
    return [number(depth),number(pooled("width")),number(pooled("timing")),f"{missed} / {invented}"]


def build():
    roles=("validation","test")
    stats={s:{(r["band"],r["region"],r["family"],r["method"],r["cohort"]):r
           for r in csv_rows(s+"-metrics.csv")} for s in roles}
    decisions=csv_rows("validation-decisions.csv")
    attempts=csv_rows("fresh-attempts.csv")
    native_attempts=Counter(r["stratum"] for r in attempts)
    native_finished=sum(int(r["accepted"]) for r in attempts)
    cells=sorted({(r["region"],r["family"]) for r in decisions if r["region"]!="all"})
    panel=bands()
    def row(s,b,area="all",family="all",method="classic",scope="common"):
        return stats[s][b,area,family,method,scope]
    def emit(cells):
        return "| "+" | ".join(str(v) for v in cells)+" |"
    def info(s):
        r=row(s,panel[0],method="classic",scope="available")
        return f'{r["returned"]}/{r["eligible"]}'
    methods=("classic","corrected","direct")
    def values(role,b,area,g):
        return [number(row(role,b,area,g,m)["flux_rms"]) if b!=panel[0] or m!="corrected" else "—" for m in methods]
    val_dec=Counter(r["validation_decision"] for r in decisions if r["region"]!="all")
    pair_count=sum(val_dec.values())
    earned=val_dec["earned on validation"]
    cells_text=f'{earned} of {pair_count} band and geometry combinations passed the validation rule.'
    def wins(s,control):
        return sum(float(row(s,b,method="corrected")["flux_rms"])<float(row(s,b,method=control)["flux_rms"]) for b in panel[1:])
    lines=["# Classic multiband results","",
        f"{cells_text} The corrected model lowered pooled RMS against Classic V in {wins('validation','classic')} of nine non-V bands on validation and {wins('test','classic')} of nine on the fresh test. It beat the direct fit in {wins('validation','direct')} of nine on validation and {wins('test','direct')} of nine on test. Each comparison uses precisely the same systems within a band.","",
        f"Classic V returned a cold-start curve for {info('validation')} validation systems and {info('test')} fresh systems. All ten passbands use the same 512 phases for each system. The fresh test contains 40 systems in each of nine sampling regions and atmosphere combinations. The pooled comparison weights each returned system equally, so regions with greater Classic coverage contribute more.","",
        "## Flux RMS by passband","",
        "RMS is in units of orbital-median flux. Each column uses all 512 samples of every common returned curve in that band. N is the common system count. V has one baseline and a direct comparator.","",
        emit(["Passband","Val N","Val Classic V","Val V + Δ","Val direct","Test N","Test Classic V","Test V + Δ","Test direct"]),
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for b in panel:
        lines.append(emit([b,row("validation",b)["scored"],*values("validation",b,"all","all"),
                           row("test",b)["scored"],*values("test",b,"all","all")]))
    lines+=["","## Where Classic can supply a V baseline","",
            f"Native PHOEBE produced complete ten-band panels for {native_finished} of {len(attempts)} ordered fresh proposals. The table gives Classic coverage among those completed panels. The accuracy measurements apply to systems that PHOEBE could solve in every passband. [Native refusal reasons by proposal](fresh-attempts.csv)","",
            emit(["Region and atmosphere","Classic validation returned / eligible","Classic fresh returned / eligible","Native fresh complete / attempted"]),
            "|---|---:|---:|---:|"]
    for area,g in cells:
        cov=[row(s,panel[0],area,g,"classic","available") for s in roles]
        atmosphere=g if g in ("blackbody","tmap_sdO") else "ordinary"
        native_n=native_attempts[area+"/"+atmosphere]
        lines.append(emit([label(area,g)]+[f'{z["returned"]}/{z["eligible"]}' for z in cov]+[f'{cov[1]["eligible"]}/{native_n}']))
    lines+=["","## Eclipse errors on validation and the fresh test","",
        "The corrected curve is compared with native PHOEBE for primary and secondary conjunctions. Depth MAE uses normalized flux and counts an absent event as zero depth. Width is full width at half prominence. Width and circular timing MAE use matched events and are in orbital cycles. Counts are photometric misses and inventions.","",
        emit(["Band","Val depth","Val width","Val timing","Val missed / invented","Test depth","Test width","Test timing","Test missed / invented"]),
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for b in panel:
        method="classic" if b==panel[0] else "corrected"
        lines.append(emit([b,*event_summary(row("validation",b,method=method)),*event_summary(row("test",b,method=method))]))
    lines+=["","The regional tables include the direct model over its full returned cohort, including systems for which Classic V declines. The two metric files contain separate primary and secondary errors and all three methods on both the common and available cohorts. The per-system files identify each missed or invented event. [Regional tables](by-geometry.md) · [Validation metrics](validation-metrics.csv) · [Fresh-test metrics](test-metrics.csv) · [Validation decisions and paired intervals](validation-decisions.csv) · [Fresh-test gains](test-comparison.csv) · [Validation event flags](validation-curves.csv.gz) · [Fresh-test event flags](test-curves.csv.gz)",""]
    (RESULTS/"SUMMARY.md").write_text("\n".join(lines))
    detail=["# Performance by sampling region, atmosphere and passband","",
        "Each row gives the common-cohort RMS for Classic V, V plus the correction, and the direct fit, in that order. N gives common/eligible systems. Direct available reports its fresh-test performance over every usable direct prediction. The final columns describe the corrected curve, or the Classic baseline in V. A dash means there was no measurement. [Separate primary and secondary metrics for every model](test-metrics.csv)",""]
    for area,g in cells:
        detail+=["## "+label(area,g),"",emit(["Band","Val N","Val V / V+Δ / direct","Test N","Test V / V+Δ / direct",
            "Direct available N, RMS","Test depth MAE","Test width MAE","Test timing MAE","Missed / invented"]),
            "|---|---:|---|---:|---|---|---:|---:|---:|---:|"]
        for b in panel:
            vals=[row(s,b,area,g) for s in roles]
            full=row("test",b,area,g,"direct","available")
            t=row("test",b,area,g,"classic" if b==panel[0] else "corrected")
            detail.append(emit([b,f'{vals[0]["scored"]}/{vals[0]["eligible"]}'," / ".join(values("validation",b,area,g)),
                f'{vals[1]["scored"]}/{vals[1]["eligible"]}'," / ".join(values("test",b,area,g)),
                f'{full["scored"]}, {number(full["flux_rms"])}',*event_summary(t)]))
        for role,cohort_label in (("validation","Validation"),("test","Fresh test")):
            detail+=["",f"{cohort_label} eclipse errors use the common returned cohort. Each entry gives depth MAE, width MAE, timing MAE, then missed / invented event counts.","",
                     emit(["Band","Classic V","V + Δ","Direct"]),"|---|---|---|---|"]
            for b in panel:
                cells_out=[]
                for method in methods:
                    if method=="corrected" and b==panel[0]:
                        cells_out.append("—")
                    else:
                        r=row(role,b,area,g,method)
                        cells_out.append(", ".join(event_summary(r)) if int(r["scored"]) else "—")
                detail.append(emit([b,*cells_out]))
        detail.append("")
    (RESULTS/"by-geometry.md").write_text("\n".join(detail))
    dump(RESULTS/"headline.json",dict(validation_verdicts=dict(val_dec),
         pooled_corrected_wins={s:{m:wins(s,m) for m in ("classic","direct")} for s in roles},
         classic_coverage={s:info(s) for s in roles},
         native_fresh_complete=native_finished,native_fresh_attempted=len(attempts)))


if __name__=="__main__":
    build()
