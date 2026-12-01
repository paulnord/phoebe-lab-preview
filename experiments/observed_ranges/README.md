# Observed-range previews for PHOEBE Lab
These are display-only additions. The numerical target is a median-normalized native PHOEBE 2.5.4 Johnson V light curve. Compute/Fit still use native PHOEBE. The existing in-domain previews take priority; an extended preview can replace an older boundary-held estimate.
 
## Design
Four mode-specific Sobol streams: 256 training systems, 32 tuning systems, and 64 final test systems each, subject to native validity. Both semi-detached donors have independent designs. Period is sampled logarithmically. Semi-detached uses native lobe filling for the selected donor and one independent free-star lobe fraction. There is no observation-derived flux in the training. Inclination, mass ratio, shape, temperature ratio, and period perturbations around separate stress anchors are evaluation only. Detachment uses a conservative periastron lobe check and the native calculation is authoritative.
 
The workbench can accept a measured primary mass and temperature for exact PHOEBE. The expanded semi-detached samples include a variable scale (1.2–3.5 solar masses, 6300–10000 K) as well as the reference 1.2 solar masses / 6300 K slice. Extended contact and detached previews still assume the reference scale. Old presets retain their exact default values. “Valid outside preview” and “invalid geometry” are separate; the atmosphere grid may limit an exact result even where the geometry is physical.
 
Inclination checks: [CDS V/115/algols](https://cdsarc.cds.unistra.fr/viz-bin/cat/V/115) gives a central 80% of 77.9–88.7 degrees among 191 systems in 0.6–5 d, median 83.8 degrees. This catalog selects eclipsers and is dominated by classical Algols, not a neutral inclination distribution for both donor geometries. Included in evaluation only: GO Cyg ([Ulaş et al.](https://arxiv.org/abs/1109.2634)), V388 Cyg ([Kang et al.](https://doi.org/10.1046/j.1365-8711.2001.04484.x)), RZ Cas ([Rodríguez et al.](https://academic.oup.com/mnras/article-pdf/347/4/1317/3206104/347-4-1317.pdf)), SZ Her ([Lee et al.](https://doi.org/10.1088/0004-6256/143/2/34)). Catalog-based anchors simplify the published physics; they are not full fits to the survey light curves.
 
## Reproduce
From repository root with PHOEBE 2.5.4, NumPy and SciPy, Python and Node (no online passband update):
 
```sh
python experiments/observed_ranges/generate.py runs/ranges --workers 6
python experiments/observed_ranges/inclination_anchors.py runs/ranges/anchors.jsonl
OPENBLAS_NUM_THREADS=1 python experiments/observed_ranges/fit.py runs/ranges --output runs/ranges/result
node experiments/observed_ranges/check_predict.mjs runs/ranges/result/observed-range-model.json.gz runs/ranges runs/ranges/anchors.jsonl
python experiments/observed_ranges/check_exact.py --workers 2
```
 
The generator checkpoints one row at a time. Use the same run size and seeds when resuming. The fitter selects architecture and ridge strength on tuning cases, not final test cases. Its held-out release check requires at least 70% of native-finite cases accepted, 1% mean and 2.5% 95th-percentile normalized-flux RMS or better, as well as agreement of measurable held-out inclination response. Matched numerical resolution is required for scored paired responses. A mode that fails is not shipped. These labels do not establish unique recovery of a physical orbit or support spots, pulsation, on-the-fly irradiation in the new preview, or a joint photometry/RV fit.

## Red preview for primary masses outside training

When primary mass is the only reason the expanded model declines, the browser can show a dashed red light curve at a supported reference mass. For detached and contact at 6300 K, it holds the light curve at 1.2 solar masses for inputs 0.8–3.0 solar masses. For semi-detached, it holds at the nearest trained mass edge for inputs 0.8–1.2 or 3.5–4.2 solar masses. The other parameters must still pass the corresponding preview checks. Irradiated cases and tidally distorted detached cases are not eligible.

A 24-case spot check of this fallback with native Johnson V curves (V2612 Oph, two synthetic contact systems, two detached systems, and both semi-detached donors) found 0.023–0.542% median-normalized flux RMS error across the individual test cases. The worst point differed by 3.35% of normalized flux. For V2612 Oph the four held-mass tests were about 0.06% RMS. These are spot checks, not guarantees outside the tested settings. The caption explicitly states that the light-curve mass is held. RV overlays and exact PHOEBE still use the entered mass; fit, residual statistics, and export do not use the dashed curve.
