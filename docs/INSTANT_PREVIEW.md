# How Instant Preview works

Instant Preview uses fast approximations trained on PHOEBE simulations to show
how the light curve changes as you move the sliders. The browser takes the
**whole vector of current settings** and estimates **one normalized light
curve**. It is a forward prediction, not a fit to telescope observations.
The preview cannot supply authoritative residuals, fit statistics, or
scientific exports. In Colab those come from the current completed native
PHOEBE calculation.

## New filters in the development notebook

See the [2MASS and INT/WFC i scorecard](filters-20261216/infrared/README.md) for J, H, Ks and INT/WFC i. Johnson J is separate. Version 0.2.6 opens with Direct in all 21 filters. Eligible eccentric detached CK2004 systems also use the [grazing correction](GRAZING_MESH.md). For Cousins R and SDSS u, i and z, [the scorecard](filters-20261216/optical/README.md) lists each supported geometry and atmosphere. The Instant preview selector disables methods that failed validation. If both methods are unavailable, release the slider for the native curve. A valid Classic V curve is required for Classic + Δ. Direct is independent of Classic.

### Ou 5

Select a single-instrument WFC example. An inclination edit with the remaining parameters at their starting values uses [native samples](filters-20261216/ou5.md) specific to the preset and current band. A different filter preserves the original observations. The browser fetches one 252 kB file per selected passband. The full native model computes the final residuals using the logged exposure times. The general Direct and Classic + Δ methods are unavailable for these three specialized models.

## Thirteen-passband previews in Dev 0.2.0

In the [development notebook](../notebooks/PHOEBE-Lab-Hot-Primary-Dev.ipynb),
use **Surface physics → Model passband** to select Johnson V, U, B or J,
SDSS g or r, Cousins I, Gaia DR3 BP, RP or G, TESS, OGLE-IV I or Kepler/K2. The observation filter
stays fixed. **Instant preview** selects the estimate shown during a drag.

- **Classic V** was the opening preview in 0.2.0. In other bands **Classic + Δ**
  adds a learned band difference to a Classic V prediction. When Classic
  cannot supply a curve, the workbench offers **Direct** as a manual choice.
- **Direct** predicts the chosen band independently, including Johnson V.
  Changing preview methods keeps an existing exact result and updates the
  displayed RMS difference without refitting.
