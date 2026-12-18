#!/usr/bin/env python3
"""Build an offline PHOEBE Lab joint-fit control from V570 Per source tables.

No measurement rows are vendored. The outputs are for local verification,
not public redistribution. See the source and assumptions in the output.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import urllib.parse
import urllib.request

CATALOG = "J/A+A/483/263/table1"
COLUMNS = ("HJDV", "Vmag", "HJDB", "Bmag")
CDS_URL = "https://vizier.cds.unistra.fr/viz-bin/asu-tsv?" + urllib.parse.urlencode(
    {"-source": CATALOG, "-out": ",".join(COLUMNS), "-out.max": "unlimited"}
)
PAPER_URL = "https://arxiv.org/pdf/0803.1543v2"
PAPER_DOI = "10.1051/0004-6361:20079305"
P = 1.9009382
T0 = 2451895.2371
MAX_BYTES = 12_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_source(local, url):
    if local is not None:
        return local.read_bytes()
    with urllib.request.urlopen(url, timeout=25) as source:
        data = source.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "Unexpectedly large source response")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def phase(hjd):
    return ((hjd - T0) / P) % 1.0


def read_photometry(raw):
    """Parse a VizieR ASU TSV export with the original HJD/Johnson columns."""
    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines(), delimiter="\t"))
    head = next((i for i, r in enumerate(rows)
                 if set(COLUMNS) <= {c.strip() for c in r}), None)
    require(head is not None, "CDS response is not the expected four-column V570 Per TSV")
    pos = {c: [v.strip() for v in rows[head]].index(c) for c in COLUMNS}
    sets = {"V": [], "B": []}
    for r in rows[head + 1:]:
        if not r or not any(x.strip() for x in r) or r[0].lstrip().startswith("#"):
            continue
        if re.fullmatch(r"-{3,}", r[0].strip()) or all(
            c.strip() in {"", "d", "mag"} for c in r
        ):
            continue
        # VizieR may omit trailing cells on rows with no B measurement.
        r += [""] * (len(rows[head]) - len(r))
        for band in ("V", "B"):
            t, m = (r[pos[col]].strip() for col in ("HJD" + band, band + "mag"))
            if not t and not m and band == "B":
                continue
            require(bool(t and m), f"Missing or mismatched {band} time/value")
            hjd, mag = float(t), float(m)
            require(2451500 < hjd < 2453100 and 7 < mag < 10,
                    f"Implausible {band} HJD/magnitude; no epoch offset assumed")
            sets[band].append((hjd, mag))
    require({k: len(v) for k, v in sets.items()} == {"V": 465, "B": 446},
            "Expected 465 Johnson V and 446 Johnson B measurements")
    for band, points in sets.items():
        require(len({t for t, _ in points}) == len(points), f"Duplicate {band} HJD")
        for eclipse in (0, .5):
            require(sum(abs((phase(t) - eclipse + .5) % 1 - .5) < .04
                        for t, _ in points) >= 5, f"Too few {band} points near eclipse {eclipse}")
    return sets


def read_rv_layout(layout):
    """Parse Table 2 on page 2 of arXiv:0803.1543v2 via pdftotext -layout."""
    rows = []
    for line in layout.splitlines():
        line = re.sub(r"([+-])\s+(?=\d)", r"\1", line.replace("−", "-"))
        if not re.match(r"^\s*3\d{4}\s+\d{3}\.\d{4}\s+0\.\d{3}\s+", line):
            continue
        # pdftotext -layout may append the facing prose column to a row.
        fields = line.split()[:10]
        require(len(fields) == 10 and fields[-1].isdecimal(),
                "Unexpected RV Table 2 numeric columns")
        run, h, published_phase, v1, s1, _, v2, s2, _, sn = map(float, fields)
        t = 2451000 + h
        require(.1 <= s1 <= 2 and .1 <= s2 <= 2 and abs(v1) < 160 and abs(v2) < 160,
                "Unexpected velocities/uncertainties in Table 2")
        require(abs((phase(t) - published_phase + .5) % 1 - .5) < .00065,
                "Published rounded RV phase inconsistent with HJD epoch or period")
        rows.append((int(run), t, v1, s1, v2, s2, int(sn)))
    require(len(rows) == 31 and len({r[1] for r in rows}) == 31
            and rows[0][0] == 30716 and rows[-1][0] == 36128,
            "Expected all 31 ordered paired RVs from Tomasella et al. Table 2")
    return rows


def rv_control(rows):
    """Independent weighted circular orbit with one intercept, fixed P & T0."""
    # After eliminating each amplitude in the normal equations, only gamma
    # remains to solve. Primary is -sin(phase) after its primary eclipse.
    axes = [[], []]
    for _, t, v1, s1, v2, s2, _ in rows:
        w = math.sin(2 * math.pi * phase(t))
        axes[0].append((-w, v1, 1 / s1**2))
        axes[1].append((w, v2, 1 / s2**2))
    summaries = [
        [sum(w * x for u, v, w in axis for x in [f(u, v)])
         for f in (lambda u, v: 1, lambda u, v: u, lambda u, v: v,
                   lambda u, v: u*u, lambda u, v: u*v)]
        for axis in axes
    ]
    gamma = (sum(Sv - Su*Suv/Suu for _, Su, Sv, Suu, Suv in summaries)
             / sum(S - Su*Su/Suu for S, Su, _, Suu, _ in summaries))
    ks = [(Suv - gamma*Su)/Suu for _, Su, _, Suu, Suv in summaries]
    q = ks[0]/ks[1]
    rms = math.sqrt(statistics.mean((v - gamma - k*u)**2
                                    for axis, k in zip(axes, ks) for u, v, _ in axis))
    require(113 < ks[0] < 115 and 121 < ks[1] < 124 and 22 < gamma < 24
            and abs(q - .9319) < .002 and rms < 1.3,
            "Published RVs no longer pass the independent circular orbit control")
    return {"K_primary_km_s": ks[0], "K_secondary_km_s": ks[1],
            "gamma_km_s": gamma, "q_M2_over_M1": q, "unweighted_rms_km_s": rms}


def build(phot_raw, rv_rows, rv_raw_digest, include_smearing=False):
    phot = read_photometry(phot_raw)
    datasets = []
    for band, estimated_error in (("V", .005), ("B", .006)):
        points = phot[band]
        ds = {"x": [t for t, _ in points], "y": [m for _, m in points],
              "sigma": [estimated_error] * len(points), "x_kind": "time", "y_kind": "magnitude",
              "observed_passband": f"Johnson:{band}", "label": f"V570 Per · Johnson {band}",
              "third_light_fraction": 0.0}
        if include_smearing:
            ds["integration_seconds"] = 50
        datasets.append(ds)
    rv = [{"x": [r[1] for r in rv_rows], "y": [r[v] for r in rv_rows],
           "sigma": [r[s] for r in rv_rows], "x_kind": "time",
           "component": star, "label": f"V570 Per · {star} RV"}
          for star, v, s in (("primary", 2, 3), ("secondary", 4, 5))]
    control = rv_control(rv_rows)
    # Deliberately offset RV quantities so a regression catches a no-op fit.
    payload = {"dataset": datasets[0], "datasets": datasets, "rv_datasets": rv,
               "parameters": {"period": P, "epoch": T0, "eccentricity": 0.0,
                              "inclination": 77.44, "radius_primary": .1655,
                              "radius_secondary": .1498, "primary_teff": 6842.,
                              "temperature_ratio": 6580./6842., "primary_mass": 1.4,
                              "mass_ratio": .91},
               "fit": ["primary_mass", "mass_ratio"], "fit_phases": 513}
    return {"payload": payload, "control": control, "provenance": {
        "paper_doi": PAPER_DOI, "rv_source": PAPER_URL, "rv_input_sha256": rv_raw_digest,
        "photometry_catalog": CATALOG, "photometry_url": CDS_URL,
        "photometry_input_sha256": digest(phot_raw),
        "time": "Published HJD, no reinterpretation as BJD_TDB or UTC.",
        "photometry_sigma": "Section 2 typical errors (constant model weights, not individual measurement errors).",
        "exposure": "Ten 5-second exposures per photometry point; optional approximate 50-s rectangular integration. No exact acquisition span or per-row RV exposure assumed.",
        "radial_velocities": "Table 2, paired primary/secondary in km/s, using published per-row errors.",
        "temperature": "T1 fixed for the primary baseline using external spectroscopy. Separate free-T1 and epoch fits are UI smoke tests, not recovery tolerances.",
        "radii": "Table 3 unconstrained starting values. The paper's tight radii used an independent spectroscopic light ratio and are not fit assertions.",
        "reuse": "Computed fixture for local scientific verification. Cite the paper and CDS/VizieR (doi:10.26093/cds/vizier). Source rows intentionally not vendored.",
    }}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--photometry-tsv", type=Path, help="Local VizieR ASU TSV download")
    rvp = p.add_mutually_exclusive_group()
    rvp.add_argument("--rv-pdf", type=Path, help="Local arXiv:0803.1543v2 PDF")
    rvp.add_argument("--rv-layout-text", type=Path, help="Locally extracted page 2 layout text")
    p.add_argument("--only-rv-control", action="store_true")
    p.add_argument("--approximate-50s-exposure", action="store_true")
    p.add_argument("--out", type=Path, help="Local output JSON; default: stdout")
    args = p.parse_args()
    if args.rv_layout_text:
        data = args.rv_layout_text.read_bytes()
        layout = data.decode("utf-8")
    else:
        data = read_source(args.rv_pdf, PAPER_URL)
        require(data.startswith(b"%PDF-"), "Expected the source PDF")
        layout = subprocess.run(
            ["pdftotext", "-f", "2", "-l", "2", "-layout", "-", "-"],
            input=data, capture_output=True, check=True,
        ).stdout.decode("utf-8")
    rows = read_rv_layout(layout)
    if args.only_rv_control:
        out = rv_control(rows)
    else:
        out = build(read_source(args.photometry_tsv, CDS_URL), rows, digest(data),
                    args.approximate_50s_exposure)
    encoded = json.dumps(out, indent=2, allow_nan=False) + "\n"
    if args.out:
        args.out.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
