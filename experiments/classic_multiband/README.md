# Classic multiband review candidate

This directory contains an offline candidate for PHOEBE Lab's Classic preview. Johnson V uses the preview from the development notebook's pinned runtime. In each other band, a traditional regression predicts the difference between paired native curves. Inference adds that difference to the Classic V prediction for the requested system. The review branch adds files only under this experiment.

[Short validation and blind-test results](results/SUMMARY.md) · [Results by geometry, including direct-only coverage](results/by-geometry.md) · [Validation decisions](results/validation-decisions.csv) · [Frozen models](models) · [Input pins and exact passband order](inputs/pins.json)

## Predict a curve

Run from this directory with Python, NumPy, SciPy, Playwright and Chromium. The command reads the pinned Classic assets from this checkout. The example contains orbital and stellar controls only. The model returns the 512 phases and relative flux for each requested band, or gives the reason it cannot return a curve.

```sh
python3 predict.py inputs/example-settings.json --band 'Johnson:V' --band 'Cousins:I' --output preview.json
```

Omit `--band` to request the full panel. `--method direct` runs the independent traditional comparator. `--method classic` returns the uncorrected V curve as a band-agnostic comparator. The default for this command is the correction experiment. The notebook continues to open in Classic V.

The manifest order is `Johnson:V`, `Johnson:U`, `Johnson:B`, `SDSS:g`, `SDSS:r`, `Cousins:I`, `GaiaDR3:BP`, `GaiaDR3:RP`, `TESS:T`, `Johnson:J`. Gaia G and Kepler/K2 are unsupported. Each fitted band describes relative shape after division by that band's orbital median. Calibrated colors and flux ratios between bands require a common absolute luminosity calibration.

Inputs include both volume-equivalent radii divided by the orbital semimajor axis, using the constrained radii for semi-detached and contact systems. Supply the donor for semi-detached, the fill-out factor for contact, and the atmosphere, irradiation efficiency and applicable helium abundance for hot systems. Only physical controls exposed to the predictor enter the regression. Variations in the corpus metal abundance, spin, and darkening prescriptions contribute to prediction error. The output includes Classic's confidence tier, flags extrapolated feature values and shows the correction's validation verdict for each relevant sampling region. A missing Classic V curve makes the additive prediction unavailable. The low-mass-ratio contact diagnostic corner was excluded from the source panel. The supported temperature, atmosphere and geometry combinations are limited to the sampled envelopes and the Classic V coverage reported by region.

## Training data and blind evaluation

