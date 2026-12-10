# Local grazing-eclipse preview

The instant guide is scoped to **circular, unheated detached systems** inside the measured parameter neighborhoods, with separate fits for spherical and Roche-distorted surfaces. It does not calculate binary geometry from observations, expand native fit bounds, or change Compute/Fit/export. The production workbench leaves both semi-detached candidates disabled.

## Method

- The trigger uses the sky-projected limb separation at conjunction, relative to the sum of the two radii. A nearest-calibration and atmosphere check limits where the guide can be applied. This is not a fixed inclination cutoff.
- An effective limb radius and an eclipse intensity are fitted separately for each conjunction. The overlap loss vanishes continuously at external tangency. Each display grid includes first contact, midpoint, last contact, and extra phase points between them.
- Native PHOEBE uses the same argument list and mesh for two runs, changing only the eclipse algorithm from `native` to `only_horizon`; subtracting gives eclipse loss without treating the smooth tidal/radiance modulation as part of the dip. Up to six harmonics model the remaining phase variation. A compact calibration neighborhood is used, and the UI blends to the existing preview at the overlap-band and neighborhood edges if a prior preview exists.
- This uses PHOEBE 2.5.4, Johnson V, standard native atmospheres, 900 target triangles for calibration and 1500 for holdouts, with up to 45 extra nodes near each conjunction on the final holdouts. The two stages jointly attempted 220 synthetic curves, of which 210 returned finite paired curves. The 10 failures were standard-atmosphere extrapolation at one compact pilot system, tested in both detached surface modes. No Cabbage photometry was fitted or published here.

## Independent confirmation

The final holdout uses three independent parameter anchors per geometry, each with five inclination offsets. No inclinations from an anchor in this holdout were used to fit that geometry. All 60 confirmation pairs were finite. “Measurable” means at least 0.06 percentage points of normalized flux loss; the depth test allows 10% relative error or 0.03 percentage points of normalized flux, whichever is larger. The whole-curve gate is p95 RMS ≤0.10% and p95 peak error ≤0.40%, with no spurious dips above 0.03 percentage points at native non-eclipses and no reversal along the inclination sweeps.

| Surface | Holdout curves | Measurable depths passing | p95 curve RMS | p95 peak flux error | Enabled |
| --- | ---: | ---: | ---: | ---: | --- |
| Detached, spherical | 15 | 12/12 | 0.0100% | 0.0355% | Yes |
| Detached, Roche | 15 | 12/12 | 0.0232% | 0.0422% | Yes |
| Semi-detached, secondary donor | 15 | 9/9 | 0.1316% | 0.2134% | No |
| Semi-detached, primary donor | 15 | 8/8 | 0.1509% | 0.2826% | No |

The candidate scores above exclude the workbench's mild blend at its admitted outer edge. In the same detached cases, pooled curve RMS against the incumbent fell from 0.1020% to 0.0067% (spherical) and 0.1791% to 0.0144% (Roche). The edge-blended production route had no per-curve RMS regressions on the 30 detached confirmation curves; routed p95 RMS was 0.0762% (spherical) and 0.1265% (Roche), including the transition back to the incumbent. The full Cabbage-coordinate regression retains 2,651/3,823 previewable ephemeris-by-geometry trials (69.3%); three previews change and none are lost. This change improves shape, not catalog coverage.

## Reproduce

Set a writable HOME and pre-create `$HOME/.phoebe/atmospheres/tables/passbands` before using multiple workers. From the repository root:

```sh
python experiments/grazing/native.py /tmp/grazing-pilot.jsonl --workers 6
python experiments/grazing/native.py /tmp/grazing-confirm.jsonl --study confirmation --workers 6
python experiments/grazing/fit.py /tmp/grazing-candidate.json /tmp/grazing-fit-report.json /tmp/grazing-pilot.jsonl /tmp/grazing-confirm.jsonl
node experiments/grazing/score.mjs /tmp/grazing-confirm.jsonl /tmp/grazing-candidate.json /tmp/grazing-validation.json --confirm
node tests/grazing_preview.mjs
python tests/grazing_browser.py
```

The checked-in synthetic reference sets can be unzipped with `gzip -dc` to replace the two generator runs. The model is trained from the pilot/train and confirmation/refine splits only. The browser regression checks the workbench and native bridge handoff with an instrumented kernel. Eccentric, irradiated, and contact systems retain the previous behavior.
