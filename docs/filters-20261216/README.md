# PHOEBE Lab filter checks

The development notebook starts with Classic Johnson V. Choose **Examples → Compare filters** for the same simulated binary in each band. Under **Surface physics**, select a model passband and, where available, an instant preview. Release the slider for native PHOEBE. Inference uses the chosen stellar geometry and atmosphere. Fits and residuals use native calculations.

- [Cousins R and SDSS u, i and z](optical/README.md) includes the release decisions, matched errors and failure records.
- [Johnson U eclipse study](u/README.md) compares two representations on the existing development curves, with no change to the deployed U model.
- [Selection and release protocol](protocol.md) and [replay instructions](REPLAY.md) document the split, order of operations and independent evaluation.

## Optical findings

The [native addition](https://github.com/paulnord/phoebe-native-corpus/tree/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216) contains 40,000 curves for all 10,000 original settings. Every filter retains the original group and neighborhood assignments. The [four-host pilot](https://github.com/paulnord/phoebe-native-corpus/blob/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216/provenance/pilot-check.json) found identical native fluxes across hosts and between joint and separate calculations.

The independent draw took 804 proposals to reach the 288-system target. The first reported native refusal was Johnson V in 510 cases. CK2004 coverage failed on 334 companions and 146 primaries. TMAP sdO coverage failed on 30 primaries. Another six contact systems failed during meshing. These are [native failures](optical/scores/native-locations.csv). The four new bands cannot be evaluated on an aborted mesh or on a proposal that lacks a reference V curve.

**Traditional Direct** returned 1,150 of 1,152 test curves. **Classic V plus the learned correction** returned 260, covering 65 complete four-band systems. On those same 260 curves, Direct had median / p95 RMS of **0.160% / 0.695%**, compared with **0.245% / 1.005%** for the correction. The paired pooled RMS difference favored Direct by 0.125 percentage points (95% interval 0.044 to 0.209, resampling the 44 shared neighborhoods). Both methods missed one event on this matched subset. Direct added eight false events and the corrected method added sixteen.

**Released Direct** retained the traditional model on the primary-donor family because the enhanced fit exceeded the primary width tolerance. The other five families passed the enhancement checks. The resulting predictor returned 1,151 of 1,152 test curves, with median / p95 RMS of 0.321% / 1.690% over those returns. It missed six primary and 52 secondary events, with one false primary and 18 false secondary events. These are preview guides. Confirm individual eclipse shapes with native PHOEBE.

SDSS u in the TMAP sdO family returned an invalid preview for `mb10k-development_broad-hot-00585` and `newfilters-broad-hot-tmap_sdO-060`. Both systems have valid native curves. The interface suppresses the invalid prediction. The hot blackbody SDSS u correction also lost a valid Classic return on development and stays disabled. Classic coverage was too low to release corrections on contact, either semi-detached family or TMAP sdO.

Browser validation checked all 48 combinations of filter, family and method. The 31 enabled choices agreed with the reference prediction and refusal decisions. The largest absolute difference in normalized flux was below 5 × 10⁻¹⁴. The other 17 methods were blocked.
