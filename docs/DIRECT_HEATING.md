# Instant preview for strongly irradiated hot primaries

In the development notebook, open **Surface physics**, select **OGLE-IV I**, **Gaia DR3 G** or **Kepler/K2** and choose **Direct** under **Instant preview**. This experiment covers blackbody and TMAP sdO primaries with a CK2004 companion. Release a slider to check the result against native PHOEBE. The original two-blackbody presets remain native only. Classic V is still the default.

## What changed

The new fit estimates a positive flux ratio to the band-specific geometric prior. It separates the smooth variation of the heated face from two terms for each eclipse. The inputs include separation, viewing angle, relative heating, and the fraction of each disc blocked at each phase. The model uses 72 Gaussian centers, 13 driver coordinates and 12 phase functions. The ridge penalty is 0.005 and the Gaussian scale is 0.7.

The adjustment fades in over projected heating proxy 0.10–0.20, or 0.25–0.35 for OGLE blackbody. It fades out inside the circular M 3-1 corridor. A nonpositive original estimate for an irradiated target triggers the positive ratio calculation. Invalid results remain unavailable. The flux is never clipped. The other ten filters, nonirradiated models, ordinary geometries, corrected V option, exposure integration and native solver are unchanged.

## Development results

The baseline uses [the frozen survey models](https://github.com/paulnord/phoebe-lab-preview/tree/75ebf6cf9e73981509393300a840dd1b53616c3f/experiments/survey3). We used the existing 8,000 training systems, plus 40 complete native systems among 72 targeted attempts. Each new system contributed Johnson V and all three survey bands. The 32 incomplete systems were excluded. Model selection used the existing 2,000 development cases. The blackbody fit for OGLE used the original training sample because its development tail was lower. The remaining five use the augmented sample. The earlier fresh test was diagnostic only.

The table reports the 95th percentile of per-system RMS, as a percentage of median flux over 512 instantaneous phases. Heated rows use identical systems for both methods. The full development sample includes all valid returns.

| Band | All systems, old → new | Irradiated blackbody, old → new | Irradiated TMAP, old → new |
|---|---|---|---|
| OGLE-IV I | 1.085% → 0.994% (2000 → 2000) | 4.483% → 2.206% (87) | 2.535% → 1.556% (76) |
| Gaia DR3 G | 1.348% → 1.191% (1997 → 2000) | 3.762% → 1.601% (84) | 3.143% → 1.904% (76) |
| Kepler/K2 | 1.329% → 1.140% (1997 → 2000) | 3.750% → 1.601% (84) | 3.172% → 1.755% (76) |

## Independent native comparison

We froze the fits, input lists and comparison protocol before generating test labels. Of 584 new proposals, 227 yielded a complete four-band PHOEBE 2.5.4 panel. The other 357 were recorded as refusals without replacements. The 360 proposals spanning nine strata and 224 additional heated proposals serve different purposes. All filters of a system stayed together. Test neighborhoods were excluded from fitting and development.

The first table covers only the original nine-stratum draw. It reports coverage over complete native systems and paired median / 95th-percentile RMS on common returns.

| Band | Old returns | New returns | Old median / P95 | New median / P95 |
|---|---:|---:|---:|---:|
| OGLE-IV I | 159/159 | 159/159 | 0.202% / 1.333% | 0.202% / 1.063% |
| Gaia DR3 G | 159/159 | 159/159 | 0.237% / 1.421% | 0.237% / 1.386% |
| Kepler/K2 | 159/159 | 159/159 | 0.227% / 1.477% | 0.227% / 1.350% |

For the prespecified target, we pooled only irradiated broad hot systems across the two draws. We calculated RMS across all three survey bands and all phases per system, then took the 95th percentile. The old and new values were **3.577% and 2.002%** on 82 paired systems in 19 neighborhoods. The 95% interval for the reduction was 0.672 to 3.171 percentage points using 5,000 paired neighborhood resamples. The paired interval supports a reduction in the shared error measure. Subgroup evidence can be weaker.

| Heated target | Old → new P95 | 95% interval for reduction, percentage points | Paired systems |
|---|---|---|---:|
| OGLE-IV I · blackbody | 3.925% → 2.350% | 0.000 to 3.833 | 44 |
| Gaia DR3 G · blackbody | 4.272% → 1.574% | 0.487 to 3.180 | 44 |
| Kepler/K2 · blackbody | 4.322% → 1.631% | 0.532 to 3.381 | 44 |
| OGLE-IV I · TMAP | 2.684% → 1.279% | 0.297 to 2.914 | 38 |
| Gaia DR3 G · TMAP | 3.577% → 2.254% | 0.329 to 3.817 | 38 |
| Kepler/K2 · TMAP | 3.705% → 2.259% | 0.328 to 3.937 | 38 |

Photometric minima use the original prominence threshold of 0.0001 over two adjacent samples. A shallow dip can be present without projected overlap. Counts below are primary / secondary, evaluated on common heated returns within each filter.

| Band | Old → new misses | Old → new spurious dips |
|---|---|---|
| OGLE-IV I | 1/12 → 1/10 | 0/0 → 0/0 |
| Gaia DR3 G | 1/9 → 1/10 | 0/3 → 0/4 |
| Kepler/K2 | 1/12 → 1/12 | 0/3 → 0/4 |

Matched mean absolute timing and width errors stayed within the one-bin allowance on the combined heated sample. The experiment is for visual preview only. Use native calculations for scientific results. The Kepler comparison excludes exposure averaging and aperture dilution. KIC 4544587 uses a 1,765.5-second window after prediction. The Th 3-15 K2 data remain observations only.

The [model manifest](../site/experiment/classic-multiband/manifest.json) contains the checksums and selection receipt identifier. [The Python reference](../tests/survey_heating_reference.py) replays the calculation for browser parity. The underlying band models are unchanged.
