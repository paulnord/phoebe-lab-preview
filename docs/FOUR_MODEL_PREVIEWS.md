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

The four models share the same 103 encoded physical inputs. The adapter reads the configured PHOEBE 2.5.4 bundle, including the two resulting radii, mass scale, atmosphere, heating, darkening, mesh, exposure and passband settings. The contact fill-out or the semi-detached donor constraint supplies the corresponding radii. Manual blackbody darkening and TMAP helium abundance remain distinct. The Johnson V model accepts only the physical parameters and numerical settings. Observed flux is used afterward to draw residuals. The frozen scaling comes from the training split.

All four outputs comprise 512 unique orbital phases. Phase zero is superior conjunction. The Fourier basis uses that origin. The circular decoder uses the same phase indices. The adapter rotates the phase-zero vector to an ascending grid from −0.5 through 0.498046875. The chart closes the plotted orbit by repeating the first point at +0.5.

## Reproducibility

The manifest identifies each original checkpoint, inference-only NumPy archive, feature schema, scaler, training manifest, runner and corpus revision by hash. The four checkpoints were selected using development data. Runtime inference requires NumPy and the Lab's native PHOEBE installation. The notebook stages the bolometric and Johnson V tables used for hot-primary support. [Model manifest](../site/experiment/four-preview/manifest.json) · [Input schema](../site/experiment/four-preview/features.json) · [Classic workbench](https://github.com/paulnord/phoebe-lab-preview/tree/084cb75438aa479a5407630ec4a3be5fbe4f50c0) · [Training corpus](https://github.com/paulnord/phoebe-native-corpus/tree/025ceb9ba5ae3dd75df7f15bdc7f09eaa7f976f7)

On Cabbage, the maximum pointwise differences between the exported models and their saved GPU development predictions were 5.97 × 10⁻⁷ (Dense), 4.77 × 10⁻⁷ (Wide and Deep), and 3.58 × 10⁻⁷ (Circular) over all 5,103 curves and all 512 output phases. Six archived development designs also check the live settings adapter across the supported geometries and atmospheres. Nine native reference phases per case agreed exactly with v0.2.0 on the same host. The browser test covers the five choices, switching while a response is in flight, restoring Classic, and keeping native export available. [Settings and checkpoint tests](../tests/test_four_previews.py) · [Browser test](../tests/four_preview_browser.py)
