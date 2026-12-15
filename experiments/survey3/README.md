# PHOEBE survey-filter benchmark

This experiment extends the [ten-band comparison](../classic_multiband/) to the exact `OGLE-IV:I`, `GaiaDR3:G`, and `Kepler:mean` responses in PHOEBE 2.5.4. It compares a traditional direct fit per band with a signed correction added to the existing Classic V prediction. Classic V remains the Lab default. Every new prediction is experimental.

### Preregistered design

The [protocol](inputs/protocol.md) fixes the training targets, tuning grid, abstention rules, test quotas and eclipse metrics. The [split](inputs/split.csv.gz) contains one row per protected physical setting with IDs for the three additions and original V. All ten original filters keep their original membership. Each of the new bands has 8,000 training systems and 2,000 validation systems. [Sampling and runtime pins](inputs/pins.json) · [Survey pilot](results/native-pilot.json) · [Joint V and survey pilot](results/blind-pilot.json)

The new input-only draw has 2,400 [ordered proposals](inputs/fresh-proposals.jsonl.gz), including reserves, across [nine strata](inputs/fresh-design.json). Select the first 40 complete four-band PHOEBE panels per stratum. Training and validation neighborhoods are excluded. Earlier blind neighborhoods remain test-only. Both successful and unsuccessful prior test proposals have an exclusion radius in physical coordinates. The minimum scaled Chebyshev distance from a new candidate to the historical source and older blind stream is 1.00047. The [overlap audit](results/overlap-audit.json) covers the whole new stream, including reserves. The output of the fresh test cannot affect the selected model or the notebook default.

The original grid starts at −0.5 and samples 512 distinct phases, with superior conjunction at index 256. The code never shifts native samples. All curves use their own native orbital median. Input features contain physical controls only. No observed magnitudes, normalization from a new target, or exact native prediction enters inference.
