# Native OGLE-IV I, Gaia DR3 G and Kepler/K2 comparison

Classic Johnson V remains the Lab default. The two alternatives are experimental.
The development split has 2,000 systems. PHOEBE returned 360 complete fresh systems from 956 ordered proposals, with 596 native refusals. Each of nine strata contributes 40 fresh systems. These scores describe the instantaneous native grid. Exposure averaging in the notebook is applied later.

[Native training corpus](https://github.com/paulnord/phoebe-native-corpus/tree/f0dc9b85c843e301eb0e2e58f355b855498c5893/batches/survey3-20261215) · [Preregistered protocol](../inputs/protocol.md) · [Selection lock](selection-lock.json) · [All strata](by-geometry.md) · [Fresh attempts](fresh-attempts.csv) · [Blind raw flux](../inputs/fresh-native.npz)

## How to read the tables

Returned counts finite, positive curves over all eligible systems. The common cohort pairs all three methods on the same systems. The available cohort scores each method on everything it returned. Classic V is a control only. Classic + Δ abstains whenever Classic V does. An abstention affects coverage and contributes no eclipse or RMS score.

RMS pools median-normalized flux errors with equal weight per system. P95 is the 95th percentile of system RMS. P / S separates primary and secondary minima. Depth MAE uses relative flux, including zero for missing events. Width at half prominence and shortest wrapped timing MAE use orbital cycles on matched minima only. A dash means no observations for that statistic. Photometric dips may reflect tidal or heating features. No independent occultation-free continuum is available.

Across 27 validation cells, 15 insufficient paired coverage, 12 no demonstrated gain over both controls. See the [validation decisions](validation-decisions.csv) and [fresh paired gains with 95% neighborhood bootstrap intervals](test-comparison.csv).

## Fresh test

[Machine-readable metrics](test-metrics.csv) · [Individual errors and event flags](test-curves.csv.gz)

### Common cohort

| Filter | Method | Returned | Scored | RMS | P95 RMS | Depth MAE P / S | Width MAE P / S | Timing MAE P / S | Missed P / S | Spurious P / S |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GaiaDR3:G | Classic V control | 100/360 | 100 | 0.004859 | 0.010644 | 0.005305 / 0.005571 | 0.013065 / 0.016826 | 0.010081 / 0.018866 | 0 / 1 | 1 / 2 |
| GaiaDR3:G | Classic + Δ | 100/360 | 100 | 0.004428 | 0.010034 | 0.004834 / 0.005114 | 0.011970 / 0.014277 | 0.009865 / 0.018300 | 1 / 3 | 1 / 2 |
| GaiaDR3:G | Direct | 360/360 | 100 | 0.002625 | 0.005304 | 0.003108 / 0.002943 | 0.015600 / 0.017783 | 0.011920 / 0.012253 | 2 / 0 | 0 / 1 |
| Kepler:mean | Classic V control | 100/360 | 100 | 0.004390 | 0.009558 | 0.005105 / 0.004948 | 0.012529 / 0.016085 | 0.010101 / 0.018679 | 0 / 1 | 1 / 2 |
| Kepler:mean | Classic + Δ | 100/360 | 100 | 0.004377 | 0.009806 | 0.004893 / 0.005009 | 0.013329 / 0.013409 | 0.010279 / 0.018544 | 0 / 4 | 1 / 1 |
| Kepler:mean | Direct | 360/360 | 100 | 0.002580 | 0.005052 | 0.003051 / 0.002904 | 0.015680 / 0.017757 | 0.010954 / 0.011760 | 2 / 0 | 0 / 1 |
| OGLE-IV:I | Classic V control | 100/360 | 100 | 0.005730 | 0.012095 | 0.006795 / 0.006701 | 0.011631 / 0.015157 | 0.009371 / 0.018894 | 0 / 1 | 1 / 1 |
| OGLE-IV:I | Classic + Δ | 100/360 | 100 | 0.004337 | 0.009578 | 0.005018 / 0.004966 | 0.013111 / 0.014212 | 0.010239 / 0.015667 | 0 / 4 | 1 / 0 |
| OGLE-IV:I | Direct | 360/360 | 100 | 0.003104 | 0.004408 | 0.002444 / 0.003182 | 0.017518 / 0.017502 | 0.012343 / 0.012377 | 2 / 1 | 0 / 1 |

### Available cohort

| Filter | Method | Returned | Scored | RMS | P95 RMS | Depth MAE P / S | Width MAE P / S | Timing MAE P / S | Missed P / S | Spurious P / S |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GaiaDR3:G | Classic V control | 100/360 | 100 | 0.004859 | 0.010644 | 0.005305 / 0.005571 | 0.013065 / 0.016826 | 0.010081 / 0.018866 | 0 / 1 | 1 / 2 |
| GaiaDR3:G | Classic + Δ | 100/360 | 100 | 0.004428 | 0.010034 | 0.004834 / 0.005114 | 0.011970 / 0.014277 | 0.009865 / 0.018300 | 1 / 3 | 1 / 2 |
| GaiaDR3:G | Direct | 360/360 | 360 | 0.008129 | 0.013759 | 0.005327 / 0.005147 | 0.013747 / 0.016780 | 0.011170 / 0.013262 | 2 / 5 | 1 / 2 |
| Kepler:mean | Classic V control | 100/360 | 100 | 0.004390 | 0.009558 | 0.005105 / 0.004948 | 0.012529 / 0.016085 | 0.010101 / 0.018679 | 0 / 1 | 1 / 2 |
| Kepler:mean | Classic + Δ | 100/360 | 100 | 0.004377 | 0.009806 | 0.004893 / 0.005009 | 0.013329 / 0.013409 | 0.010279 / 0.018544 | 0 / 4 | 1 / 1 |
| Kepler:mean | Direct | 360/360 | 360 | 0.008155 | 0.012958 | 0.005230 / 0.004977 | 0.013743 / 0.017179 | 0.010781 / 0.013298 | 2 / 6 | 1 / 2 |
| OGLE-IV:I | Classic V control | 100/360 | 100 | 0.005730 | 0.012095 | 0.006795 / 0.006701 | 0.011631 / 0.015157 | 0.009371 / 0.018894 | 0 / 1 | 1 / 1 |
| OGLE-IV:I | Classic + Δ | 100/360 | 100 | 0.004337 | 0.009578 | 0.005018 / 0.004966 | 0.013111 / 0.014212 | 0.010239 / 0.015667 | 0 / 4 | 1 / 0 |
| OGLE-IV:I | Direct | 360/360 | 360 | 0.007258 | 0.011015 | 0.004503 / 0.004732 | 0.014181 / 0.015387 | 0.010901 / 0.010929 | 2 / 8 | 1 / 2 |

## Validation

[Machine-readable metrics](validation-metrics.csv) · [Individual errors and event flags](validation-curves.csv.gz)

### Common cohort

| Filter | Method | Returned | Scored | RMS | P95 RMS | Depth MAE P / S | Width MAE P / S | Timing MAE P / S | Missed P / S | Spurious P / S |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GaiaDR3:G | Classic V control | 597/2000 | 595 | 0.006043 | 0.012348 | 0.007007 / 0.006706 | 0.016936 / 0.020511 | 0.016412 / 0.021425 | 5 / 12 | 6 / 10 |
| GaiaDR3:G | Classic + Δ | 597/2000 | 595 | 0.005773 | 0.012634 | 0.006609 / 0.006404 | 0.016863 / 0.021096 | 0.017361 / 0.021127 | 2 / 14 | 7 / 11 |
| GaiaDR3:G | Direct | 1997/2000 | 595 | 0.003670 | 0.007628 | 0.004200 / 0.004043 | 0.016996 / 0.017533 | 0.017078 / 0.018308 | 6 / 10 | 4 / 5 |
| Kepler:mean | Classic V control | 597/2000 | 595 | 0.005763 | 0.011915 | 0.006883 / 0.006660 | 0.017071 / 0.020611 | 0.016321 / 0.021578 | 5 / 12 | 5 / 8 |
| Kepler:mean | Classic + Δ | 597/2000 | 595 | 0.005736 | 0.012419 | 0.006598 / 0.006333 | 0.017074 / 0.020888 | 0.017012 / 0.021289 | 2 / 13 | 6 / 9 |
| Kepler:mean | Direct | 1997/2000 | 595 | 0.003581 | 0.007411 | 0.004089 / 0.003941 | 0.016994 / 0.017270 | 0.017494 / 0.018077 | 6 / 10 | 4 / 4 |
| OGLE-IV:I | Classic V control | 597/2000 | 597 | 0.006959 | 0.013356 | 0.009172 / 0.009036 | 0.016730 / 0.021010 | 0.016898 / 0.020484 | 5 / 13 | 2 / 6 |
| OGLE-IV:I | Classic + Δ | 597/2000 | 597 | 0.005355 | 0.011608 | 0.006641 / 0.005969 | 0.017369 / 0.021536 | 0.017946 / 0.021779 | 4 / 9 | 3 / 7 |
| OGLE-IV:I | Direct | 2000/2000 | 597 | 0.003882 | 0.006510 | 0.003674 / 0.003386 | 0.015773 / 0.017215 | 0.017121 / 0.018158 | 5 / 10 | 2 / 4 |

### Available cohort

| Filter | Method | Returned | Scored | RMS | P95 RMS | Depth MAE P / S | Width MAE P / S | Timing MAE P / S | Missed P / S | Spurious P / S |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GaiaDR3:G | Classic V control | 597/2000 | 597 | 0.006053 | 0.012345 | 0.007078 / 0.006725 | 0.016880 / 0.020444 | 0.016410 / 0.021349 | 5 / 12 | 6 / 10 |
| GaiaDR3:G | Classic + Δ | 597/2000 | 597 | 0.005786 | 0.012628 | 0.006680 / 0.006420 | 0.016808 / 0.021026 | 0.017356 / 0.021052 | 2 / 14 | 7 / 11 |
| GaiaDR3:G | Direct | 1997/2000 | 1997 | 0.006888 | 0.013483 | 0.006588 / 0.005977 | 0.015894 / 0.015293 | 0.011893 / 0.013541 | 8 / 38 | 6 / 25 |
| Kepler:mean | Classic V control | 597/2000 | 597 | 0.005772 | 0.011884 | 0.006958 / 0.006676 | 0.017015 / 0.020544 | 0.016318 / 0.021502 | 5 / 12 | 5 / 8 |
| Kepler:mean | Classic + Δ | 597/2000 | 597 | 0.005746 | 0.012382 | 0.006673 / 0.006350 | 0.017019 / 0.020819 | 0.017001 / 0.021214 | 2 / 13 | 6 / 9 |
| Kepler:mean | Direct | 1997/2000 | 1997 | 0.006797 | 0.013291 | 0.006383 / 0.005743 | 0.015626 / 0.015229 | 0.011836 / 0.013229 | 9 / 42 | 6 / 24 |
| OGLE-IV:I | Classic V control | 597/2000 | 597 | 0.006959 | 0.013356 | 0.009172 / 0.009036 | 0.016730 / 0.021010 | 0.016898 / 0.020484 | 5 / 13 | 2 / 6 |
| OGLE-IV:I | Classic + Δ | 597/2000 | 597 | 0.005355 | 0.011608 | 0.006641 / 0.005969 | 0.017369 / 0.021536 | 0.017946 / 0.021779 | 4 / 9 | 3 / 7 |
| OGLE-IV:I | Direct | 2000/2000 | 2000 | 0.006099 | 0.010847 | 0.005367 / 0.004591 | 0.014033 / 0.013736 | 0.011438 / 0.012670 | 6 / 41 | 2 / 9 |

## Native coverage on fresh proposals

Each row follows the frozen proposal order until 40 complete four-filter systems were available. Native refusals are recorded before scoring any preview. A failed joint calculation was retried one filter at a time, beginning with Johnson V. The first failure identifies where that diagnostic stopped. It does not imply that any remaining filters would have failed.

| Geometry and atmosphere | Attempted | Complete | Refused | Native coverage |
|---|---:|---:|---:|---:|
| broad-contact/ordinary | 96 | 40 | 56 | 41.7% |
| broad-detached/ordinary | 132 | 40 | 92 | 30.3% |
| broad-hot/blackbody | 111 | 40 | 71 | 36.0% |
| broad-hot/tmap_sdO | 138 | 40 | 98 | 29.0% |
| broad-semi-primary/ordinary | 83 | 40 | 43 | 48.2% |
| broad-semi-secondary/ordinary | 75 | 40 | 35 | 53.3% |
| eccentric-grazing/ordinary | 134 | 40 | 94 | 29.9% |
| m31-overlap/blackbody | 83 | 40 | 43 | 48.2% |
| m31-overlap/tmap_sdO | 104 | 40 | 64 | 38.5% |
| All | 956 | 360 | 596 | 37.7% |

| First diagnostic failure | Reason | Systems |
|---|---|---:|
| Johnson:V | atmosphere coverage | 587 |
| Johnson:V | surface mesh | 9 |
