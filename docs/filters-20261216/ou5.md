# Trying different passbands on Ou 5

Choose **Examples → Hot compact binaries → Ou 5** and load **INT/WFC g**, **r** or **i**. To compare a different model band, select **Surface physics → Model passband**. The observed passband, individual exposures and heating efficiency stay fixed. To change the actual data, load another WFC example. The mixed-instrument examples open separately with approximate SDSS comparisons.

## What the preview shows

In 0.2.6, keep the observed and model filters the same for an **experimental local preview**. Try 82.2° and move the secondary radius one step. The preview follows both changes together. Release for native PHOEBE. Use native results for eclipse timing, depth, widths and residuals.

| Control | Instant range in the matching WFC filter |
|---|---|
| Inclination | 77.1° to 87.1° |
| Primary and secondary radii divided by separation | Initial values ±0.006 and ±0.010, respectively |
| Primary mass and mass ratio | 0.42 to 0.58 solar masses and 0.41 to 0.51 |
| Primary temperature and temperature ratio | 63,200 to 71,200 K and initial ratio ±0.008 |
| Period | Initial value ±0.01 day |
| Heating and log helium fraction | Initial heating ±0.15 up to 1, log helium fraction −1.17 to −0.77 |
| Eccentricity | 0 to 0.006, with adjustable periastron angle |

Keep tides, irradiation, TMAP sdO and CK2004 enabled. The preview checks the detached geometry. The native calculation has its own physics and atmosphere limits. If a control exceeds the interpolation range, release the slider to calculate.

The [grid builder](../../tools/build_ou5_responses.py) adds 245 PHOEBE curves for each matched filter. It uses the live 600-triangle mesh around each control setting. The browser interpolates the inclination track, then combines local changes in log flux with quadratic interpolation along each parameter. Eccentricity uses its sine and cosine components relative to the periastron angle. This approximation omits interactions among those changes. Neither the measurements nor their uncertainties enter the grid. The browser downloads one file per model filter on demand, 753,664 bytes for each WFC band and 251,904 bytes for the other bands.

