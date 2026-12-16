"""Summarize release Direct for ordinary detached and hot binaries using published test rows."""
import csv
import gzip
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
NAMES = {"detached": "CK2004", "blackbody": "Blackbody", "tmap_sdO": "TMAP sdO"}


def summarize(wave):
    source = ROOT / wave
    with open(source / "scores/family-checks.csv") as f:
        selected = {r["family"]: "candidate" if r["include"] == "True" else "direct"
                    for r in csv.DictReader(f)}
    with gzip.open(source / "results/blind-curves.csv.gz", "rt") as f:
        rows = [r for r in csv.DictReader(f)
                if r["family"] in NAMES and r["method"] == selected[r["family"]]]
    assert len({(r["id"], r["band"]) for r in rows}) == len(rows)
    for pool in ("balanced", "supplement", "combined"):
        for family in NAMES:
            block = [r for r in rows if r["family"] == family and pool in (r["pool"], "combined")]
            if not block:
                continue
            for band in ["all", *sorted({r["band"] for r in block})]:
                group = [r for r in block if band in (r["band"], "all")]
                valid = [r for r in group if r["returned"] == "1"]
                rms = [float(r["rms"]) for r in valid]
                out = dict(wave=wave, pool=pool, family=family, band=band,
                           systems=len({r["id"] for r in group}), total=len(group),
                           returned=len(valid), coverage=len(valid)/len(group),
                           median=np.median(rms), p95=np.quantile(rms, .95))
                for event in ("primary", "secondary"):
                    for label, flag in (("missed", "missed"), ("false", "invented"), ("matched", "matched")):
                        out[event+"_"+label] = sum(r[event+"_flag"] == flag for r in valid)
                    for metric in ("depth", "width", "timing"):
                        k = event+"_"+metric
                        v = [float(r[k+"_abs"]) for r in valid if r[k+"_abs"]]
                        out[k+"_mae"] = np.mean(v) if v else ""
                        out[k+"_p95"] = np.quantile(v, .95) if v else ""
                yield out


def main():
    summary = []
    for wave in ("optical", "infrared"):
        if (ROOT / wave / "results/blind-curves.csv.gz").exists():
            summary.extend(summarize(wave))
    with open(ROOT / "hot-baseline.csv", "w") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    tasks = ROOT / "TASKS.md"
    title = "## Current Direct benchmark"
    head = tasks.read_text().split(title)[0].rstrip()
    lines = [head, "", title, "",
             "All rows use detached binaries with CK2004 companions. Each binary contributes four filter results per study. The balanced panel uses 48 binaries per primary atmosphere. The extra heated panel has 36 per hot atmosphere. RMS is a fraction of median native flux. Eclipse counts use returned curves only. These checks describe each panel and do not establish how an individual observed binary will perform.", "",
             "The [full table](hot-baseline.csv) includes the errors in eclipse depth, width and timing for each filter. [Rebuild the table](hot_baseline.py) from the independent rows and the frozen family decisions. The original scorecards also report the two methods on matched systems.", "",
             "| Study | Sample | Primary | Returned | Median RMS | p95 RMS | Primary missed / false | Secondary missed / false |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for r in summary:
        if r["pool"] == "combined" or r["band"] != "all":
            continue
        label = "Cousins R and SDSS" if r["wave"] == "optical" else "2MASS and INT/WFC i"
        lines.append(f"| [{label}]({r['wave']}/README.md) | {r['pool']} | {NAMES[r['family']]} | "
                     f"{r['returned']}/{r['total']} | {r['median']:.3%} | {r['p95']:.3%} | "
                     f"{r['primary_missed']} / {r['primary_false']} | "
                     f"{r['secondary_missed']} / {r['secondary_false']} |")
    tasks.write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
