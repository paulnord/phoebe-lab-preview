# Kepler catalog-guided preview expansion

This updates **display-only** previews in the Fit and Timing Colab workbench. Existing validated paths retain priority. Missing previews can use a fuzzy red approximation that uses the entered temperature and mass, not the old reference values. On slider release the workbench still computes with the native Colab engine. The approximation is not used for fitting or export. Temperature ratio entry widened from 0.50–1.14 to 0.40–1.40; both fractional-radius minima are now 0.015. Widening entry does not imply every combination is trained or in the native atmosphere grid.

## Coverage against the Cabbage first pass

The supplied run has 2,920 orbital ephemerides (2,907 KICs), of which 2,824 produced a scored first-pass shape. The following is a **parameter admission audit**, not a claim that the fitted parameters are correct. Mapping uses the selected geometry, circular secondary donor and 0.2 contact fill-out assumptions from the run, Roche distortion, heating off, and 1.2 solar masses where no in-range SB2 conditional estimate is available. Prior counts use the ordinary released router with no pre-existing exact curve or dataset-specific metadata, and require no physics omitted. The old UI's control limits also count as exclusions. New counts include old paths, new limits, and the new red path.

| First-pass geometry | Scored | Prior preview | Updated preview | Gain |
|---|---:|---:|---:|---:|
| Detached, Roche tides | 888 | 0 | 580 | +580 |
| Contact | 1,513 | 337 | 514 | +177 |
| Secondary-donor semi-detached | 423 | 22 | 58 | +36 |
| **Total** | **2,824** | **359** | **1,152** | **+793** |

Temperature ratio was the most frequent old slider exclusion: 190 detached, 592 contact, and 221 semi-detached rows. Other significant holes were the free-star radius in semi-detached cases, the fixed stellar scale for old detached/contact models, and the joint geometry of small or eccentric detached systems when tides were selected. Expanded models do not imply support for irradiation, primary-donor semi-detached parameter combinations beyond prior models, the long-period contact tail, spot physics, or atmosphere-grid failures. Both semi-detached donor choices remain available in the workbench. The new model addresses **only the secondary donor**, since Cabbage used only that donor.

## Scientific validation

Fit data are synthesized by **native PHOEBE 2.5.4, Johnson V**, on 129 phase samples from the workbench's own geometry/atmosphere physics, with higher mesh resolution for tests. Catalog solutions are used for learning where to simulate, never as authoritative geometries, absolute masses, or training flux. The Cabbage fit uses Kepler-band blackbody flux with exposure integration; these validations measure the workbench preview relative to the workbench native curve, **not against Kepler photometry**. Compared curve shapes use independent median normalization. The residual uses a spherical eclipse calculation as a baseline and learns the remaining shape from native synthetic curves. Red requires joint support in the feature space, physical consistency, and a broad atmosphere screen. A red curve is not an error bound for individual stars.

KIC identity partitions training, tuning and held-out design groups. Training augments joint ranges rather than simply duplicating common assumed q and fill-out values. A separately seeded synthetic secondary-donor validation supplement increases the small original native-finite test set. Supplemental cases were not used for training or model selection.

| Mode | Native attempts | Finite | Displayed / finite holdouts | 95th-percentile flux RMS | Worst sampled phase |
|---|---:|---:|---:|---:|---:|
| Detached, spherical | 102 | 82 | 20 / 27 | 0.15% | 0.80% |
| Detached, Roche tides | 156 | 130 | 21 / 26 | 0.39% | 1.77% |
| Contact | 154 | 143 | 26 / 30 | 0.21% | 0.56% |
| Secondary-donor semi-detached | 176 | 130 | 24 / 46 | 0.66% | 2.55% |

There were 485 finite curves out of 588 attempts; atmosphere extrapolation was the dominant failure. The semi-detached row combines 10 of 16 original KIC holdouts and 14 of 30 supplementary synthetic holdouts. Inclination sweeps on separate KICs gave 13 measurable admitted pairs across the three Roche modes; median response cosine exceeded 0.998 in each. All results are finite-sample measurements at the model phase grid; narrow unresolved features and deviations from assumed physics remain possible.

