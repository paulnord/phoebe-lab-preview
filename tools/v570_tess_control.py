#!/usr/bin/env python3
"""V570 Per measured fallback: TESS S18 + S58, original paired RVs.

The two TESS datasets use one passband; this is a multi-dataset + SB2,
not a two-passband observation fixture. B/V retrieval is separate.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import subprocess

from v570_joint_control import P, T0, PAPER_DOI, PAPER_URL, read_source, require, read_rv_layout, rv_control, phase

PREFIX = "https://stpubdata.s3.us-east-1.amazonaws.com/tess/public/tid/"
SPOC = {
    18: ("tess2019306063752-s0018-0000000116991977-0162-s_lc.fits",
         "a6508d388e059d2ec66aad5c73d46858bf89c8eaff22a6ba1bf64302b8ba4b85", 17554),
    58: ("tess2022302161335-s0058-0000000116991977-0247-s_lc.fits",
         "e4d1043a728655027cf12b52b4ae8851cade0354d6482046bc83c0ec2772a487", 19962),
}
TESS_T0 = 2459894.392999
TESS_P = 1.90093830
TICS = 116991977
FMT = {"D": "d", "E": "f", "J": "i"}


def centered(ph):
    return (ph + .5) % 1. - .5


def source_url(sector):
    return PREFIX + f"s{sector:04d}/0000/0001/1699/1977/" + SPOC[sector][0]


def fits_cards(data, start):
    # Bounded reader for the archived fixed-layout SPOC FITS products.
    keys = {}
    for pos in range(start, min(start + 28800, len(data)), 80):
        card = data[pos:pos+80].decode("ascii")
        if card[:8].strip() == "END":
            return keys, math.ceil((pos + 80) / 2880) * 2880
        if card[8:10] == "= ":
            keys[card[:8].strip()] = card[10:].split(" / ", 1)[0].strip().strip("'").strip()
    raise ValueError("Malformed or unexpected FITS header")


def read_tess(raw, sector, stride):
    wanted = SPOC[sector]
    sha = hashlib.sha256(raw).hexdigest()
    require(sha == wanted[1], f"Sector {sector}: source SHA-256 changed; revalidate before use")
    primary, start = fits_cards(raw, 0)
    require(primary["SIMPLE"] == "T" and primary["NAXIS"] == "0"
            and int(primary["TICID"]) == TICS and int(primary["SECTOR"]) == sector,
            "Unexpected target or FITS primary record")
    tab, start = fits_cards(raw, start)
    require(tab["XTENSION"] == "BINTABLE" and tab["TIMESYS"] == "TDB"
            and round(float(tab["TIMEDEL"]) * 86400) == 120,
            "Expected a TDB 120 s SPOC light curve")
    base = float(tab["BJDREFI"]) + float(tab["BJDREFF"])
    require(base == 2457000, "Unexpected BTJD origin")
    nrow, width = int(tab["NAXIS2"]), int(tab["NAXIS1"])
    require(nrow == wanted[2] and start+nrow*width <= len(raw), "FITS table length mismatch")
    offset = 0
    columns = {}
    for i in range(1, int(tab["TFIELDS"])+1):
        fmt = FMT[tab[f"TFORM{i}"]]
        require(f"TSCAL{i}" not in tab and f"TZERO{i}" not in tab,
                "Unexpected FITS column scaling")
        columns[tab[f"TTYPE{i}"]] = (offset, fmt)
        offset += struct.calcsize(">" + fmt)
    require(offset == width and all(k in columns for k in ("TIME", "SAP_FLUX", "SAP_FLUX_ERR", "QUALITY")),
            "FITS schema mismatch")
    get = lambda k, pos: struct.unpack_from(">" + columns[k][1], raw, pos+columns[k][0])[0]
    good = []
    for pos in range(start, start + nrow*width, width):
        if get("QUALITY", pos) != 0:
            continue
        t, y, err = (get(k, pos) for k in ("TIME", "SAP_FLUX", "SAP_FLUX_ERR"))
        if not (math.isfinite(t) and math.isfinite(y) and math.isfinite(err) and y > 0 and err > 0):
            continue
        bjd = t + base
        # Southworth (2023) explicitly trimmed these two suspect SAP spans.
        if sector == 18 and (2458790.6 <= bjd <= 2458792.5 or 2458801.0 <= bjd <= 2458804.7):
            continue
        ph = (bjd - TESS_T0)/TESS_P % 1.
        good.append((bjd, ph, y, err))
    require(len(good) > 9000 and all(a[0] < b[0] for a,b in zip(good, good[1:])),
            "Missing usable or ordered TESS points")
    med = statistics.median(y for _, ph, y, _ in good if .08 < ph < .42 or .58 < ph < .92)
    depths = [
        1.-statistics.median(y for _, ph, y, _ in good if abs((ph-ecl+.5)%1.-.5)<.012)/med
        for ecl in (0., .5)
    ]
    require(.04 < depths[1] < depths[0] < .16, "Unphysical TESS eclipse depths or phase order")
    chosen = good[::stride]
    dataset = {"x": [centered(r[1]) for r in chosen], "y": [r[2]/med for r in chosen],
               "sigma": [r[3]/med for r in chosen], "x_kind": "phase", "y_kind": "flux",
               "observed_passband": "TESS:T", "label": f"V570 Per · TESS S{sector}",
               "integration_seconds": 120, "third_light_fraction": 0.}
    facts = {"sector": sector, "input_rows": nrow, "quality_zero_after_trim": len(good),
             "rows_used": len(chosen), "stride": stride, "sha256": sha, "input_url": source_url(sector),
             "bjd_tdb_first_last": [good[0][0], good[-1][0]],
             "approximate_depths_primary_secondary": depths, "CROWDSAP": float(tab["CROWDSAP"])}
    return dataset, facts


def build_tess(tess18, tess58, rv_rows, rv_sha, stride=8):
    sets, facts = map(list, zip(read_tess(tess18, 18, stride), read_tess(tess58, 58, stride)))
    rv = [{"x": [centered(phase(r[1])) for r in rv_rows], "y": [r[v] for r in rv_rows],
           "sigma": [r[s] for r in rv_rows], "x_kind": "phase",
           "component": star, "label": f"V570 Per · {star} RV"}
          for star, v, s in (("primary", 2, 3), ("secondary", 4, 5))]
    # The two sources were folded with separate published ephemerides; the
    # model needs a period as a physical scale and for the exposure integration.
    payload = {"dataset": sets[0], "datasets": sets, "rv_datasets": rv,
               "parameters": {"period": P, "epoch": 0.0, "eccentricity": 0.0,
                              "inclination": 77.294, "radius_primary": .1690,
                              "radius_secondary": .1482, "primary_teff": 6842.,
                              "temperature_ratio": 6562./6842., "primary_mass": 1.4,
                              "mass_ratio": .91},
               "fit": ["primary_mass", "mass_ratio"], "fit_phases": 513}
    return {"payload": payload, "control": rv_control(rv_rows), "provenance": {
        "tess": facts, "rv_paper_doi": PAPER_DOI, "rv_source": PAPER_URL, "rv_input_sha256": rv_sha,
        "tess_ephemeris_source": "Southworth (2023), https://arxiv.org/abs/2309.15655, Table II",
        "tess_ephemeris_bjd_tdb": {"epoch": TESS_T0, "period_days": TESS_P},
        "rv_ephemeris_hjd": {"epoch": T0, "period_days": P},
        "scope": "One measured passband with two independent flux normalizations and both RV components. Fixed ephemerides; do not use this mixed input for a global epoch/period fit.",
        "reason": "Published TESS eclipses are approximately 660 s late relative to the old ephemeris; no direct HJD/BJD equivalence or timing-change interpretation is assumed.",
        "calibration": "Quality=0, SAP_FLUX/ERR, both divided by the same per-sector out-of-eclipse median. Sector 18 bad intervals from Southworth omitted. Keep every stride-th good observation, not binning. Fixed zero third light baseline as in Southworth; test nonzero dilution separately.",
        "rights": "TESS public MAST SPOC products. Cite NASA/MAST and Tomasella et al. RV Table 2. Nothing vendored.",
    }}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tess18", type=Path)
    p.add_argument("--tess58", type=Path)
    rv = p.add_mutually_exclusive_group()
    rv.add_argument("--rv-pdf", type=Path)
    rv.add_argument("--rv-layout-text", type=Path)
    p.add_argument("--stride", type=int, default=8)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    require(1 <= args.stride <= 30, "Choose a stride from 1 to 30")
    if args.rv_layout_text:
        raw_rv = args.rv_layout_text.read_bytes()
        rv_layout = raw_rv.decode("utf-8")
    else:
        raw_rv = read_source(args.rv_pdf, PAPER_URL)
        require(raw_rv.startswith(b"%PDF-"), "Expected source PDF")
        rv_layout = subprocess.run(
            ["pdftotext", "-f", "2", "-l", "2", "-layout", "-", "-"],
            input=raw_rv, check=True, capture_output=True,
        ).stdout.decode("utf-8")
    test = build_tess(read_source(args.tess18, source_url(18)),
                      read_source(args.tess58, source_url(58)),
                      read_rv_layout(rv_layout), hashlib.sha256(raw_rv).hexdigest(), args.stride)
    out = json.dumps(test, indent=2, allow_nan=False) + "\n"
    if args.out:
        args.out.write_text(out, encoding="utf-8")
    else:
        print(out, end="")


if __name__ == "__main__":
    main()
