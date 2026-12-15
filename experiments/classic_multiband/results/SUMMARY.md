# Classic multiband results

0 of 81 band and geometry combinations passed the validation rule. The corrected model lowered pooled RMS against Classic V in 9 of nine non-V bands on validation and 8 of nine on the fresh test. It beat the direct fit in 0 of nine on validation and 8 of nine on test. Each comparison uses precisely the same systems within a band.

Classic V returned a cold-start curve for 597/2000 validation systems and 119/360 fresh systems. All ten passbands use the same 512 phases for each system. The fresh test contains 40 systems in each of nine sampling regions and atmosphere combinations. The pooled comparison weights each returned system equally, so regions with greater Classic coverage contribute more.

## Flux RMS by passband

RMS is in units of orbital-median flux. Each column uses all 512 samples of every common returned curve in that band. N is the common system count. V has one baseline and a direct comparator.

| Passband | Val N | Val Classic V | Val V + Δ | Val direct | Test N | Test Classic V | Test V + Δ | Test direct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Johnson:V | 595 | 0.00600 | — | 0.00396 | 119 | 0.00469 | — | 0.00556 |
| Johnson:U | 595 | 0.01528 | 0.00832 | 0.00712 | 119 | 0.02030 | 0.00744 | 0.00612 |
| Johnson:B | 595 | 0.00906 | 0.00674 | 0.00514 | 119 | 0.00807 | 0.00548 | 0.00588 |
| SDSS:g | 595 | 0.00796 | 0.00651 | 0.00479 | 119 | 0.00677 | 0.00496 | 0.00578 |
| SDSS:r | 595 | 0.00567 | 0.00566 | 0.00361 | 119 | 0.00437 | 0.00464 | 0.00494 |
| Cousins:I | 597 | 0.00682 | 0.00535 | 0.00384 | 119 | 0.00547 | 0.00483 | 0.00489 |
| GaiaDR3:BP | 595 | 0.00700 | 0.00612 | 0.00421 | 119 | 0.00732 | 0.00497 | 0.00539 |
| GaiaDR3:RP | 597 | 0.00659 | 0.00539 | 0.00390 | 119 | 0.00517 | 0.00475 | 0.00488 |
| TESS:T | 597 | 0.00655 | 0.00539 | 0.00392 | 119 | 0.00511 | 0.00470 | 0.00488 |
| Johnson:J | 597 | 0.00970 | 0.00509 | 0.00299 | 119 | 0.00894 | 0.00457 | 0.00535 |

## Where Classic can supply a V baseline

Native PHOEBE produced complete ten-band panels for 360 of 924 ordered fresh proposals. The table gives Classic coverage among those completed panels. The accuracy measurements apply to systems that PHOEBE could solve in every passband. [Native refusal reasons by proposal](fresh-attempts.csv)

| Region and atmosphere | Classic validation returned / eligible | Classic fresh returned / eligible | Native fresh complete / attempted |
|---|---:|---:|---:|
| Contact | 10/300 | 2/40 | 40/104 |
| Detached | 201/300 | 24/40 | 40/124 |
| Broad hot · blackbody | 10/159 | 6/40 | 40/122 |
| Broad hot · tmap_sdO | 0/141 | 0/40 | 40/124 |
| Semi-detached, primary donor | 0/300 | 1/40 | 40/77 |
| Semi-detached, secondary donor | 58/300 | 13/40 | 40/81 |
| Eccentric grazing | 197/250 | 33/40 | 40/140 |
| M 3-1 · blackbody | 121/127 | 40/40 | 40/79 |
| M 3-1 · tmap_sdO | 0/123 | 0/40 | 40/73 |

## Eclipse errors on validation and the fresh test

The corrected curve is compared with native PHOEBE for primary and secondary conjunctions. Depth MAE uses normalized flux and counts an absent event as zero depth. Width is full width at half prominence. Width and circular timing MAE use matched events and are in orbital cycles. Counts are photometric misses and inventions.

| Band | Val depth | Val width | Val timing | Val missed / invented | Test depth | Test width | Test timing | Test missed / invented |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Johnson:V | 0.00664 | 0.01892 | 0.01825 | 17 / 17 | 0.00617 | 0.01601 | 0.01335 | 0 / 5 |
| Johnson:U | 0.00866 | 0.02336 | 0.02178 | 6 / 25 | 0.00771 | 0.01627 | 0.01346 | 1 / 5 |
| Johnson:B | 0.00721 | 0.02023 | 0.01937 | 10 / 25 | 0.00656 | 0.01464 | 0.01332 | 0 / 6 |
| SDSS:g | 0.00700 | 0.01914 | 0.01935 | 13 / 22 | 0.00631 | 0.01533 | 0.01452 | 0 / 6 |
| SDSS:r | 0.00637 | 0.01889 | 0.01919 | 15 / 14 | 0.00605 | 0.01516 | 0.01404 | 1 / 4 |
| Cousins:I | 0.00630 | 0.01971 | 0.02009 | 12 / 10 | 0.00601 | 0.01625 | 0.01396 | 2 / 3 |
| GaiaDR3:BP | 0.00670 | 0.01932 | 0.01963 | 10 / 17 | 0.00621 | 0.01435 | 0.01421 | 0 / 6 |
| GaiaDR3:RP | 0.00632 | 0.01972 | 0.02002 | 12 / 10 | 0.00596 | 0.01577 | 0.01411 | 2 / 3 |
| TESS:T | 0.00633 | 0.01938 | 0.01993 | 12 / 11 | 0.00596 | 0.01568 | 0.01413 | 2 / 3 |
| Johnson:J | 0.00612 | 0.02087 | 0.02016 | 14 / 8 | 0.00609 | 0.01617 | 0.01358 | 0 / 4 |

The regional tables include the direct model over its full returned cohort, including systems for which Classic V declines. The two metric files contain separate primary and secondary errors and all three methods on both the common and available cohorts. The per-system files identify each missed or invented event. [Regional tables](by-geometry.md) · [Validation metrics](validation-metrics.csv) · [Fresh-test metrics](test-metrics.csv) · [Validation decisions and paired intervals](validation-decisions.csv) · [Fresh-test gains](test-comparison.csv) · [Validation event flags](validation-curves.csv.gz) · [Fresh-test event flags](test-curves.csv.gz)