The native batch contains 8,000 training and 2,000 development systems, with ten complete curves per system. We used the published roles for training and validation. The earlier FFT study had already evaluated harmonic truncations on the development systems. We generated the final test separately with PHOEBE 2.5.4. [Pinned raw batch](https://github.com/paulnord/phoebe-native-corpus/tree/c55e3b5ace11ee742a67e9beff1b92c3b239541e/batches/multiband-10k-20261211) · [Earlier use of development](https://github.com/paulnord/phoebe-native-corpus/tree/c55e3b5ace11ee742a67e9beff1b92c3b239541e/derived/fft-targets/multiband-10k-20261211) · [10,000-system split with all curve IDs](inputs/split.csv.gz)

Each binary, neighborhood, atmosphere sibling and inclination or slider sweep stays in a single role. Before opening fresh test flux, we checked physical coordinates against 52,660 historical index rows, 2,610 subsequent native rows, and additional Classic model runs, reference tracks and kernel centers. The fresh proposal guard also checked every one of the 10,000 multiband settings. It excluded occupied neighborhoods and required an eight-coordinate scaled Chebyshev distance greater than one to earlier settings in the same geometry. The minimum over the full fresh candidate pool was 1.000219. A separate check dropped one of four stellar or orbital controls in turn to detect possible related sweeps. It found zero matches at a log-coordinate tolerance of 0.00001. This evidence supported retaining the deployed V baseline. [Overlap audit](results/overlap-audit.json) · [Frozen fresh design and distances](inputs/fresh-design.json)

The fresh draw used seed 2026121501, an independent scrambled Sobol sequence per stratum, and the original sampling envelopes. There are 40 successful systems apiece in broad detached, contact, each donor geometry, eccentric grazing, broad hot blackbody, broad hot TMAP, M 3-1 blackbody and M 3-1 TMAP. Every success contains a complete ten-band panel. Native refusals consume the next proposal in the same precommitted order. Refusals and accepted IDs are both published. No flux or eclipse metric determined which proposals were accepted. [Frozen proposal order](inputs/fresh-proposals.jsonl.gz) · [Fresh split](inputs/fresh-split.csv.gz) · [Native attempts](results/fresh-attempts.csv) · [Fresh native flux and normalizations](inputs/fresh-native.npz) · [Native input readbacks and per-band IDs](inputs/fresh-metadata.jsonl.gz)

The 512 raw samples run from −0.5 to 0.498046875 with zero at superior conjunction. Every learning target uses the original native binary64 flux divided by its own 512-point median. The phase audit matched all ten bands for 40 training systems to the separately published phase-zero-first float32 targets. Only this cross-check applied the half-orbit rotation. [Alignment receipt](results/phase-alignment.json)

## Models and comparison

The Classic runner loads the geometry-specific assets and calls the pinned workbench selector with physical controls and a synthetic Johnson V dataset. The cold-start path has no observations, fitted scale, previous exact curve or native solver output. It linearly evaluates the returned display curve on the native grid and divides by its own median. Classic's existing coverage checks and abstentions are preserved. [Pinned Classic runtime](https://github.com/paulnord/phoebe-lab-preview/tree/0db1572c453043a95089eaebcd927245bdca7a34) · [Browser runner](classic.py)

The six regression families are detached, contact, each semi-detached donor, hot blackbody and hot TMAP. Ordinary detached includes eccentric grazing. The priors combine projected limb-darkened disc overlap, orbital modulation and irradiation with Planck intensities integrated through the actual energy-weighted filter transmissions. The learned part uses Gaussian kernel ridge regression on whole-curve Fourier coefficients. Contact and semi-detached use cosine harmonics. Detached and hot fits allow sine terms to follow eccentricity and asymmetric curves. The correction's target is the native band minus native V flux. A deterministic band-minus-V geometric prior plus a fitted residual predicts this target. The direct fit learns the native band curve from its own band prior and residual. The direct path takes no V prediction. All newly fitted models are traditional regressions. [Orbit and band priors](geometry.py) · [Regression and inference](regress.py) · [Compiled passband brightness lookup](inputs/brightness.npz) · [Source filter tables and hashes](https://github.com/paulnord/phoebe-native-corpus/blob/c55e3b5ace11ee742a67e9beff1b92c3b239541e/batches/multiband-10k-20261211/provenance/table-manifest.json)

For each geometry and band, validation selected the Gaussian scale, ridge penalty and Fourier order. The correction was tuned on end-to-end error where Classic returned V. A family with zero such cases keeps its prespecified first setting and has insufficient validation coverage. The direct control was tuned over the full validation family. The released correction is the literal sum of normalized Classic V and the learned delta. There is no fit to held-out observations or per-target adjustment after addition. [All tuning trials](results/validation-tuning.json) · [Pre-test selection lock](results/selection-lock.json) · [Git revision published before blind scoring](https://github.com/paulnord/phoebe-lab-preview/commit/a3217c9f683723a92d1615646bfa50b6a47287c8)

Flux RMS weights complete systems equally. Primary and secondary event windows follow their orbital conjunctions, including eccentric secondary timing and the phase seam. The periodic prominence detector requires 0.0001 normalized flux over two adjacent bins. Width is the interpolated full width at half prominence. Width and wrapped timing MAE include matched events only. Depth MAE includes misses and inventions with zero depth for an absent event. These are **photometric** eclipse flags. Smooth tidal or heating minima can resemble shallow eclipses, especially near grazing onset. The native multiband files contain no separate occultation-free continuum. [Event measurement](metrics.py) · [Per-system validation flags](results/validation-curves.csv.gz) · [Per-system fresh-test flags](results/test-curves.csv.gz)

The tables show coverage and use common returned systems for head-to-head comparisons. Available-cohort rows separately score every curve a method returned. The review rule requires at least 20 common validation systems in five neighborhoods, positive lower bounds for gains over both controls in 1,000 paired neighborhood bootstrap resamples, and at most the larger of two events or 2% of conjunctions in excess missed or invented events against either control. The fresh test reuses the validation decisions. [Review rule and scoring](score.py)

## Reproduce

The shipped experiment can score its blind test using only this checkout, including the saved fresh native measurements. Keep Git history available for the Classic runtime tree check. Install NumPy, SciPy and Playwright, then install Playwright's Chromium or set `PHOEBE_CHROMIUM` to its executable. The original browser was Chrome for Testing 159.0.8154.6 with Playwright 1.65.2. The cluster used Python 3.14, SciPy 1.16.3 and one BLAS thread per regression process. [Worker assignments](results/workers.json) · [Software versions](results/software.json)

```sh
export MB_WORK="$PWD/.work"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 lock.py verify
python3 stage.py test
python3 score.py test
python3 report.py
```

For a training replay, use a disposable checkout of the review branch. Fetch the pinned source and its physical input indexes. The alignment script retrieves only one additional derived training shard. The released brightness lookup and frozen fresh inputs are included here.

```sh
export MB_WORK="$PWD/.work"
export MB_CORPUS="$MB_WORK/corpus"
mkdir -p "$MB_WORK"
git clone --filter=blob:none --no-checkout https://github.com/paulnord/phoebe-native-corpus.git "$MB_CORPUS"
git -C "$MB_CORPUS" sparse-checkout set batches/multiband-10k-20261211 manifests batches/v1.2.0-batch/manifests
git -C "$MB_CORPUS" checkout --detach c55e3b5ace11ee742a67e9beff1b92c3b239541e
(cd "$MB_CORPUS/batches/multiband-10k-20261211" && sha256sum --quiet -c SHA256SUMS)
./run.sh
python3 check_package.py
```

The training replay starts with 216 training and 108 validation systems and exercises all 60 band/family files. It checks that a change to V propagates identically through the corrected prediction. The full fit uses 54 correction regressions and 60 direct comparators, including a diagnostic direct V fit. It leaves the Classic V predictor intact. Set `MB_HOSTS=cabbage,boole,ada,somerville` for the original distributed layout. The runner also works on one host. The stored validation metrics are checked before the fresh-test replay. An independent refit reproduced the selected hyperparameters for every correction and direct fit in all 60 model files with a maximum validation flux difference of 3.36 × 10⁻¹⁴. [Independent refit](results/refit-check.json) · [Pilot receipt](results/pilot.json) · [Package replay](results/package-check.json)

To regenerate the native blind inputs, use the published PHOEBE 2.5.4 environment and both pinned table profiles from the corpus. Place the batch's `method/` files at `$MB_NATIVE_ROOT/software/`, the provenance templates and table manifest at `$MB_NATIVE_ROOT/inputs/`, and the matching FITS files at `$MB_NATIVE_ROOT/pb-ordinary/` and `pb-hot/`. The worker verifies the table and driver hashes on startup. Set `MB_NATIVE_PYTHON` to the native interpreter on the worker hosts. The replay below retains a separate local pilot receipt and restores the published receipt for the original model lock. Keep that interpreter's Python import path separate from the browser environment. The six-system native pilot replays every family against all ten archived bands before fresh generation. A single-host replay can use `--hosts local` and `--slots 1`. [Worker fingerprints](results/native-worker-inputs.json) · [Native replay receipt](results/native-pilot.json) · [Worker and checkpoint code](native.py)

```sh
python3 prepare.py
cp results/native-pilot.json "$MB_WORK/published-native-pilot.json"
env -u PYTHONPATH python3 native.py pilot --hosts local
mv results/native-pilot.json "$MB_WORK/local-native-pilot.json"
cp "$MB_WORK/published-native-pilot.json" results/native-pilot.json
env -u PYTHONPATH python3 native.py generate --hosts local --slots 1
python3 pack_fresh.py
python3 stage.py test
python3 score.py test
```

The proposal generator is included for reproducing the Sobol draw. It uses the `batches/v1.2.0-batch/expansion/software` and `plan` directories at the earlier corpus revision named in the pins. Set `MB_ARCHIVE` to that checkout and run `fresh_design.py` with the native interpreter. The frozen design and its ordered reserves are sufficient to replay the simulations directly. [Proposal generator](fresh_design.py) · [Table extraction](responses.py)
