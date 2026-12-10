# Joint hot-primary Johnson V training

The development candidate uses one model per atmosphere across the hot-star examples. The model takes physical parameters as input. At matching settings and with the same passband and atmosphere eligibility, both the predicted flux and its confidence are identical across examples. The hot-primary development Colab notebook now enables this candidate by default. The other launches and public release are unchanged.

The combined training file contains 2,400 curves from the original hot-wide fit and 1,200 M 3-1 bridge training curves from native PHOEBE 2.5.4. All 2,024 blackbody curves and all 1,576 TMAP sdO curves contribute to the continuum and phase correction. Eclipse-bearing training curves also determine the occultation shape. Each compressed JSON line carries the source ID, training group, physical parameters, phases and relative flux. [Training corpus](data/training-curves.jsonl.gz) · [Corpus and passband fingerprints](data/provenance.json) · [Joint predictor and fitted weights](../../site/experiment/hot-wide/joint)

## Results

On 160 fresh paired designs, PHOEBE accepted 291 of 320 requests. All 196 green or yellow predictions passed the curve and eclipse checks. On the 120 bridge designs, that included 85 blackbody and 95 TMAP predictions. Across 10,257 comparisons, switching between eligible examples preserved the flux, confidence and availability at identical settings. On the 21-step TMAP sweep toward PN G283.7, every step drew a curve and 17 steps had calibrated confidence. [Coverage by zone and atmosphere](data/validation-by-zone.csv)

The joint fit had 734 numerical passes on the 975 historical hot cases, up from 709. It gained 33 passes and lost eight previous passes, all red in both versions. All 59 previously passing green or yellow cases stayed numerically accurate, with 16 retaining those confidence tiers. One red Ou 5 TMAP guide appeared on a fresh case where the native primary atmosphere refused. The eight regressions hold the candidate out of the release. All 1,746 ordinary-binary browser cases matched the current version.

## Dev integration comparison

The reference was `colab-dev-hot-integration` at `b2bc0c0`. Its app and notebook match `1fa0021`. In separate Chromium sessions we ran the reference checkout, the integrated default and the explicit joint-model option. The default reproduced every phase sample, confidence tier and blank on 2,267 hot inputs and 1,746 ordinary inputs. The ordinary results also matched with the option enabled, including 855 final cases, 23 real-system cases and 868 development cases.

The table gives 95th-percentile absolute errors against native PHOEBE on historical hot cases where both builds drew a curve. Depth and flux RMS use normalized flux. Width and midpoint timing use orbital phase. Width and timing use cases with a measurable event in both comparisons.

| Metric | Paired cases | Current dev and integrated default | Joint option |
|---|---:|---:|---:|
| Flux RMS | 747 | 0.007120 | 0.006109 |
| Eclipse depth | 747 | 0.012717 | 0.010618 |
| Eclipse width | 407 | 0.006635 | 0.002849 |
| Eclipse midpoint timing | 407 | 0.00003818 | 0.00003938 |

On the 320 independent atmosphere requests, dev showed 59 red guides and 261 blanks. The joint option showed 195 green, one yellow, 84 red and 40 blanks. All 196 green or yellow curves passed the native eclipse and flux checks. Three red curves introduced a shallow eclipse. Of 29 native refusals, dev showed nine red guides and the joint option showed one. Both showed blanks for the rest and neither showed green or yellow on a refusal. In a live slider test the workbench cleared the guide on receipt of a native refusal.

In addition to the eight red historical regressions, one previously passing red Abell 63 TMAP guide became blank on the independent panel. At one previously passing red point on the PN G283.7 grazing sweep, the joint option introduced a shallow eclipse. These results are why this remains a development option, not a public release default. To compare against the previous preview, clear `joint_hot_preview` in step 3 of the dev Colab notebook and rerun that cell.

## Fourier terms and fine-tuning

The smooth orbital brightness uses a constant and six cosine harmonics. The preview computes eclipse losses from the projected overlap of the two stars. A learned correction to the whole curve, with a constant and 48 cosine harmonics, captures the remaining differences from native PHOEBE.

In a separate development comparison, 3,000 curves went into fitting, 140 cases into tuning and 626 other cases into assessment. Keeping atmosphere pairs and slider sweeps together, the selected settings gained three numerical passes and lost two, moving the result from 608/626 to 609/626. They introduced one additional missed eclipse and removed one invented eclipse. A 49-knot spline also passed 608/626. Of the 155 cases in the sparsest quarter of training coverage, 13 failed. All 155 cases in the densest quarter passed. The next data priority is grazing and non-eclipsing TMAP configurations near Ou 5 and PN G283.7, with additional checks on deep Ou 5 eclipses. [Model comparisons and learning curves](data/tuning-comparison.json)

## Reproduce on Cabbage

The source pipeline reads `~/phoebe-hot-wide` and `~/phoebe-m31-bridge/experiments/m31-bridge`. The script uses the local native PHOEBE and Chromium environments and writes evidence to `.qa/joint-hot-final`. A completed fit is reused by its fingerprint. A fresh checkout and empty results directory reproduce the full calculation.

```bash
bash experiments/joint-hot/reproduce.sh
```

The run produces the unfiltered native outcomes, numerical scores, atlas comparisons, browser timing, a sweep figure and `joint-review.tar.gz`. The fresh designs and both atmosphere assignments were fixed before training. Existing final and holdout curves were excluded from fitting. [Full-corpus training protocol](full-corpus-protocol.json)
