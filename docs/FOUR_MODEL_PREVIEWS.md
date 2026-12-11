# Five preview choices in PHOEBE Lab v0.3.0-dev

Open the development notebook, choose **Runtime → Run all**, and use **Preview model** above the light curve. **Classic PHOEBE** starts the workbench with the v0.2.0 preview and native solver. Choosing a learned model adds a dashed orange curve to the light-curve plot and its residuals to the residual plot. The solid purple curve is native PHOEBE. Switching the selector alone preserves that calculation. Moving the physical controls updates the selected preview. Releasing a slider requests the usual native calculation. Fit statistics, CSV, and scientific figure export use the completed native result.

| Choice | Output | Selected epoch | Whole-curve development RMS |
| --- | --- | ---: | ---: |
| Classic PHOEBE | v0.2.0 geometry-specific previews and native PHOEBE | — | — |
| Dense | Small MLP with 63 Fourier harmonics | 26 | 0.017461 |
| Wide | Wide residual MLP with 63 Fourier harmonics | 37 | 0.016505 |
| Deep | Deeper residual MLP with 63 Fourier harmonics | 34 | 0.015630 |
| Circular | Dense encoder and a periodic convolutional decoder with 512 direct flux outputs | 41 | 0.011763 |

RMS is in units of flux divided by the native orbital median, evaluated on the original native samples of 5,103 development curves. Classic has its own coverage rules. Hot TMAP systems and shallow grazing eclipses were harder for all four learned models. The three Fourier models predicted both eclipses in all 30 targeted eccentric grazing development curves, including 19 where native PHOEBE showed only one. The workbench reports a model as unavailable when it predicts nonpositive or nonfinite flux.

## Inputs and output phase

The four models share the same 103 encoded physical inputs. The browser starts with a frozen vector read from the PHOEBE 2.5.4 bundle for the selected geometry, atmosphere, and mesh quality. It updates the active inputs, Keplerian mass scale and Roche constraints as sliders move. The vectors retain each component’s atmosphere, heating and darkening, plus the mesh, exposure and passband settings. The contact fill-out or the semi-detached donor constraint supplies the corresponding radii. Manual blackbody darkening and TMAP helium abundance remain distinct. The Johnson V model accepts only the physical parameters and numerical settings. Observed flux is used afterward to draw residuals. The frozen scaling comes from the training split.

All four outputs comprise 512 unique orbital phases. Phase zero is superior conjunction. The Fourier basis uses that origin. The circular decoder uses the same phase indices. The adapter rotates the phase-zero vector to an ascending grid from −0.5 through 0.498046875. The chart closes the plotted orbit by repeating the first point at +0.5.

## Reproducibility

The manifest identifies each original checkpoint, inference-only NumPy archive, feature schema, scaler, training manifest, runner and corpus revision by hash. The four checkpoints were selected using development data. The browser loads and verifies each NumPy weight archive once and evaluates it locally. The notebook kernel supplies native PHOEBE curves and fits. The notebook stages the bolometric and Johnson V tables used for hot-primary support. [Model manifest](../site/experiment/four-preview/manifest.json) · [Input schema](../site/experiment/four-preview/features.json) · [Classic workbench](https://github.com/paulnord/phoebe-lab-preview/tree/e0086a3c913610a0473468096a45c13714c55d59) · [Training corpus](https://github.com/paulnord/phoebe-native-corpus/tree/025ceb9ba5ae3dd75df7f15bdc7f09eaa7f976f7)

The maximum absolute differences between the browser outputs and the saved GPU predictions on all 5,103 development curves and all 512 phases were 8.35 × 10⁻⁷ for Dense, 1.08 × 10⁻⁶ for Wide, 9.54 × 10⁻⁷ for Deep and 4.77 × 10⁻⁷ for Circular. Six archived designs check the feature encoding across every geometry and atmosphere. Native and browser Roche constraints agreed within 3.1 × 10⁻¹³ across 1,530 critical-lobe and 552 common-envelope checks. [Browser numerical tests](../tests/browser_forward_numeric.mjs) · [Native settings tests](../tests/test_four_previews.py)

On Cabbage in headless Chromium, the median times from an inclination-slider input to drawing the new light curve were 2.9 ms for Classic, 2.7 ms each for Dense, Wide and Deep, and 4.0 ms for Circular. The previous Colab/Python preview path took about 295 ms in the same test. These are 12 warm edits per choice on the default detached example. First use also requires downloading the weights. The browser test exercises held-slider edits offline, delayed model loads, restoring Classic, and handing the released slider back to native PHOEBE. [Browser regression](../tests/four_preview_browser.py)

The browser kernel is built from the pinned PHOEBE 2.5.4 Roche routines. The build uses binary64 for the two volume quadratures and omits console diagnostics from the numerical module. To rebuild with Clang 21 and the wasm32-wasi libc, C++ headers and compiler runtime, run `python tools/browser_preview/build.py` in the PHOEBE environment, then `python tools/browser_preview/export_settings.py` with the notebook’s tables staged. To reproduce the six input and checkpoint fixtures, run `node tests/browser_forward_numeric.mjs`. [Build script](../tools/browser_preview/build.py) · [PHOEBE 2.5.4 source](https://github.com/phoebe-project/phoebe2/tree/cbbd79cee12296b1fe7eeb0662898450a9567cfd)