## What the catalog fit does and does not establish

- The fit selected a contact shape on 1,513 ephemerides, but 1,121 of those solutions had inclination below 40 degrees, 810 below 15 degrees, and 1,488 used an assumed mass ratio. This is not a reliable count of contact binaries. Long periods and low amplitudes can let a contact model resemble an almost constant light curve.
- 835 of 2,824 first-pass choices beat the held-out Fourier fit, and only 77 escaped all of the run's poor-fit criteria. The latter are stringent, not a declaration that the remaining data are bad. Spectroscopy, eclipse coverage and better physical models matter much more than extending the sliders to extreme solutions.
- KIC 6312521 is a useful example: the workbench now previews its published-style detached solution with non-reference temperature and small radii. Ten independent checks across ±2° in inclination, with and without Roche tides, gave at most 0.204% flux RMS and 1.05% at a sampled phase. The Cabbage choice for that target was a poorly fitting secondary-donor semi-detached solution, which would put the secondary near 2,322 K; it is not a target for extending this Johnson V approximation.
- KIC 9164694 illustrates a different limitation: a photometric contact fit used q=0.65, whereas the two published RV epochs suggest about 0.20. A quick preview cannot resolve that disagreement. The previously available unheated rough contact preview remains; the new model does not synthesize irradiation.

## Reproduction

From repository root with native PHOEBE 2.5.4, numpy, scipy and Node. Use the supplied Cabbage `summary.csv`; it is not distributed in this repository.

```sh
python experiments/cabbage_ranges/design.py /path/to/summary.csv runs/cabbage
node experiments/cabbage_ranges/baseline.mjs <runs/cabbage/catalog.json >runs/cabbage/baseline.json
python experiments/cabbage_ranges/simulate.py runs/cabbage --workers 7
python experiments/cabbage_ranges/supplement.py runs/cabbage-supplement
python experiments/cabbage_ranges/simulate.py runs/cabbage-supplement --workers 7
OPENBLAS_NUM_THREADS=1 python experiments/cabbage_ranges/fit.py runs/cabbage --supplement runs/cabbage-supplement
python experiments/cabbage_ranges/report.py runs/cabbage
node tests/cabbage_range_predict.mjs
python tests/cabbage_range_browser.py
```

### Narrow eclipses between phase nodes

For the fuzzy red catalog preview of unheated, compact, detached systems, an
orbital geometry check now locates short eclipse windows and inserts display
points near contact and closest projected approach. The original 129 flux
samples are kept exactly. The added detail comes from the existing spherical
baseline, with the learned correction interpolated between those samples; it
does not expand training coverage or change native Compute or Fit. For Roche
previews the approximation is limited to systems well inside both lobes.

The reproducible check, `python experiments/cabbage_ranges/eclipse_check.py`,
compares against locally dense, 1,500-triangle native PHOEBE. It keeps the same
uniform sampling for median normalization, and checks both spherical and Roche
options across five configurations. In the challenge whose secondary eclipse
was missed entirely, native spherical PHOEBE gave a 3.31% dip; the guide's depth
differed by 0.11 percentage points. In the grazing Roche challenge the guide's
error was 0.22 percentage points for a 0.71% dip. These are test cases, not a
guaranteed accuracy; use native PHOEBE for quantitative depths.

### KIC 9164694-like primary donor

A separate local model covers an unheated, circular **primary-donor** semi-detached trial around the user-entered KIC 9164694 settings. The secondary remains below its lobe (free radius no greater than 96% of the estimated lobe radius). The training box is 81–90° inclination, 0.20–0.32 mass ratio, 0.200–0.244 secondary radius/separation, 0.73–0.94 temperature ratio, 0.90–1.35 day period, 0.75–1.18 solar masses for the primary, and 5450–7200 K primary temperature. Nearest-training-point and atmosphere guards also apply, so these are not independent guarantees at every combination. The new path is fuzzy red and does not fit, export, or reclassify the binary. It omits spots and third light, as does the corresponding native workbench trial.

