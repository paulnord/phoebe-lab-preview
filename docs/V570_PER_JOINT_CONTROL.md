# V570 Per measured joint-fit control

This offline fixture tests two photometry datasets and both stars’ radial
velocities in one detached orbit. It is not a user example and does not change
the 0.2.6/0.2.7 notebooks. Source observations are not committed to this repo.

From the repository root with Python 3 and Poppler's `pdftotext` installed:

```sh
python tools/v570_tess_control.py --out /tmp/v570-measured-control.json
```

The output's `payload` is a PHOEBE Lab fit request. The independent
`control` is a linear weighted circular RV solve, not a PHOEBE fit. To rerun
without networking, pass the published files with `--tess18`, `--tess58` and
`--rv-pdf`. Both TESS FITS products are pinned by SHA-256 in the script.
The public [TESS Sector 18](https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_18_lc.sh)
and [Sector 58](https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_58_lc.sh)
download listings and the NASA MAST S3 inventory independently identify the
products for TIC 116991977. The RV table is on page 2 of
[Tomasella et al. (2008), original arXiv PDF](https://arxiv.org/pdf/0803.1543v2),
[publication DOI](https://doi.org/10.1051/0004-6361:20079305).

## Coverage and assumptions

- **TESS S18**: 17,554 source rows; 12,681 after finite quality-zero SAP
  selection and Southworth's two interval trims; 1,586 original rows retained.
- **TESS S58**: 19,962 source rows; 19,331 after quality-zero SAP selection;
  2,417 original rows retained.
- Every eighth surviving point is retained, not averaged. Flux and its error
  are divided by the same out-of-eclipse median separately within each
  sector. Approximate measured depths are 9.5–9.6% and 8.65%.
- **31 paired RV epochs**: uses the source per-component uncertainties in
  km/s. Weighted circular control at the published fixed HJD epoch and period:
  K1 113.92745, K2 122.34071, gamma 23.12060 km/s, q = M2/M1 = 0.93123086,
  unweighted RMS 0.86575 km/s. The 2008 published orbit gives q = 0.9319
  and gamma = 22.81 km/s; use the independent recomputation as a numeric
  control when matching its assumptions, not as the expected exact PHOEBE
  fit under a different RV/photometry weighting or flux-weighted RV model.
- The input phase traces use independent published ephemerides:
  [Southworth (2023)](https://arxiv.org/abs/2309.15655), Table II
  (2459894.392999 BJD_TDB, 1.90093830 d) for TESS; Tomasella Table 3
  (2451895.2371 HJD, 1.9009382 d) for RV. No HJD↔BJD conversion or common
  timing fit is assumed. Southworth found a TESS eclipse timing offset
  of about 660 s relative to the old ephemeris; do not use this folded
  composite as an epoch/period recovery test.
- Two TESS sectors are **one passband**, not a measured two-passband test.
  Each uses a 120 s integration window and baseline zero extra light. The
  published radii are not a strict recovery target because spectroscopy
  helped constrain the original radii, and those grazing eclipses have
  strong radius/temperature/inclination trade-offs. Keep the external
  primary temperature estimate fixed in this measured baseline.
- CI/UI tests should cover distinct passbands, free epoch/primary temperature,
  and nonzero dilution on a separate reproducible synthetic fixture.

## Optional simultaneous Johnson B/V control

`python tools/v570_joint_control.py --out /tmp/v570-bv-rv.json` requests
Tomasella Table 1 from [CDS/VizieR](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=34830263)
and validates distinct B and V HJD arrays (446 and 465 points). If the service
does not respond, download its tab-separated export with HJDV, Vmag, HJDB
and Bmag and supply `--photometry-tsv`. Actual B/V rows were not retrieved
for this checkpoint (the service returned unavailable on the routes tried);
its parser was tested with explicitly synthetic structurally matching data.
The constant 0.006/0.005 mag uncertainties are typical errors from Section 2,
not measured per-row errors. `--only-rv-control` needs no B/V data.