- With a different model filter, each preset has 41 angles spanning 79.1°–85.1°. The spacing is 0.1° within one degree of the starting value and 0.2° farther out. Between samples the legend shows the actual sampled angle. Other physical edits in that comparison require native PHOEBE.
- The [native samples](https://github.com/paulnord/phoebe-native-corpus/tree/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216) use 512 phases per orbit with a target of 600 triangles per star. The three matching starting curves reuse the [original high-resolution archive](../../site/engine/ou5/manifest.json). The [browser manifest](../../site/experiment/ou5/manifest.json) lists per-file checksums, the response and detector weighting, and the floating-point storage error.
- The preview trace is instantaneous. For the comparison the browser integrates the periodic linear segments across each exposure. A single weighted magnitude offset uses the points outside eclipse. The completed model uses the recorded exposure lengths with Gauss–Legendre integration. Only completed native calculations supply exported curve data and fit statistics.
- The three heated models use efficiencies of 0.67, 0.78 and 0.97. Filter changes do not adjust those values. A cross-filter overlay compares shapes only. Automatic fitting remains disabled for hot primaries. The generic Direct and Classic + Δ scorecards cover other physics and do not validate these Ou 5 presets.

The [Chromium asset check](../../tests/ou5_assets_browser.py) exercised all 2,829 model and preset combinations, including the three reused starting samples. Each file loaded only once per session. The same check exercises another 300 combinations of slider settings in the three matching bands. The [live browser check](../../tests/ou5_browser.py) covers the native handoff, model and parameter exports, a different model band and isolation of the mixed-instrument data.

## Matched-filter checks in 0.2.6

The [independent check](../../tools/check_ou5_responses.py) compared the frozen browser predictions with 36 additional PHOEBE settings per WFC band. The first 12 test small adjustments, and the other 24 change several parameters together. Both curves are divided by their own median flux. Each RMS uses all 512 phase samples. These percentages describe agreement with live PHOEBE, independent of the observed magnitudes.

| Band | Coverage | Median RMS for small edits | Median RMS for all edits | 95th percentile RMS | Largest single-point error |
|---|---:|---:|---:|---:|---:|
| INT/WFC g | 36/36 | 0.027% | 0.110% | 0.401% | 1.901% |
| INT/WFC r | 36/36 | 0.025% | 0.121% | 0.389% | 1.358% |
| INT/WFC i | 36/36 | 0.026% | 0.161% | 0.372% | 1.318% |

**Use this preview for visual exploration.** All three bands missed the earlier [event criteria](https://github.com/paulnord/phoebe-native-corpus/blob/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216/protocol.md) for primary depth and both eclipse timings. The i band also missed the primary width criterion. The [event finder](https://github.com/paulnord/phoebe-native-corpus/blob/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216/events.py) can choose a different point on a flat minimum and a different surrounding baseline. For example, after increasing R₂/a by 0.002 in i, the maximum difference was 0.11% of median flux but the selected minimum moved 15 phase bins. Across the 36 i cases, primary and secondary timing differed on average by 5.4 and 10.5 bins. Wait for the native result before interpreting eclipse properties.

## Earlier study across 23 model filters

Six local interpolants used 63 synthetic calibration settings and 36 separate development settings in a single neighborhood. All 23 bands of a setting stayed together. None met all the [predeclared criteria](https://github.com/paulnord/phoebe-native-corpus/blob/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216/protocol.md). The 48 additional test settings remain reserved and uncomputed. No measured light curve entered calibration or model selection.

The fixed-phase candidates interpolate brightness on parameter axes. The contact-aligned candidates first register approximate inner and outer contacts using projected disc separation. Each variant uses relative flux, its logarithm or the inverse hyperbolic sine of flux divided by 0.03. Small flux differences across a flat eclipse bottom can change the phase selected as its minimum. For INT/WFC i on development setting 064, for example, the contact-aligned soft transform placed the minimum 16 phase bins early despite a maximum flux error below one percent of median flux. Near the heated secondary, the prominence rule can pick different dips on opposite sides of conjunction. A low curve RMS alone is insufficient for this use.

The table shows the smallest development p95 among methods returning all 36 curves in each band. Timing columns are mean absolute errors in phase bins. The threshold is two bins. These are diagnostic results. The matched-filter grid above uses a separate set of calculations. The earlier 23-filter interpolants remain disabled. The [full table](https://github.com/paulnord/phoebe-native-corpus/blob/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216/development-scores.csv) and [per-curve results](https://github.com/paulnord/phoebe-native-corpus/blob/37b9fab200b772165796e2043fc8904478e122a2/batches/ou5-local-20261216/development-curves.csv) include missed and false eclipses, depth and width errors, timing and coverage.

| Band | Interpolant | Median RMS | p95 RMS | Primary timing | Secondary timing | Failed checks |
|---|---|---:|---:|---:|---:|---|
| Johnson V | contacts-soft | 0.125% | 0.374% | 10.11 | 15.72 | primary depth, primary timing, secondary timing |
| 2MASS H | contacts-flux | 0.090% | 0.254% | 2.50 | 12.25 | primary timing, primary width, secondary timing, secondary width |
| 2MASS J | contacts-soft | 0.132% | 0.392% | 3.11 | 9.17 | primary timing, primary width, secondary timing |
| 2MASS Ks | contacts-flux | 0.079% | 0.227% | 2.11 | 11.31 | primary timing, primary width, secondary timing, secondary width |
| Cousins I | contacts-soft | 0.143% | 0.433% | 6.36 | 10.44 | primary depth, primary timing, primary width, secondary timing |
| Cousins R | contacts-soft | 0.135% | 0.407% | 9.06 | 6.39 | primary depth, primary timing, secondary timing |
| GaiaDR3 BP | contacts-soft | 0.107% | 0.335% | 10.75 | 11.89 | primary depth, primary timing, secondary timing |
| GaiaDR3 G | contacts-soft | 0.120% | 0.368% | 9.25 | 13.83 | primary depth, primary timing, secondary timing |
| GaiaDR3 RP | contacts-soft | 0.144% | 0.425% | 6.75 | 8.72 | primary depth, primary timing, primary width, secondary timing |
| INT/WFC g | contacts-soft | 0.110% | 0.341% | 10.72 | 13.67 | primary depth, primary timing, secondary timing |
| INT/WFC i | contacts-soft | 0.144% | 0.431% | 6.75 | 9.61 | primary depth, primary timing, primary width, secondary timing |
| INT/WFC r | contacts-soft | 0.133% | 0.401% | 9.03 | 7.33 | primary depth, primary timing, secondary timing |
| Johnson B | contacts-soft | 0.103% | 0.311% | 11.36 | 11.14 | primary depth, primary timing, secondary timing |
| Johnson J | contacts-soft | 0.130% | 0.387% | 3.11 | 9.17 | primary timing, primary width, secondary timing |
| Johnson U | contacts-log | 0.117% | 0.309% | 11.97 | 8.67 | primary depth, primary timing, secondary timing, secondary width |
| Kepler mean | contacts-soft | 0.127% | 0.385% | 8.97 | 11.72 | primary depth, primary timing, secondary timing |
| OGLE-IV I | contacts-soft | 0.140% | 0.424% | 6.61 | 9.64 | primary depth, primary timing, secondary timing |
| SDSS g | contacts-soft | 0.106% | 0.330% | 11.03 | 13.67 | primary depth, primary timing, secondary timing |
| SDSS i | contacts-soft | 0.145% | 0.429% | 7.08 | 7.83 | primary depth, primary timing, primary width, secondary timing |
| SDSS r | contacts-soft | 0.132% | 0.401% | 9.03 | 8.14 | primary depth, primary timing, secondary timing |
| SDSS u | contacts-log | 0.118% | 0.305% | 12.36 | 6.00 | primary depth, primary timing, secondary timing, secondary width |
| SDSS z | contacts-soft | 0.141% | 0.424% | 4.42 | 7.89 | primary timing, primary width, secondary timing |
| TESS T | contacts-soft | 0.144% | 0.421% | 6.75 | 8.72 | primary depth, primary timing, primary width, secondary timing |
