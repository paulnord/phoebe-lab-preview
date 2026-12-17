# PHOEBE Lab filter checks

Version 0.2.6 starts with Direct in Johnson V. See the [new filter choices](../../site/mesh-review/filter-choices.csv) and [mesh guide](../GRAZING_MESH.md). Choose **Examples → Compare filters** for the same simulated binary in each band. Under **Surface physics**, select a model passband and, where available, an instant preview. Release the slider for native PHOEBE. Inference uses the chosen stellar geometry and atmosphere. Fits and residuals use native calculations.

- [2MASS J, H and Ks plus INT/WFC i](infrared/README.md) includes the checks for the four additional responses.
- [Ou 5 native previews](ou5.md) covers the g, r and i presets and cross-filter comparisons.
- [Development tasks and the hot-primary benchmark](TASKS.md) compare detached systems under different amounts of heating.
- [Cousins R and SDSS u, i and z](optical/README.md) includes the release decisions, matched errors and failure records.
- [Johnson U eclipse study](u/README.md) compares two representations on the existing development curves, with no change to the deployed U model.
- [Selection and release protocol](protocol.md) and [replay instructions](REPLAY.md) document the split, order of operations and independent evaluation.

## 2MASS and INT/WFC i findings

The [new native batch](https://github.com/paulnord/phoebe-native-corpus/tree/0783edc29e66b094f1993065fc9ae111e1655905/batches/2mass-wfc-20261216) contains all 40,000 requested curves. The 2MASS J qualification passed on nine common systems on each host and 52 stress cases. H and Ks followed that decision. A second nine-system common batch verified all four bands, including INT/WFC i. Shared-mesh and individual calculations agreed exactly at every sampled phase. Cabbage reused 70 verified settings when dispatching the remaining 9,930.

The [frozen comparison](infrared/freeze.json) used the same 288 successful independent V panels as the optical study. All four new bands returned valid native flux for every one of those systems. Traditional Direct returned 1,152 of 1,152 predictions. Classic V with a band correction returned 260 on 65 systems. On those same 260 pairs, median and p95 RMS were **0.130% and 0.456%** for traditional Direct and **0.230% and 0.823%** for Classic V plus correction. The [full scorecard](infrared/scores/scores.csv) lists all method, geometry and atmosphere comparisons, including the separate heated sample.

The release retained traditional Direct on detached CK2004 systems because the enhanced model failed pooled RMS, p95 RMS and secondary timing checks. The other five families passed the enhancement checks. Released Direct returned all 1,152 predictions with median and p95 RMS of **0.241% and 1.197%**. It missed three primary and 49 secondary eclipses and produced 20 false secondary eclipses. INT/WFC i alone returned 288 of 288 predictions, with 0.273% median and 1.130% p95 RMS. These are normalized flux errors over a cycle. Confirm individual eclipses with native PHOEBE.

Direct passed all 24 band and family checks. Classic + Δ passed eight, covering the four bands for ordinary detached and hot blackbody systems. The other 16 corrections lacked enough matched returns. Browser decisions matched all 48 checks. Maximum absolute flux disagreement on enabled methods was below 4.4 × 10⁻¹⁴. See [model checksums](infrared/scores/models.json), [browser results](infrared/scores/browser-parity.json) and [remaining work](TASKS.md).

## Atmospheres and numerical warnings

Both paired extensions reuse the original settings, including linear atmosphere extrapolation with a maximum fraction of 0.25, nearest limb-darkening extrapolation and blackbody blending at grid edges. The configured atmosphere label does not guarantee every heated surface element lies inside its tabulated grid. No calculation was rescued by rerunning it with a different atmosphere or passband. The separate Ou 5 model disables extrapolation and blending.

The [warning log](native-warnings.csv) lists host, group and source location. Main dispatch logs contained PHOEBE warnings about a logarithm of zero in intermediate blackbody intensities and a few Astropy multiplication warnings. At least one warning was logged for 1,253 optical settings and 989 settings in the 2MASS and INT/WFC i batch. The independent logs contained warnings for 29 and 14 systems respectively. Joint calculations do not attribute these messages to an individual band. Pilot and qualification jobs are outside this tally. Warning counts cannot be used to measure how often blending occurred. All accepted native curves are finite and strictly positive. The [separate corpus log](https://github.com/paulnord/phoebe-native-corpus/blob/38b8a6b058a34f1da08e25c5f43b4f11bbea02ef/batches/atmosphere-warnings-20261216.csv) covers production.

## Optical findings

The [native addition](https://github.com/paulnord/phoebe-native-corpus/tree/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216) contains 40,000 curves for all 10,000 original settings. Every filter retains the original group and neighborhood assignments. The [four-host pilot](https://github.com/paulnord/phoebe-native-corpus/blob/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216/provenance/pilot-check.json) found identical native fluxes across hosts and between joint and separate calculations.

The independent draw took 804 proposals to reach the 288-system target. The first reported native refusal was Johnson V in 510 cases. CK2004 coverage failed on 334 companions and 146 primaries. TMAP sdO coverage failed on 30 primaries. Another six contact systems failed during meshing. These are [native failures](optical/scores/native-locations.csv). The four new bands cannot be evaluated on an aborted mesh or on a proposal that lacks a reference V curve.

**Traditional Direct** returned 1,150 of 1,152 test curves. **Classic V plus the learned correction** returned 260, covering 65 complete four-band systems. On those same 260 curves, Direct had median / p95 RMS of **0.160% / 0.695%**, compared with **0.245% / 1.005%** for the correction. The paired pooled RMS difference favored Direct by 0.125 percentage points (95% interval 0.044 to 0.209, resampling the 44 shared neighborhoods). Both methods missed one event on this matched subset. Direct added eight false events and the corrected method added sixteen.

**Released Direct** retained the traditional model on the primary-donor family because the enhanced fit exceeded the primary width tolerance. The other five families passed the enhancement checks. The resulting predictor returned 1,151 of 1,152 test curves, with median / p95 RMS of 0.321% / 1.690% over those returns. It missed six primary and 52 secondary events, with one false primary and 18 false secondary events. These are preview guides. Confirm individual eclipse shapes with native PHOEBE.

SDSS u in the TMAP sdO family returned an invalid preview for `mb10k-development_broad-hot-00585` and `newfilters-broad-hot-tmap_sdO-060`. Both systems have valid native curves. The interface suppresses the invalid prediction. The hot blackbody SDSS u correction also lost a valid Classic return on development and stays disabled. Classic coverage was too low to release corrections on contact, either semi-detached family or TMAP sdO.

Browser validation checked all 48 combinations of filter, family and method. The 31 enabled choices agreed with the reference prediction and refusal decisions. The largest absolute difference in normalized flux was below 5 × 10⁻¹⁴. The other 17 methods were blocked.
