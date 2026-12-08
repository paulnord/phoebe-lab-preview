# Cabbage handoff: PHOEBE hot-primary preview
**Goal:** Build native reference curves for a preview that stays useful as inclination and both radii change together. Do not refit observations, change the stable notebook, or publish a preview from this batch.

## What the pilot established

- All 30 newly perturbed-radius, synthetic Johnson V runs finished on the tested five systems, with 20 probes and 10 independent, finer-mesh test curves.
- A sparse direct curve interpolator missed held-out curves by 1.8–8.4% full-orbit RMS, with a worst individual phase difference of 45% of median normalized flux. It is not a release candidate. Treat it as a negative control, not as proof that PHOEBE itself is wrong.
- G283.7, Abell 46, Abell 63 and Ou 5 ran with TMAP sdO. Hen 2-11 ran with a blackbody at 140 kK; the sdO grid refused about 64% of the primary surface at its input parameters. These files use Johnson V for geometry only, not as a substitute for the targets' observed passbands.
- Hen 2-155 is excluded from this numerical batch. At the archived geometry, PHOEBE's detached 0.2722-solar-radius maximum for the companion is below the input 0.30. Resolve geometry/radius convention and [the EFOSC2 #743 passband](https://eso.org/sci/facilities/lasilla/instruments/efosc/inst/Efosc2Filters.html) before counting any of its final 50. Do not silently lower the radius or substitute V in an observational comparison.

## Ranges versus earlier PHOEBE Lab training

These are training coordinates from shipped artifacts, not the full slider ranges or guaranteed coverage.

| Training set | Inclination | Period (days) | Temperature | Fractional radii R1/a, R2/a |
|---|---:|---:|---|---|
| Original detached regional model | 55–90° | 1.1–3.3 | T2/T1 = .70–1.02 | .14–.27, .11–.23 |
| Longer-period detached region | 18–90° | 8–15 | T2/T1 = .74–.96 | .25–.32, .105–.165 |
| Broad cool contact blackbody | 0–40° | .22–3 | T1 = 3.6–10 kK, T2/T1 = .40–1.40 | Contact fill-out .075–.61 instead |
| Cool semi-detached secondary-donor | 40–72° | .60–15 | T1 = 3.5–13 kK, T2/T1 = .40–1.40 | Free R1/a = .015–.32; donor fills lobe |
| Proposed shared hot detached envelope (not a rectangle of valid cases) | 50–90° | .14–.65 | T1 = 55–140 kK, T2 = 3.5–8 kK | .03–.32, .15–.33 |

The older detached regions overlap in inclination and parts of the radius and mass-ratio ranges. They are disjoint in period and temperature ratio from these six hot systems (.032–.089). Low-inclination cool contact training overlaps some periods, not the geometry or thermal regime. The geometry-aware old predictor's moving eclipse features are reusable as a method, but its trained coefficients are not the new training set. The existing hot G283.7 and Abell 46 predictors fix inclination at 80.65° and 80.53° respectively. Keep them unchanged until a wider replacement passes.

Sources: [detached regional training artifact](https://github.com/paulnord/phoebe-lab-preview/blob/b8c846d61151a26edb980ec9f43c46791d2981b6/site/experiment/regional-model.json), [cool broad blackbody training artifact](https://github.com/paulnord/phoebe-lab-preview/blob/b8c846d61151a26edb980ec9f43c46791d2981b6/site/experiment/broad-blackbody-preview.json), [hot development notebook](https://colab.research.google.com/github/paulnord/phoebe-lab-preview/blob/34ec53305d466b7c91cc4f5ff2556dddfc856666/notebooks/PHOEBE-Lab-Hot-Primary-Dev.ipynb).

The 250 staged candidates actually span about **59.6–89.1°, .228–.650 d, R1/a .032–.194, R2/a .175–.313, T1 57–140 kK** before native screening. That is a first geometry batch, not the full envelope above. Hen 2-155 supplies the missing very short-period, large-primary corner.

## Run on Cabbage

1. Copy the zip to Cabbage and extract it into a new directory. Use a Python 3.11+ environment with **PHOEBE 2.5.4**. Use an existing approved environment or create a dedicated venv; don't replace the host environment.
2. In the extracted directory run the following. Use `--tables /path/to/matching/tables` instead of downloading if Cabbage already has both exact FITS files under the names shown in `run_batch.py`. The script attempts the PHOEBE 2.5.4 official endpoint, checks both hashes, and stops if they differ. It does not loosen atmosphere checks.

```sh
python run_batch.py --stage plan
python run_batch.py --stage smoke --download-tables --workers 2
```

3. Inspect `runs/curves.jsonl` and review refusals before moving on. Once the smoke check is acceptable, run the capped budget using authorized CPU capacity:

```sh
python -u run_batch.py --stage batch --workers 4 2>&1 | tee cabbage-preview.log
```

If a different `--tables` location was used for smoke, pass it again to batch. The completed smoke cases are reused, not rerun; failed rows are retained separately as `ok:false` within the same output. Changing parameters or atmosphere files means starting a distinct manifest/output directory, not appending to this one. No automations or remote workers are started by the script.

## What to return

Return `runs/manifest.json`, `runs/curves.jsonl`, `cabbage-preview.log`, and a short count by system, atmosphere, and eclipse regime with pass/fail reasons and timing. There are **250 scheduled scenarios**: 200 training and 50 held out, with the last 50 of the 300 budget reserved for Hen 2-155. Check achieved ranges *after* excluding native refusals. Do not replace held-out inputs with training data or count simulator refusals as light curves. No absolute passband comparisons or observational fits from this V-only run.

Fit moving eclipse features rather than mixing fixed-phase curves across changing contacts. Keep cases with both radii changed together as independent tests. Evaluate depth, ingress/egress, width and missed/invented eclipses, plus RMS; test continuity across eclipse onset and compare to the shipped preview where both are available. Do not ship merely because the native batch finished.

**Later UI note:** the old companion-radius slider stops at .29; the proposed .33 limit is not a shipped slider change. Only widen it to a validated region, with native Roche constraints. A failed atmosphere pass does not authorize an extrapolation or fallback to another atmosphere without labeling it.
