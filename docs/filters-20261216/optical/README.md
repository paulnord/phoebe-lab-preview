# Cousins R and SDSS u, i and z

The [native corpus addition](https://github.com/paulnord/phoebe-native-corpus/tree/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216) contains 40,000 new curves on the protected 10,000 binaries. The four passbands use the same checked PHOEBE tables as the native development examples. The two U filters and the different i and I responses retain their separate identities. [Response records](https://github.com/paulnord/phoebe-native-corpus/blob/8839be226b68b83e3ce865998c7419266f75a144/batches/filters-20261216/provenance/responses.json) include source, convention and SHA-256. The [selection freeze](freeze.json) preceded all independent native calculations for this panel.

## Development availability

The original study used Classic V by default. [Version 0.2.6](../../GRAZING_MESH.md) uses Direct. The menu allows **Direct**, **Classic + Δ**, both or neither for the current filter, geometry and primary atmosphere. Each row here has a CK2004 companion. Both hot rows are detached. The separate two-blackbody configurations remain native only. Classic + Δ also requires a valid Classic V curve for the individual system.

| Family | Cousins R | SDSS u | SDSS i | SDSS z |
|---|---|---|---|---|
| Detached CK2004 | Both | Both | Both | Both |
| Contact CK2004 | Direct | Direct | Direct | Direct |
| Primary donor CK2004 | Direct | Direct | Direct | Direct |
| Secondary donor CK2004 | Direct | Direct | Direct | Direct |
| Hot blackbody | Both | Direct | Both | Both |
| TMAP sdO | Direct | Direct | Direct | Direct |

## Matched independent errors

The table compares **traditional Direct** and **Classic V plus the learned correction**. It includes every eligible pairing, even if the final release checks disabled a method. The reference sample contains 288 successful native systems from 804 attempts. The 216-system balanced panel and the 72-system heated supplement are reported separately in [scores.csv](scores/scores.csv). The table below combines them. The hot families have extra weight in this combined result.

Each RMS measures error across 512 phases in units of the native median flux. The return counts cover all successful native panels. The paired column counts systems where both predictions were finite and positive. Median and p95 use precisely those systems. Small paired subsets cannot support general performance claims.

| Band | Family | Direct returns | Classic + Δ returns | Paired | Direct median / p95 | Classic + Δ median / p95 |
|---|---|---:|---:|---:|---:|---:|
| Cousins R | All | 288/288 | 65/288 | 65 | 0.160% / 0.656% | 0.230% / 0.923% |
| SDSS u | All | 286/288 | 65/288 | 65 | 0.205% / 0.937% | 0.259% / 1.302% |
| SDSS i | All | 288/288 | 65/288 | 65 | 0.153% / 0.537% | 0.221% / 0.897% |
| SDSS z | All | 288/288 | 65/288 | 65 | 0.137% / 0.503% | 0.236% / 0.875% |

| Band | Family | Direct returns | Classic + Δ returns | Paired | Direct median / p95 | Classic + Δ median / p95 |
|---|---|---:|---:|---:|---:|---:|
| Cousins R | Detached CK2004 | 48/48 | 39/48 | 39 | 0.102% / 0.424% | 0.150% / 0.845% |
| Cousins R | Contact CK2004 | 24/24 | 1/24 | 1 | 0.470% / 0.470% | 1.259% / 1.259% |
| Cousins R | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| Cousins R | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.702% / 0.789% | 0.290% / 0.467% |
| Cousins R | Hot blackbody | 84/84 | 22/84 | 22 | 0.265% / 0.412% | 0.263% / 0.397% |
| Cousins R | TMAP sdO | 84/84 | 0/84 | 0 | — | — |
| SDSS u | Detached CK2004 | 48/48 | 39/48 | 39 | 0.170% / 0.994% | 0.216% / 1.146% |
| SDSS u | Contact CK2004 | 24/24 | 1/24 | 1 | 0.733% / 0.733% | 1.078% / 1.078% |
| SDSS u | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| SDSS u | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.769% / 1.610% | 0.582% / 1.278% |
| SDSS u | Hot blackbody | 83/84 | 22/84 | 22 | 0.257% / 0.575% | 0.272% / 0.435% |
| SDSS u | TMAP sdO | 83/84 | 0/84 | 0 | — | — |
| SDSS i | Detached CK2004 | 48/48 | 39/48 | 39 | 0.094% / 0.368% | 0.150% / 0.786% |
| SDSS i | Contact CK2004 | 24/24 | 1/24 | 1 | 0.357% / 0.357% | 1.204% / 1.204% |
| SDSS i | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| SDSS i | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.683% / 0.756% | 0.268% / 0.431% |
| SDSS i | Hot blackbody | 84/84 | 22/84 | 22 | 0.240% / 0.447% | 0.267% / 0.380% |
| SDSS i | TMAP sdO | 84/84 | 0/84 | 0 | — | — |
| SDSS z | Detached CK2004 | 48/48 | 39/48 | 39 | 0.085% / 0.319% | 0.150% / 0.768% |
| SDSS z | Contact CK2004 | 24/24 | 1/24 | 1 | 0.304% / 0.304% | 1.178% / 1.178% |
| SDSS z | Primary donor CK2004 | 24/24 | 0/24 | 0 | — | — |
| SDSS z | Secondary donor CK2004 | 24/24 | 3/24 | 3 | 0.587% / 0.684% | 0.271% / 0.404% |
| SDSS z | Hot blackbody | 84/84 | 22/84 | 22 | 0.230% / 0.443% | 0.268% / 0.381% |
| SDSS z | TMAP sdO | 84/84 | 0/84 | 0 | — | — |

## Combinations needing work

| Band | Family | Disabled method | Failed check |
|---|---|---|---|
| Cousins R | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS · test fewer than 20 paired systems |
| SDSS u | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS i | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems |
| SDSS z | Contact CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS · test fewer than 20 paired systems |
| Cousins R | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS u | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS i | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS z | Primary donor CK2004 | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| Cousins R | Secondary donor CK2004 | Classic + Δ | dev pooled RMS · test fewer than 20 paired systems |
| SDSS u | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| SDSS i | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| SDSS z | Secondary donor CK2004 | Classic + Δ | test fewer than 20 paired systems |
| SDSS u | Hot blackbody | Classic + Δ | dev coverage |
| Cousins R | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS u | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS i | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |
| SDSS z | TMAP sdO | Classic + Δ | dev fewer than 20 paired systems, pooled RMS, p95 RMS · test fewer than 20 paired systems, pooled RMS, p95 RMS |

## Native coverage on independent proposals

The native engine accepted 288 of 804 proposed systems. [First reported failures by system, component, atmosphere, passband and time](scores/native-locations.csv) are separate from model coverage. A failure in Johnson V stops the joint calculation before the additional bands can be assessed. A mesh failure affects the shared surface. These failures count against native success and do not enter a prediction loss. No change of atmosphere, mesh or filter was made to recover these cases.

## Method checks

The release check compares the frozen enhanced Direct fit with traditional Direct across a whole family. It retains traditional Direct when the enhancement fails. The per-band checks then compare that Direct choice with the physical disc prior, and compare the corrected curve with uncorrected Classic V. Details are in the [predeclared protocol](../protocol.md), [family checks](scores/family-checks.csv), [method checks](scores/method-checks.csv) and [browser parity tests](scores/browser-parity.json). Results for the released subset are descriptive because those checks use the independent set.

## Audit files

- [Attempts, host and failure reasons](results/attempts.csv) and [independent native flux and applied settings](independent-native.zip) retain the test members separately from the training corpus. Use the same test systems for every band. See the [ordered design](design.jsonl.gz).
- [Development predictions and event scores](results/validation-curves.csv.gz) and [independent prediction scores](results/blind-curves.csv.gz) have one row per system, method and band. A refusal has an empty RMS. The event flag `invented` means a false eclipse.
- [Full scorecard](scores/scores.csv) gives availability, median, p95 and pooled RMS, plus primary and secondary missed and false eclipse counts and depth, width and timing errors. Filter `compared_with` to `available` for all returns. Matched comparisons use common systems and jointly matched events for width and timing. Depth is in normalized flux. Width and timing are in orbital cycles. `area` includes the region and family, and `section` distinguishes development, independent, balanced and supplemented results.
- [Paired 95% intervals](scores/comparison-bootstrap.csv) use 5,000 draws of whole neighborhoods, keeping the filter panels together. Delta is the second method's pooled RMS minus the first. [Released model hashes](scores/models.json) identify the files in the [runtime](../../../site/experiment/classic-multiband/manifest.json). The runtime also pins the combined brightness table.