Native PHOEBE Johnson V supplies the synthetic curves. The reported setting, neighboring one-slider changes, and additional joint parameter points are held out from training and tuning. The dense comparison checks the rendered 129-node preview between sample positions against three independent 513-phase native calculations at 1800 requested triangles. This is preview-versus-native validation, not a comparison with the observed Kepler flux.

```sh
python experiments/cabbage_ranges/primary_donor.py runs/primary-donor
python experiments/cabbage_ranges/simulate.py runs/primary-donor --workers 3
python experiments/cabbage_ranges/primary_donor.py runs/primary-donor --output site/experiment/primary-donor-neighborhood.json
python experiments/cabbage_ranges/primary_donor_dense.py > runs/primary-donor/dense.json
node experiments/cabbage_ranges/primary_donor_check.mjs runs/primary-donor/dense.json
node tests/primary_donor_preview.mjs
```

All 110 simulations were finite (64 training, 16 tuning, 30 holdouts). The preview admitted all 30 holdouts with worst curve RMS 0.092% of normalized flux and worst sampled error 0.171 percentage points against the 129-phase checks. Against the three dense native curves, worst RMS was 0.364% of normalized flux and maximum eclipse depth discrepancy was 0.447 percentage points. Chromium also verified that an imported session uses fuzzy red during a slider drag and routes the released parameters to the native Colab bridge (a deterministic backend probe, not hosted Colab).

### Warmer primary-donor neighborhood

The 8,570 K trial at 90°, q = 0.22 and R₂/a = 0.241 is outside the original
temperature envelope. A separate fit adds support near it while retaining
the cooler coefficients. Where both models pass their checks, the preview
blends smoothly over 6,950–7,200 K. The new design spans 6,950–9,800 K,
82–90°, q = 0.205–0.29, R₂/a = 0.214–0.249, T₂/T₁ = 0.70–0.89,
0.93–1.32 days and 0.74–1.12 solar masses. These are design bounds, not a
promise of coverage at every combination. Roche, atmosphere, and
nearest-training-point checks remain active. Heating remains out of scope.
The exact trial and slider neighbors are withheld from training.

```sh
python experiments/cabbage_ranges/primary_donor.py runs/warm-donor --warm
python experiments/cabbage_ranges/simulate.py runs/warm-donor --workers 3
python experiments/cabbage_ranges/primary_donor.py runs/warm-donor --warm --output runs/warm-donor/warm.json
python -c 'import json,pathlib; p=pathlib.Path("site/experiment/primary-donor-neighborhood.json"); d=json.loads(p.read_text()); d["warmPrimaryDonor"]=json.loads(pathlib.Path("runs/warm-donor/warm.json").read_text()); p.write_text(json.dumps(d,separators=(",",":"))+"\n")'
python experiments/cabbage_ranges/primary_donor_dense.py --warm > runs/warm-donor/dense.json
node experiments/cabbage_ranges/primary_donor_check.mjs runs/warm-donor/dense.json
node tests/primary_donor_preview.mjs
python tests/primary_donor_preview_browser.py --warm
```

All 107 native simulations were finite (63 training, 16 tuning, 28 held out).
The preview covered 26 of the 28 holdouts; worst curve RMS was 0.126% of
normalized flux on their 129-phase grids. Against independent 513-phase
native curves at 1,800 requested triangles (the anchor, a lowered inclination,
a warmer setting, and a point in the overlap), worst RMS was 0.242% and worst
eclipse-depth discrepancy was 0.227 percentage points. These errors compare
the preview to native Johnson V, not to observations. Chromium verified the
warm and cool session imports, fuzzy red preview, and native-bridge handoff.

### Exploratory blackbody training for wider coverage

This display-only fallback uses Johnson V native Roche curves with blackbody
intensities and a fixed linear limb-darkening coefficient of 0.5. It is never
used as an exact fit, atmosphere prediction, or classification. The existing
preview models take priority; native Compute and Fit are unchanged.