- Both new methods are experimental and shown in red. In the first ten-band study, 45 of
  81 band and geometry combinations had too few paired examples and 36 did
  not establish a gain over both controls. On the independent test, Classic V
  returned 119 of 360 systems. The correction beat both controls in seven
  of nine bands on those systems. [Validation and blind test](https://github.com/paulnord/phoebe-lab-preview/blob/395148bebcc23737ec2c8a2f627355488adea456/experiments/classic_multiband/results/SUMMARY.md)

The six model families cover detached, contact, both semi-detached donors,
hot blackbody and hot TMAP systems. The browser computes constrained radii
from the Roche geometry. Each band uses its own orbital median on the
original 512 phases from −0.5 through 0.498046875. The plot repeats the first
point to close the orbit. These curves describe relative shape only. They
cannot establish absolute colors. The browser applies the observation scale
only after prediction.

The pinned workbench includes the [frozen NumPy files](../site/experiment/classic-multiband/manifest.json)
and verifies each file before use. On release, native PHOEBE loads any missing
filter table from the PHOEBE service and calculates the selected band.
The exact result records the table fingerprint. A failed calculation leaves
scientific exports disabled. The new survey filters require verified full CK2004, blackbody and TMAP-sdO tables.

### Direct across 13 filters

The [13-filter update](DIRECT_13.md) compares Direct with the previous Dev build.
Each selected kernel scales its 17 inputs before calculating the Gaussian distance.
Classic V and the band corrections keep their original coefficients. The
[earlier heating experiment](DIRECT_HEATING.md) describes the phase model
for hot primaries with a CK2004 companion. The new manifest identifies which
filters and atmospheres have a heating model. All models use separate checksums.

### Survey examples

[Native survey corpus](https://github.com/paulnord/phoebe-native-corpus/tree/f0dc9b85c843e301eb0e2e58f355b855498c5893/batches/survey3-20261215) · [Validation and fresh test](https://github.com/paulnord/phoebe-lab-preview/blob/75ebf6cf9e73981509393300a840dd1b53616c3f/experiments/survey3/results/SUMMARY.md)

- **Th 3-15** opens the OGLE-IV I series in its original two-blackbody model. The two K2 Campaign 11 segments remain observations only. The K2 aperture dilution and exposure integration have not been modeled.
- **PHR J1040−5417** opens Gaia DR3 G with the original two-blackbody model. Neither two-blackbody preset is in the training set. Select **Companion atmosphere → CK2004** under **Surface physics** to change the physics explicitly and try a trained preview. PHR has a native solution at its starting settings. Th 3-15 exceeds the CK2004 extrapolation limit at its starting secondary temperature. The Lab reports the refusal and disables native export.
- **KIC 4544587** opens in Kepler for folded, unfolded and tuned configurations. The [Kepler Data Characteristics Handbook](https://archive.stsci.edu/kepler/manuals/Data_Characteristics.pdf#page=10) describes 270 frames per long cadence. We approximate the complete window by a centered 1,765.5-second boxcar. This ignores the short readout gaps between frames. The code integrates a periodic linear interpolation, using the current period for each trial. It averages the preview after adding the signed correction and averages the instantaneous native samples before scaling to observations. It applies the same window to fit residuals and the native CSV. Imported Kepler or K2 light curves without exposure metadata use instantaneous predictions.
- The filter selector keeps stellar and orbital values fixed. The data label stays attached to its original band. Switching the model filter invalidates the previous result and suppresses cross-filter fitting. The independent Direct option remains available when Classic declines. No secondary filter or V fallback is used for native failures.

To rebuild the bundle, fetch both review revisions and the Classic revision listed in
the manifest and run `python tools/package_classic_multiband.py`. The
[Roche kernel source](https://github.com/paulnord/phoebe-lab-preview/tree/0db1572c453043a95089eaebcd927245bdca7a34/tools/browser_preview)
and [training and staging instructions](https://github.com/paulnord/phoebe-lab-preview/tree/395148bebcc23737ec2c8a2f627355488adea456/experiments/classic_multiband)
are pinned. Run `python tests/multiband_browser.py` with Playwright,
`python tests/multiband_native.py` with native PHOEBE 2.5.4 and the two
startup tables, and `python tests/multiband_parity.py REVIEW_DIR MB_WORK/full/test`
for each of the two staged review experiments. These checks compare all 512 samples and abstentions. Also run `python tests/survey_native.py` and `node tests/survey_cadence.mjs` for the observed examples.

The remaining sections describe the Classic V models originally documented
at commit `3e7489de426f5b5915bee980dde68a65dc308f0f`.

## Fourier-based contact and semi-detached models

1. **Generate references.** Sample binary parameters and compute native
   PHOEBE 2.5.4 Johnson V light curves. The core contact model varies
   inclination, mass ratio q = M₂/M₁, temperature ratio T₂/T₁, and envelope
   fill-out. The semi-detached model has separately trained primary-donor
   and secondary-donor versions. The donor fills its Roche lobe, and the
   free star's volume radius is expressed as a fraction of its own
   Roche-lobe radius. The core models assume a circular, synchronous orbit
   without irradiation and fixed period, primary mass and temperature.
   Broader models have separate support rules.
2. **Represent each reference curve.** Fit a constant and cosine harmonics
   to the normalized native flux samples by linear least squares. This is
   not an FFT. Cosines suffice here because these modeled curves are
   symmetric under phase reversal about eclipse phase zero. The two
   eclipses can still have different depths. The contact v2 model uses
   49 coefficients: a constant plus 48 harmonics.
3. **Train the map from settings to coefficients.** Scale each input
   coordinate to the training bounds. For training vectors xᵢ, form the
   Gaussian matrix Kᵢⱼ = exp(−γ‖xᵢ−xⱼ‖²). With one row of Fourier
   coefficients per training system in C, solve `(K + λI)W = C`. At new
   settings x, calculate `c(x) = k(x)W`, where k(x) contains the Gaussian
   values relative to the training systems. Tune γ and λ on independent
   systems. This is Gaussian kernel ridge regression, not a neural
   network or a weighted average of the original curves. A coefficient
   depends on the settings jointly, not on a single slider.
4. **Draw the preview.** Evaluate the predicted cosine series on a phase
   grid and normalize the reconstructed curve. The saved model holds the
   scaled centers, weights, harmonics, and support rules; the browser
   doesn't need to run PHOEBE or retrain anything while dragging.

Sources: [contact trainer](../experiments/contact/train_contact_v2.py),
[contact browser predictor](../site/experiment/contact-predict.mjs),
[semi-detached trainer](../experiments/semi_detached/train_semi.py), and
[semi-detached browser predictor](../site/experiment/semi-predict.mjs).

## Other preview models and how they are chosen

The [workbench selector](../site/assets/app.js) checks the active dataset
and physics, asks the applicable models whether they support the full
parameter combination, and uses their results in a defined order. It is
not one global neural network or a universal Fourier fit.

| Region | What the preview does |
| --- | --- |
| **Detached** | Several methods coexist. One computes limb-darkened disc overlap along an orbit and uses a small neural network for a phase-by-phase correction. Other paths interpolate saved native curves or surface-minus-sphere corrections. Eccentric Fourier representations can use sines as well as cosines. See the [orbital predictor](../site/experiment/joint_predict.mjs) and [surface interpolation](../site/experiment/surface_predict.mjs). |
| **Broader ordinary binaries** | A geometric baseline estimates eclipses, ellipsoidal modulation, and heating. Gaussian regression predicts coefficients of learned residual components, not Fourier coefficients, and adds the resulting correction to the baseline. At this revision the broad fallback is a red guide and does not replace a good existing preview. See the [residual model](../site/experiment/ordinary/model.mjs) and [locked selector](../site/experiment/ordinary/selection-lock.json). |
| **Hot primaries** | A target-specific polynomial can provide a local approximation at matched settings. The wider model uses an affine trend with Gaussian corrections for a cosine continuum and separate eclipse-shape parameters; projected overlap determines the eclipse geometry. Blackbody and TMAP have separate models. Selection also checks passband fingerprints and native atmosphere support. An observations-only dataset without a matched passband does not acquire a substitute modeled curve. See the [local predictor](../site/assets/hot-local-preview.mjs), [wide model](../site/experiment/hot-wide/wide-hot.mjs), and [wide support guard](../site/experiment/hot-wide/preview.mjs). |

## Validation and interpretation

Keep all phases of one binary in the same split. Contact v2 used 384
training, 96 tuning, and 128 held-out physical systems. Each semi-detached
donor used 192/48/64. The wide hot-primary candidate used 2,400 training
curves and 600 initial held-out curves, followed by a fresh validation
pass. These counts describe specific artifacts, not a single training
set for the entire Lab.

Measure normalized-flux error over the orbit and compare how the reference
and preview respond to nearby slider settings. Check eclipse occurrence,
depth, width, and timing separately; a low full-orbit RMS can hide a
missed or invented eclipse. Keep native atmosphere refusals separate from
geometrically unphysical inputs. Keep trial parameter recovery separate
from verification that the forward approximation is accurate.

**Green** means locally tested coverage; **yellow** means caution at a
boundary, sparse region, or with another documented limitation;
**red** is an unvalidated guide. These are coverage labels, not statistical
confidence intervals. A predictor can return no curve. Native PHOEBE
remains authoritative when it accepts the settings.

Reports: [contact v2](../experiments/contact/REPORT_V2.md),
[semi-detached](../experiments/semi_detached/REPORT.md),
[wide hot-primary](../site/experiment/hot-wide/validation.json), and
[ordinary-binary sealed comparison](ordinary-binary-sealed-comparison.pdf)
(the latter reports a historical candidate, not a guarantee for this dev selector).

## Reproducing or replacing an artifact

1. Check out the exact app revision under test. Record PHOEBE and numerical
   library versions, passband names and SHA-256 fingerprints, the complete
   parameter ranges and fixed settings, sampling seeds, orbit phase
   convention, normalization, phase count, and mesh policy. Record
   native failures and any retries rather than treating them as training curves.
2. For the core Fourier models, follow the
   [contact](../experiments/contact/README.md) and
   [semi-detached](../experiments/semi_detached/README.md) recipes. Those
   scripts generate the references, train with the documented splits, and
   write browser artifacts. Do not train on the menu examples.
3. To replay the current broad models, use the committed compressed
   coefficient files alongside their [ordinary selector](../site/experiment/ordinary/preview.mjs)
   or [hot support policy](../site/experiment/hot-wide/preview.mjs).
   The deployed artifacts and these reports allow browser replay; they are
   not a complete raw training archive for the broader models. For a full
   retrain, preserve and retrieve the corresponding generation scripts,
   accepted and refused inputs, frozen splits, and passband tables. The
   [native Colab runtime notes](../COLAB_NATIVE_RUNTIME.md) document the
   separate authoritative engine.
4. Check the frozen predictors before doing any expensive retraining:

   ```sh
   node tests/contact_predict.mjs
   node tests/semi_predict.mjs
   node tests/hot_wide_preview.mjs
   ```

   With a Playwright/Chromium setup, also run
   `python tests/ordinary_preview_browser.py` and
   `python tests/hot_wide_preview_browser.py` for routing and fallback
   behavior. Compare a replacement to the previous build on the **same**
   held-out inputs, including grazing onset, native refusals, and routes
   that previously passed. Preserve those baselines.
5. Commit source, model data, support rules, and validation together. If
   the runtime app changes, repin the
   [dev notebook](../notebooks/PHOEBE-Lab-Hot-Primary-Dev.ipynb) to the
   new **app source commit**, not to a notebook-only or documentation-only
   commit. Recheck the browser and the managed Colab launch separately.
