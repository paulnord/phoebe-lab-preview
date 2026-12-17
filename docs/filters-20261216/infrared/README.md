# 2MASS J, H and Ks plus INT/WFC i

The [native corpus addition](https://github.com/paulnord/phoebe-native-corpus/tree/0783edc29e66b094f1993065fc9ae111e1655905/batches/2mass-wfc-20261216) contains 40,000 new curves on the protected 10,000 binaries. 2MASS J is distinct from Johnson J. The photon factor is already present in the [IPAC response](https://www.ipac.caltech.edu/2mass/releases/allsky/doc/sec6_4a.html). PHOEBE integrates the three 2MASS responses with energy weighting and the [ING INT/WFC i throughput](https://www.ing.iac.es/astronomy/instruments/wfc/int_wfc_i.txt) with photon weighting. See the [protocol addendum](infrared-protocol.md). [Response records](https://github.com/paulnord/phoebe-native-corpus/blob/0783edc29e66b094f1993065fc9ae111e1655905/batches/2mass-wfc-20261216/provenance/responses.json) include source, convention and SHA-256. The [selection freeze](freeze.json) preceded all independent native calculations for this panel.

## Development availability

The original study used Classic V by default. [Version 0.2.6](../../GRAZING_MESH.md) uses Direct. The menu allows **Direct**, **Classic + Δ**, both or neither for the current filter, geometry and primary atmosphere. Each row here has a CK2004 companion. Both hot rows are detached. The separate two-blackbody configurations remain native only. Classic + Δ also requires a valid Classic V curve for the individual system.

| Family | 2MASS J | 2MASS H | 2MASS Ks | INT/WFC i |
|---|---|---|---|---|
| Detached CK2004 | Both | Both | Both | Both |
| Contact CK2004 | Direct | Direct | Direct | Direct |
| Primary donor CK2004 | Direct | Direct | Direct | Direct |
| Secondary donor CK2004 | Direct | Direct | Direct | Direct |
| Hot blackbody | Both | Both | Both | Both |
| TMAP sdO | Direct | Direct | Direct | Direct |

## Matched independent errors

The table compares **traditional Direct** and **Classic V plus the learned correction**. It includes every eligible pairing, even if the final release checks disabled a method. The reference sample contains 288 successful native systems from 288 attempts. The 216-system balanced panel and the 72-system heated supplement are reported separately in [scores.csv](scores/scores.csv). The table below combines them. The hot families have extra weight in this combined result.

Each RMS measures error across 512 phases in units of the native median flux. The return counts cover all successful native panels. The paired column counts systems where both predictions were finite and positive. Median and p95 use precisely those systems. Small paired subsets cannot support general performance claims.

| Band | Family | Direct returns | Classic + Δ returns | Paired | Direct median / p95 | Classic + Δ median / p95 |
|---|---|---:|---:|---:|---:|---:|
| 2MASS J | All | 288/288 | 65/288 | 65 | 0.137% / 0.428% | 0.235% / 0.807% |
| 2MASS H | All | 288/288 | 65/288 | 65 | 0.120% / 0.376% | 0.223% / 0.757% |
| 2MASS Ks | All | 288/288 | 65/288 | 65 | 0.119% / 0.351% | 0.236% / 0.748% |
| INT/WFC i | All | 288/288 | 65/288 | 65 | 0.154% / 0.530% | 0.208% / 0.893% |

| Band | Family | Direct returns | Classic + Δ returns | Paired | Direct median / p95 | Classic + Δ median / p95 |
|---|---|---:|---:|---:|---:|---:|
| 2MASS J | Detached CK2004 | 48/48 | 39/48 | 39 | 0.084% / 0.318% | 0.152% / 0.761% |
| 2MASS J | Contact CK2004 | 24/24 | 1/24 | 1 | 0.234% / 0.234% | 1.158% / 1.158% |
| 2MASS J | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| 2MASS J | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.443% / 0.692% | 0.294% / 0.458% |
| 2MASS J | Hot blackbody | 84/84 | 22/84 | 22 | 0.173% / 0.353% | 0.259% / 0.576% |
| 2MASS J | TMAP sdO | 84/84 | 0/84 | 0 | — | — |
| 2MASS H | Detached CK2004 | 48/48 | 39/48 | 39 | 0.097% / 0.370% | 0.170% / 0.718% |
| 2MASS H | Contact CK2004 | 24/24 | 1/24 | 1 | 0.175% / 0.175% | 1.120% / 1.120% |
| 2MASS H | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| 2MASS H | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.305% / 0.512% | 0.436% / 0.531% |
| 2MASS H | Hot blackbody | 84/84 | 22/84 | 22 | 0.166% / 0.373% | 0.215% / 0.463% |
| 2MASS H | TMAP sdO | 84/84 | 0/84 | 0 | — | — |
| 2MASS Ks | Detached CK2004 | 48/48 | 39/48 | 39 | 0.091% / 0.324% | 0.172% / 0.687% |
| 2MASS Ks | Contact CK2004 | 24/24 | 1/24 | 1 | 0.166% / 0.166% | 1.139% / 1.139% |
| 2MASS Ks | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| 2MASS Ks | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.346% / 0.498% | 0.476% / 0.531% |
| 2MASS Ks | Hot blackbody | 84/84 | 22/84 | 22 | 0.158% / 0.348% | 0.252% / 0.453% |
| 2MASS Ks | TMAP sdO | 84/84 | 0/84 | 0 | — | — |
| INT/WFC i | Detached CK2004 | 48/48 | 39/48 | 39 | 0.092% / 0.362% | 0.150% / 0.779% |
| INT/WFC i | Contact CK2004 | 24/24 | 1/24 | 1 | 0.343% / 0.343% | 1.198% / 1.198% |
| INT/WFC i | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| INT/WFC i | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.666% / 0.760% | 0.269% / 0.431% |
| INT/WFC i | Hot blackbody | 84/84 | 22/84 | 22 | 0.239% / 0.448% | 0.267% / 0.377% |
| INT/WFC i | TMAP sdO | 84/84 | 0/84 | 0 | — | — |

## Combinations needing work

| Band | Family | Disabled method | Failed check |
|---|---|---|---|
| 2MASS J | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems · test fewer than 20 paired systems |
| 2MASS H | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems · test fewer than 20 paired systems |
| 2MASS Ks | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems · test fewer than 20 paired systems |
| INT/WFC i | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems |
| 2MASS J | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| 2MASS H | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| 2MASS Ks | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| INT/WFC i | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| 2MASS J | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| 2MASS H | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| 2MASS Ks | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| INT/WFC i | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| 2MASS J | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| 2MASS H | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| 2MASS Ks | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| INT/WFC i | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |

## Native coverage on independent proposals

The native engine accepted 288 of 288 proposed systems. [First reported failures by system, component, atmosphere, passband and time](scores/native-locations.csv) are separate from model coverage. These attempts reuse the 288 accepted V references from the original 804 proposals. The [516 original refusals](../optical/scores/native-locations.csv) had no qualifying matched V panel and are retained separately. No new-band result is imputed for them. A mesh failure affects the shared surface. These failures count against native success and do not enter a prediction loss. No change of atmosphere, mesh or filter was made to recover these cases.

See the [atmosphere settings and system-level warnings](../README.md#atmospheres-and-numerical-warnings) for the parent grid-edge behavior.

## Method checks

The release check compares the frozen enhanced Direct fit with traditional Direct across a whole family. It retains traditional Direct when the enhancement fails. The per-band checks then compare that Direct choice with the physical disc prior, and compare the corrected curve with uncorrected Classic V. Details are in the [predeclared protocol](../protocol.md), [family checks](scores/family-checks.csv), [method checks](scores/method-checks.csv) and [browser parity tests](scores/browser-parity.json). Results for the released subset are descriptive because those checks use the independent set.

## Audit files

- [Attempts, host and failure reasons](results/attempts.csv) and [independent native flux and applied settings](independent-native.zip) retain the test members separately from the training corpus. Use the same test systems for every band. See the [ordered design](design.jsonl.gz).
- [Development predictions and event scores](results/validation-curves.csv.gz) and [independent prediction scores](results/blind-curves.csv.gz) have one row per system, method and band. A refusal has an empty RMS. The event flag `invented` means a false eclipse.
- [Full scorecard](scores/scores.csv) gives availability, median, p95 and pooled RMS, plus primary and secondary missed and false eclipse counts and depth, width and timing errors. Filter `compared_with` to `available` for all returns. Matched comparisons use common systems and jointly matched events for width and timing. Depth is in normalized flux. Width and timing are in orbital cycles. `area` includes the region and family, and `section` distinguishes development, independent, balanced and supplemented results.
- [Paired 95% intervals](scores/comparison-bootstrap.csv) use 5,000 draws of whole neighborhoods, keeping the filter panels together. Delta is the second method's pooled RMS minus the first. [Released model hashes](scores/models.json) identify the files in the [runtime](../../../site/experiment/classic-multiband/manifest.json). The runtime also pins the combined brightness table.
