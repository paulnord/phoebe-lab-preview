# Joint hot-primary Johnson V training

The local development candidate uses one model per atmosphere across the hot-star examples. The model takes physical parameters as input. At matching settings and with the same passband and atmosphere eligibility, both the predicted flux and its confidence are identical across examples. The candidate defaults to off.

The combined training file contains 2,400 curves from the original hot-wide fit and 1,200 M 3-1 bridge training curves from native PHOEBE 2.5.4. All 2,024 blackbody curves and all 1,576 TMAP sdO curves contribute to the continuum and phase correction. Eclipse-bearing training curves also determine the occultation shape. Each compressed JSON line carries the source ID, training group, physical parameters, phases and relative flux. [Training corpus](data/training-curves.jsonl.gz) · [Corpus and passband fingerprints](data/provenance.json) · [Joint predictor and fitted weights](../../site/experiment/hot-wide/joint)

## Results

On 160 fresh paired designs, PHOEBE accepted 291 of 320 requests. All 196 green or yellow predictions passed the curve and eclipse checks. On the 120 bridge designs, that included 85 blackbody and 95 TMAP predictions. Across 10,257 comparisons, switching between eligible examples preserved the flux, confidence and availability at identical settings. On the 21-step TMAP sweep toward PN G283.7, every step drew a curve and 17 steps had calibrated confidence. [Coverage by zone and atmosphere](data/validation-by-zone.csv)

The joint fit had 734 numerical passes on the 975 historical hot cases, up from 709. It gained 33 passes and lost eight previous passes, all red in both versions. All 59 previously passing green or yellow cases stayed numerically accurate, with 16 retaining those confidence tiers. One red Ou 5 TMAP guide appeared on a fresh case where the native primary atmosphere refused. The eight regressions hold the candidate out of the release. All 1,746 ordinary-binary browser cases matched the current version.

## Reproduce on Cabbage

The source pipeline reads `~/phoebe-hot-wide` and `~/phoebe-m31-bridge/experiments/m31-bridge`. The script uses the local native PHOEBE and Chromium environments and writes evidence to `.qa/joint-hot-final`. A completed fit is reused by its fingerprint. A fresh checkout and empty results directory reproduce the full calculation.

```bash
bash experiments/joint-hot/reproduce.sh
```

The run produces the unfiltered native outcomes, numerical scores, atlas comparisons, browser timing, a sweep figure and `joint-review.tar.gz`. The fresh designs and both atmosphere assignments were fixed before training. Existing final and holdout curves were excluded from fitting. [Full-corpus training protocol](full-corpus-protocol.json)