The design samples circular, unheated contact systems with periods 0.22–3 days
and inclinations 0–40°, and circular secondary-donor semi-detached systems at
0.6–15 days and 40–72°. Temperature, temperature ratio, mass, mass ratio and
fill-out or free-star radius also vary. Strict geometry, parameter and nearest
training point checks are retained. The catalog provides coordinates, not
training fluxes or reliable absolute masses.

An initial fit was rejected on amplitude accuracy. The revised fit selects
its regularization, flux basis and optional sin²(inclination) response on the
tuning partition only. A fresh sample excluded every KIC used before,
including the initial test and feasibility samples. On the 52 fresh cases,
the rendered JS guides covered 25/26 contact and 26/26 semi-detached.
Against native blackbody references, the 95th percentile curve-wide RMS
was 0.234% and 0.503% of normalized flux, respectively. These are not errors
relative to Kepler observations or atmosphere-table curves. Measurable
inclination sweeps on the first, unused-for-fitting test sample moved in the
correct direction in all 13 compared pairs.

On the 3,823 successful archive trials the release adds 408 contact and 422
semi-detached guides. Coverage rises from 1,262 to 2,092 (33.0% to 54.7%).
All 1,262 previous previews retain identical flux arrays. Counts measure
admission to a preview at the mapped parameters, not the accuracy of the
catalog fit or guaranteed accuracy at every point in those ranges.

```sh
mkdir -p runs/broad
python experiments/cabbage_ranges/prepare_first_pass_trials.py archive.zip runs/broad/rows.json
node experiments/cabbage_ranges/audit66.mjs <runs/broad/rows.json >runs/broad/coverage.json
python experiments/cabbage_ranges/broad_preview_pilot.py runs/broad design
python experiments/cabbage_ranges/broad_preview_pilot.py runs/broad independent
python experiments/cabbage_ranges/broad_preview_pilot.py runs/broad run --workers 3
python experiments/cabbage_ranges/broad_preview_pilot.py runs/broad/second run --workers 3
OPENBLAS_NUM_THREADS=1 python experiments/cabbage_ranges/fit_broad_preview.py runs/broad
```

### Long-period contact trial guides

The low-inclination branch adds a separate circular, unheated contact guide
for periods 3–100 days and inclinations 0–40°. It illustrates the synthetic
Roche trial; it is not evidence that observed long-period systems are contact
binaries. The app labels this separately, retains the input and geometry
guards, and preserves all previous guide priorities and native calculations.

The pilot synthesized 160 Johnson V blackbody Roche curves and 12 additional
inclination probes. Its KIC-disjoint splits used 104 training, 22 tuning, and
34 test cases. The final guide covered 32/34 test cases. The 95th-percentile
curve RMS was 0.085% normalized flux and the 95th-percentile worst-phase
error was 0.173 percentage points, against the blackbody computation only.
All seven measurable admitted inclination comparisons moved in the correct
direction; this does not guarantee the amplitude of each slider change.

The full 3,823-trial audit rose from 2,092 to 2,651 admitted previews
(54.7% to 69.3%). It added 559 long-period contact trials, left all 2,092
previous flux arrays identical, and admitted no cases blocked by prior input
or geometry checks.

```sh
mkdir -p runs/long-contact
python experiments/cabbage_ranges/prepare_first_pass_trials.py archive.zip runs/long-contact/rows.json
node experiments/cabbage_ranges/audit66.mjs --blackbody <runs/long-contact/rows.json >runs/long-contact/coverage.json
python experiments/cabbage_ranges/long_contact_pilot.py runs/long-contact design
python experiments/cabbage_ranges/long_contact_pilot.py runs/long-contact run --workers 3
python experiments/cabbage_ranges/long_contact_pilot.py runs/long-contact/sweeps run --workers 1
OPENBLAS_NUM_THREADS=1 python experiments/cabbage_ranges/long_contact_pilot.py runs/long-contact fit
python experiments/cabbage_ranges/check_broad_sliders.py runs/long-contact
```
