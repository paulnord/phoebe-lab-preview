# Direct previews across 13 filters

In the development notebook, open **Surface physics → Instant preview → Direct**. Select a model passband and drag a slider. Release it to calculate the native curve. Classic V is still the default. Classic plus the band correction, the native solver and the Kepler cadence calculation are unchanged.

We compared 78 combinations of filter and model family. The workbench uses new fits in **50 combinations across 13 filters** and keeps the previous fits in the other 28. The [previous development notebook](https://github.com/paulnord/phoebe-lab-preview/tree/20af3811bdfcecff73cfc35c3fcb6b647e3c9244) is the baseline.

## Which models changed

Each row shows the candidate’s paired pooled RMS on fresh native systems. The two hot families include the irradiated supplement here. The release decision applies to the entire family. Combinations that did not pass development checks use their original files.

| Family | Filters updated | Previous → candidate | Decision |
|---|---:|---:|---|
| Hot blackbody | 13 / 13 | 1.309% → 0.887% | Passed |
| Contact | 0 / 13 | 0.893% → 0.903% | Kept earlier fits because pooled RMS increased |
| Detached and eccentric grazing | 0 / 13 | 0.265% → 0.267% | Kept earlier fits because pooled RMS increased |
| Semi-detached, primary donor | 13 / 13 | 0.491% → 0.437% | Passed |
| Semi-detached, secondary donor | 12 / 13 | 0.759% → 0.695% | Passed |
| Hot TMAP sdO | 12 / 13 | 1.339% → 0.890% | Passed |

## Independent comparison

Native PHOEBE 2.5.4 returned all 13 passbands for 288 of 825 proposed systems. The balanced draw spans nine groups. Extra heated systems contribute only to the irradiated comparison below. [Attempt ledger](direct13/attempts.csv) · [Protocol](direct13/protocol.md)

We calculated RMS over 512 phases in each filter, then combined the 13 filters for each system. The table includes systems with all predictions present in both builds. Intervals are 95% paired intervals for the reduction, in percentage points, from 5,000 resamples of whole neighborhoods. An interval crossing zero leaves the improvement uncertain. Only the frozen candidate comparison precedes the family release decisions. The shipped subset is descriptive.

| Comparison | Group | Matched | Measure | Previous → updated | Interval for reduction |
|---|---|---:|---|---:|---:|
| Frozen | Balanced | 215/216 | Pooled RMS | 0.660% → 0.535% | +0.045 to +0.221 |
| Frozen | Balanced | 215/216 | 95th percentile | 1.259% → 1.104% | +0.057 to +0.795 |
| Frozen | Irradiated | 101/101 | Pooled RMS | 1.684% → 1.114% | +0.372 to +0.756 |
| Frozen | Irradiated | 101/101 | 95th percentile | 3.256% → 1.550% | +0.339 to +2.006 |
| Shipped | Balanced | 215/216 | Pooled RMS | 0.660% → 0.533% | +0.049 to +0.221 |
| Shipped | Balanced | 215/216 | 95th percentile | 1.259% → 1.156% | +0.016 to +0.766 |
| Shipped | Irradiated | 101/101 | Pooled RMS | 1.684% → 1.114% | +0.372 to +0.756 |
| Shipped | Irradiated | 101/101 | 95th percentile | 3.256% → 1.550% | +0.339 to +2.006 |

## Shipped models by filter

RMS values below are percentages of the median flux of each native curve. The 95th percentile is computed across valid paired systems in each filter. Bands with few systems have uncertain tail estimates. The final two columns count secondary minima in the balanced draw using a prominence threshold of 0.0001.

| Filter | Fits updated | Development P95 | Balanced test P95 | Misses | Spurious |
|---|---:|---:|---:|---:|---:|
| Johnson:V | 4/6 | 1.428% → 1.178% | 1.461% → 1.043% | 9 → 8 | 4 → 2 |
| Johnson:U | 2/6 | 2.275% → 2.181% | 2.079% → 2.079% | 7 → 7 | 3 → 2 |
| Johnson:B | 4/6 | 1.784% → 1.587% | 1.764% → 1.176% | 7 → 8 | 2 → 2 |
| SDSS:g | 4/6 | 1.665% → 1.444% | 1.536% → 1.083% | 4 → 5 | 2 → 1 |
| SDSS:r | 4/6 | 1.247% → 1.045% | 1.330% → 1.045% | 9 → 6 | 4 → 4 |
| Cousins:I | 4/6 | 1.078% → 0.865% | 1.176% → 0.787% | 7 → 7 | 3 → 1 |
| GaiaDR3:BP | 4/6 | 1.491% → 1.309% | 1.521% → 1.078% | 9 → 7 | 4 → 3 |
| GaiaDR3:RP | 4/6 | 1.074% → 0.908% | 1.159% → 0.758% | 8 → 7 | 3 → 2 |
| TESS:T | 4/6 | 1.077% → 0.906% | 1.149% → 0.764% | 8 → 7 | 3 → 2 |
| Johnson:J | 4/6 | 0.844% → 0.772% | 1.239% → 0.806% | 3 → 3 | 4 → 3 |
| OGLE-IV:I | 4/6 | 0.994% → 0.905% | 0.915% → 0.809% | 8 → 9 | 1 → 1 |
| GaiaDR3:G | 4/6 | 1.191% → 1.123% | 1.063% → 0.991% | 10 → 9 | 3 → 3 |
| Kepler:mean | 4/6 | 1.140% → 1.088% | 1.092% → 0.950% | 7 → 8 | 3 → 2 |

The shipped models returned 25,999 of 26,000 development curves, compared with 25,982 previously. Johnson U retained the earlier TMAP sdO and secondary-donor fits. Across all filters, the balanced sample had 96 → 91 missed secondary minima and 39 → 28 spurious ones. Johnson B, SDSS g, OGLE-IV I and Kepler each had one additional missed secondary minimum. Johnson J had one additional primary miss, bringing the total primary misses from 35 to 36. Use the native curve for science. The exposure window and any aperture dilution are outside this instantaneous preview test.

## Training and verification

All passbands of a physical system stayed together in the 8,000 training and 2,000 development systems. A Gaussian regression predicts Fourier residuals relative to each filter’s geometric model. The updated regressions use per-coordinate length scales, with model selection based on error, eclipse depth, event recovery and coverage. For strongly heated systems, selected fits use a positive flux ratio to combine smooth heating and localized eclipse terms. The [model manifest](../site/experiment/classic-multiband/manifest.json) records separate checksums. The package and parity tests verify that the Classic coefficients stay fixed.

- [Development decisions for every combination](direct13/selection.csv) and [family release checks](direct13/family-checks.csv)
- [Development metrics](direct13/validation-shipped-metrics.csv) and [fresh metrics](direct13/blind-shipped-metrics.csv) for the shipped models, including depth, width and timing
- [Frozen comparison](direct13/independent.csv), [native input design](direct13/design.jsonl.gz) and [file hashes](direct13/freeze.json)
- [Reproduce the training and selection](direct13/REPLAY.md) and [inspect per-curve test errors](direct13/blind-curves.csv.gz)
