# PHOEBE Lab development tasks

- [x] Publish the Cousins R and SDSS u, i and z corpus and the v0.2.3 previews with separate Direct and Classic + Δ checks.
- [x] Check Johnson U eclipse reconstruction on the existing development sample.
- [x] Qualify 2MASS J across the four machines before H and Ks. Keep Johnson J separate.
- [x] Add INT/WFC i across the six model families using the ING throughput and photon weighting.
- [x] [Test Ou 5](ou5.md) near its starting parameters for every selectable model band. Check instant previews during slider moves, cross-filter shape comparisons and the exact native handoff with individual exposure times.
- [ ] Improve hot-primary previews. Use ordinary detached systems as the benchmark for coverage, curve RMS, eclipse depth, width, timing and missed or false events. Score blackbody and TMAP sdO primaries separately, including strongly heated companions. Publish the remaining limitations.
- [ ] Improve eclipse timing for flat minima and strongly heated secondary eclipses. Keep the current interpolation experiment disabled. Preserve the 48 unused Ou 5 checks for a frozen successor.
- [x] Verify each new corpus addition from a separate GitHub checkout and release only validated combinations in the development notebook.

## Hot-primary acceptance checks

- Compare the same geometry, data split and filter for each method. Count every refusal separately from errors on returned curves. Report coverage and paired errors for ordinary detached, hot blackbody and TMAP sdO primaries and split out the extra heated binaries.
- Keep the Ou 5 presets separate from the general models. Check all three WFC observation sets and the effect of changing the model passband. Preserve the original exposure-integrated native results. Mark a cross-filter overlay as a shape comparison and keep automatic fitting disabled for it.
- Evaluate changes only on synthetic native PHOEBE curves with held-out systems. Use the measured photometry to check import, rendering and the handoff to native calculations.

## Current Direct benchmark

All rows use detached binaries with CK2004 companions. Each binary contributes four filter results per study. The balanced panel uses 48 binaries per primary atmosphere. The extra heated panel has 36 per hot atmosphere. RMS is a fraction of median native flux. Eclipse counts use returned curves only. These checks describe each panel and do not establish how an individual observed binary will perform.

The [full table](hot-baseline.csv) includes the errors in eclipse depth, width and timing for each filter. [Rebuild the table](hot_baseline.py) from the independent rows and the frozen family decisions. The original scorecards also report the two methods on matched systems.

| Study | Sample | Primary | Returned | Median RMS | p95 RMS | Primary missed / false | Secondary missed / false |
|---|---|---|---:|---:|---:|---:|---:|
| [Cousins R and SDSS](optical/README.md) | balanced | CK2004 | 192/192 | 0.109% | 0.691% | 1 / 1 | 0 / 6 |
| [Cousins R and SDSS](optical/README.md) | balanced | Blackbody | 192/192 | 0.244% | 0.593% | 0 / 0 | 8 / 4 |
| [Cousins R and SDSS](optical/README.md) | balanced | TMAP sdO | 191/192 | 0.268% | 1.214% | 0 / 0 | 10 / 0 |
| [Cousins R and SDSS](optical/README.md) | supplement | Blackbody | 144/144 | 0.595% | 1.979% | 3 / 0 | 18 / 1 |
| [Cousins R and SDSS](optical/README.md) | supplement | TMAP sdO | 144/144 | 0.619% | 2.322% | 1 / 0 | 16 / 7 |
| [2MASS and INT/WFC i](infrared/README.md) | balanced | CK2004 | 192/192 | 0.091% | 0.371% | 0 / 0 | 0 / 6 |
| [2MASS and INT/WFC i](infrared/README.md) | balanced | Blackbody | 192/192 | 0.208% | 0.646% | 0 / 0 | 5 / 7 |
| [2MASS and INT/WFC i](infrared/README.md) | balanced | TMAP sdO | 192/192 | 0.217% | 0.832% | 0 / 0 | 12 / 0 |
| [2MASS and INT/WFC i](infrared/README.md) | supplement | Blackbody | 144/144 | 0.756% | 1.723% | 1 / 0 | 14 / 3 |
| [2MASS and INT/WFC i](infrared/README.md) | supplement | TMAP sdO | 144/144 | 0.451% | 1.657% | 2 / 0 | 18 / 4 |
