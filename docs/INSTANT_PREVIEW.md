# How Instant Preview works

Instant Preview uses fast approximations trained on PHOEBE simulations to show
how the light curve changes as you move the sliders. The browser takes the
**whole vector of current settings** and estimates **one normalized light
curve**. It is a forward prediction, not a fit to telescope observations.
The preview cannot supply authoritative residuals, fit statistics, or
scientific exports. In Colab those come from the current completed native
PHOEBE calculation.

This document describes the v0.2.0 development implementation at source
commit `3e7489de426f5b5915bee980dde68a65dc308f0f`. Later model integrations may
change the selector or the frozen artifacts.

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
