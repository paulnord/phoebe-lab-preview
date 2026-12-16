# Johnson U and narrow eclipses

**Keep the current basis for now.** On 2,000 existing development binaries, the shape of the fitted residual was much easier to reconstruct from the known native flux than to predict from the system parameters. No new Johnson U curves were generated. SDSS u is a separate filter.

A narrow eclipse has a full width at half prominence of at most 0.03 orbital cycles. There were 678 such events in 451 binaries. At a depth of 0.001 or more in median-normalized flux, both representations and the current Direct predictor recovered **all 358 narrow events**. For shallower dips, the local basis missed fewer events, but introduced more false ones. Neither representation was perfect.

| Narrow systems | Positive curves | Median RMS | p95 RMS | Missed narrow events | False events on those systems |
|---|---:|---:|---:|---:|---:|
| Fourier on raw U | 447/451 | 0.0125% | 0.0856% | 34 | 4 |
| Smooth baseline and local terms on raw U | 448/451 | 0.0082% | 0.0470% | 26 | 4 |
| Direct residual, Fourier | 449/451 | 0.0063% | 0.0211% | 35 | 1 |
| Direct residual, smooth baseline and local terms | 449/451 | 0.0077% | 0.0211% | 25 | 4 |
| Current Direct predictor | 451/451 | 0.1555% | 0.9242% | 46 | 11 |

The projection rows include finite nonpositive fits to retain evidence of overshoot. Such fits cannot be displayed as physical light curves. On the 449 jointly positive narrow systems, p95 was 0.0201% for Fourier, 0.0208% for the local fit and 0.9261% for the deployed predictor. For the color residual with true V supplied to isolate the basis, the local fit improved p95 from 0.0430% to 0.0096%. The actual Classic V plus correction method could draw on only 272 of the 451 narrow systems.

## What limits the prediction

On all development systems, Direct returned 1,999 curves. Its median and p95 RMS were 0.3401% and 2.1819% on those returns. Classic V drew 597 curves, and the correction produced 596 valid curves. Compare coverage separately from error.

For each family we ranked inputs by the distance to the closest fitted Direct center, using its deployed feature scaling. On curves where both projections and Direct were positive, the predictor's p95 RMS was 1.7811% in the nearest quarter and 3.1094% in the most distant quarter. The corresponding Fourier reconstruction errors were 0.0317% and 0.0591%. Distance is a diagnostic association. These results point to the prediction of coefficients and coverage as priorities for the next experiment.

## Method and replay

The [projection script](u_basis.py) uses the actual harmonic order for each family and method from the [frozen runtime](https://github.com/paulnord/phoebe-lab-preview/tree/0eda8004d41be8efa0e6f6477feba44c0d2b3b6f). It uses the same coefficient budget for the low-order continuum plus compact cubic splines centered on conjunctions. Window widths come from the physical disc prior. The supplementary files record the numerical rank. Each method reconstructs the same 512 native samples. The projections measure representation error with the target known and do not estimate predictive accuracy.

Use the [13-filter replay](../../direct13/REPLAY.md) to stage the original `joined/validation` arrays. Put the original `direct13/code` and survey benchmark directory on `PYTHONPATH`. Set `LAB` to the frozen runtime checkout, `MB_WORK` to the survey data directory and `A` to an output directory. From the directory containing `joined` run `u_basis.py`, `u_summary.py` and `u_regression.py` in order.

[Family and target summaries](summary.csv) · [Event counts by depth](events.csv) · [Regression and coverage](regression-summary.csv) · [System distances](regression.csv.gz)
