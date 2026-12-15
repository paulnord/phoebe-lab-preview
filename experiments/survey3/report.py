"""Generate human-readable coverage, flux and event summaries from the locked comparison tables."""
import csv
from collections import Counter
from common import *
from lock import verify


def table(name):
    with (RESULTS/name).open() as stream:
        return list(csv.DictReader(stream))


def f(value):
    return f"{float(value):.6f}" if value else "—"


def method(m):
    return {"classic":"Classic V control", "corrected":"Classic + Δ", "direct":"Direct"}[m]


def render(block):
    out=["| Filter | Method | Returned | Scored | RMS | P95 RMS | Depth MAE P / S | Width MAE P / S | Timing MAE P / S | Missed P / S | Spurious P / S |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in block:
        cols=[r["band"],method(r["method"]),r["returned"]+"/"+r["eligible"],r["scored"],f(r["flux_rms"]),f(r["p95_system_rms"])]
        for feature in ("depth_mae","width_mae","timing_mae","missed","invented"):
            fmt=f if feature.endswith("mae") else str
            cols.append(" / ".join(fmt(r[e+"_"+feature]) for e in ("primary","secondary")))
        out.append("| "+" | ".join(cols)+" |")
    return out+[""]


def native_coverage(attempts):
    out=["## Native coverage on fresh proposals","",
         "Each row follows the frozen proposal order until 40 complete four-filter systems were available. Native refusals are recorded before scoring any preview. A failed joint calculation was retried one filter at a time, beginning with Johnson V. The first failure identifies where that diagnostic stopped. It does not imply that any remaining filters would have failed.","",
         "| Geometry and atmosphere | Attempted | Complete | Refused | Native coverage |",
         "|---|---:|---:|---:|---:|"]
    for k in sorted({r["stratum"] for r in attempts})+["All"]:
        rows=[r for r in attempts if k=="All" or r["stratum"]==k]
        returned=sum(int(r["accepted"]) for r in rows)
        out.append(f"| {k} | {len(rows)} | {returned} | {len(rows)-returned} | {returned/len(rows):.1%} |")
    reasons=Counter((r["failed_band"] or "Joint only", r["reason"] or "See raw record")
                    for r in attempts if not int(r["accepted"]))
    if reasons:
        out.extend(["","| First diagnostic failure | Reason | Systems |","|---|---|---:|"])
        out.extend(f"| {band} | {why} | {n} |" for (band,why),n in reasons.most_common())
    return out+[""]


def build():
    verify()
    corpus=read(RESULTS/"corpus.json")["commit"]
    decisions=Counter(r["validation_decision"] for r in table("validation-decisions.csv") if r["region"]!="all")
    attempts=table("fresh-attempts.csv")
    used=sum(int(r["accepted"]) for r in attempts)
    assert used==360 and sum(decisions.values())==27
    summary=["# Native OGLE-IV I, Gaia DR3 G and Kepler/K2 comparison","",
        "Classic Johnson V remains the Lab default. The two alternatives are experimental.",
        f"The development split has 2,000 systems. PHOEBE returned {used} complete fresh systems from {len(attempts)} ordered proposals, with {len(attempts)-used} native refusals. Each of nine strata contributes 40 fresh systems. These scores describe the instantaneous native grid. Exposure averaging in the notebook is applied later.","",
        f"[Native training corpus](https://github.com/paulnord/phoebe-native-corpus/tree/{corpus}/batches/survey3-20261215) · [Preregistered protocol](../inputs/protocol.md) · [Selection lock](selection-lock.json) · [All strata](by-geometry.md) · [Fresh attempts](fresh-attempts.csv) · [Blind raw flux](../inputs/fresh-native.npz)","",
        "## How to read the tables","",
        "Returned counts finite, positive curves over all eligible systems. The common cohort pairs all three methods on the same systems. The available cohort scores each method on everything it returned. Classic V is a control only. Classic + Δ abstains whenever Classic V does. An abstention affects coverage and contributes no eclipse or RMS score.","",
        "RMS pools median-normalized flux errors with equal weight per system. P95 is the 95th percentile of system RMS. P / S separates primary and secondary minima. Depth MAE uses relative flux, including zero for missing events. Width at half prominence and shortest wrapped timing MAE use orbital cycles on matched minima only. A dash means no observations for that statistic. Photometric dips may reflect tidal or heating features. No independent occultation-free continuum is available.","",
        "Across 27 validation cells, "+", ".join(f"{n} {label}" for label,n in sorted(decisions.items()))+". See the [validation decisions](validation-decisions.csv) and [fresh paired gains with 95% neighborhood bootstrap intervals](test-comparison.csv).",""]
    detail=["# Filter results by geometry and atmosphere","","[Metric definitions and overall results](SUMMARY.md)",""]
    headline=dict(validation_decisions=decisions,test_attempts=len(attempts),test_systems=used)
    for role,title in (("test","Fresh test"),("validation","Validation")):
        rows=table(role+"-metrics.csv")
        aggregate=[r for r in rows if r["region"]=="all"]
        headline[role]=aggregate
        summary += [f"## {title}","",f"[Machine-readable metrics]({role}-metrics.csv) · [Individual errors and event flags]({role}-curves.csv.gz)",""]
        detail += [f"## {title}",""]
        for cohort in ("common","available"):
            summary += [f"### {cohort.title()} cohort",""]+render([r for r in aggregate if r["cohort"]==cohort])
        for region,group in sorted({(r["region"],r["family"]) for r in rows if r["region"]!="all"}):
            detail += [f"### {region} · {group}",""]
            for cohort in ("common","available"):
                block=[r for r in rows if r["region"]==region and r["family"]==group and r["cohort"]==cohort]
                assert len(block)==9
                detail += [f"**{cohort.title()} cohort**",""]+render(block)
    summary += native_coverage(attempts)
    (RESULTS/"SUMMARY.md").write_text("\n".join(summary).rstrip()+"\n")
    (RESULTS/"by-geometry.md").write_text("\n".join(detail).rstrip()+"\n")
    dump(RESULTS/"headline.json",headline)
    print("Report generated",used,dict(decisions))


if __name__=="__main__":
    build()
