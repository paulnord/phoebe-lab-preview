# PHOEBE survey-filter benchmark

This experiment extends the [ten-band comparison](../classic_multiband/) to the exact `OGLE-IV:I`, `GaiaDR3:G`, and `Kepler:mean` responses in PHOEBE 2.5.4. It compares a traditional direct fit per band with a signed correction added to the existing Classic V prediction. Classic V remains the Lab default. Every new prediction is experimental.

[Results and eclipse errors](results/SUMMARY.md) · [Breakdown by geometry](results/by-geometry.md) · [Native corpus](https://github.com/paulnord/phoebe-native-corpus/tree/f0dc9b85c843e301eb0e2e58f355b855498c5893/batches/survey3-20261215) · [Input design before training](https://github.com/paulnord/phoebe-lab-preview/tree/fb325ef36576060a933c32b419c02b24d18b7a75/experiments/survey3) · [Frozen choices before the fresh test](https://github.com/paulnord/phoebe-lab-preview/tree/dafe710fef8a7d9fbbcf866ec096a1781716a7ee/experiments/survey3) · [Models](models)

### Preregistered design

The [protocol](inputs/protocol.md) fixes the training targets, tuning grid, abstention rules, test quotas and eclipse metrics. The [split](inputs/split.csv.gz) contains one row per protected physical setting with IDs for the three additions and original V. All ten original filters keep their original membership. Each of the new bands has 8,000 training systems and 2,000 validation systems. [Sampling and runtime pins](inputs/pins.json) · [Survey pilot](results/native-pilot.json) · [Joint V and survey pilot](results/blind-pilot.json)

The new input-only draw has 2,400 [ordered proposals](inputs/fresh-proposals.jsonl.gz), including reserves, across [nine strata](inputs/fresh-design.json). Select the first 40 complete four-band PHOEBE panels per stratum. Training and validation neighborhoods are excluded. Earlier blind neighborhoods remain test-only. Both successful and unsuccessful prior test proposals have an exclusion radius in physical coordinates. The minimum scaled Chebyshev distance from a new candidate to the historical source and older blind stream is 1.00047. The [overlap audit](results/overlap-audit.json) covers the whole new stream, including reserves. The output of the fresh test cannot affect the selected model or the notebook default.

The original grid starts at −0.5 and samples 512 distinct phases, with superior conjunction at index 256. The code never shifts native samples. All curves use their own native orbital median. Input features contain physical controls only. No observed magnitudes, normalization from a new target, or exact native prediction enters inference.

### Reproduction

Use a full Git checkout of this benchmark branch with Python, NumPy, SciPy, Playwright and its Chromium browser. Run in this directory. Set `PHOEBE_CHROMIUM` if using an existing executable. The saved test panels are sufficient for an independent evaluation.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MB_WORK="$PWD/.work"
sha256sum --quiet -c SHA256SUMS
python3 lock.py verify
python3 stage.py test
python3 score.py test
python3 verify_results.py
python3 report.py
```

The full training replay uses a disposable checkout. Set `MB_CORPUS` to the checkout pinned in [corpus.json](results/corpus.json) with both multiband batches. Set `MB_ARCHIVE` to the parent revision in [pins.json](inputs/pins.json) for the two historical parameter indexes. Run `./run.sh` with the included brightness tables and proposal stream. Rebuilding these optional inputs requires the native PHOEBE interpreter, the raw passband tables for `responses.py`, and the archived sampling code for `fresh_design.py`. [Independent refit validation](results/refit-check.json) · [Tuning trials](results/validation-tuning.json)

For fresh native replay, stage the corpus worker and passbands as described in the linked corpus. Set `MB_NATIVE_ROOT` to that directory and `MB_NATIVE_PYTHON` to the absolute native PHOEBE 2.5.4 interpreter path. After the training replay, run `python3 native.py generate --hosts local --slots 1`, then `python3 pack_fresh.py` and the evaluation commands above. [Frozen membership](inputs/fresh-split.csv.gz) · [Native input readbacks](inputs/fresh-metadata.jsonl.gz) · [Ordered attempts](results/fresh-attempts.csv)

For a standalone estimate, run `python3 predict.py inputs/example-settings.json --band Kepler:mean --method direct --output preview.json`. Use `--method corrected` to request the signed correction. The six families share the original orbital prior and use the exact throughput tables of each filter. The predictions describe relative shapes. The hot blackbody family assumes a CK2004 companion. Two-blackbody presets are outside this training set.
