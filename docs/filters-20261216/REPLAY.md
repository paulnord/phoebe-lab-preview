# Reproduce the filter extension

Use a scratch copy of this directory and a separate copy of the original [13-filter replay](../direct13/REPLAY.md). The records contain synthetic native curves and physical parameters. The measured-light-curve import check is separate from this workflow.

## Training and model choice

1. Follow the 13-filter replay through `prepare.py` to stage `joined/train` and `joined/validation`. Set `D` to the directory containing those two folders. Set `MB_WORK` to the survey work directory with its original `train.jsonl` and `validation.jsonl` files. Retain their protected system and neighborhood IDs.
2. Set `PANEL` to the directory of the linked corpus addition in the native corpus checkout. Verify its `SHA256SUMS`. The reference implementation used Python 3.13 with NumPy, SciPy and pandas. The native runs used PHOEBE 2.5.4.
3. Work from the copy of `optical` or `infrared`. The original weights are frozen in the published [baseline](https://github.com/paulnord/phoebe-lab-preview/tree/0eda8004d41be8efa0e6f6477feba44c0d2b3b6f). Each panel carries a reduced Planck lookup with the original Johnson V column. Recalculate only the additional targets. The first column supplies native V and the V prior for the correction.

```bash
export BASE_COMMIT=0eda8004d41be8efa0e6f6477feba44c0d2b3b6f
export LAB="$PWD/baseline" PYTHONPATH="$PWD/code:$PWD/scripts"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 ../restore.py "$PANEL"
python3 scripts/join_wave.py native
python3 scripts/train_wave.py
```

`join_wave.py` recomputes the 17 physical inputs and the V prior and checks them against the original replay. The target for traditional Direct is the residual from the unlearned disc model in the selected band. For the corrected method, subtract the V residual from the band's residual. At inference the predicted color difference is added to an independently drawn Classic V curve. The model cannot correct an absent Classic V prediction.

`regress.py` fits both traditional methods. `train13.py`, `choose.py`, `thermal.py` and `extend.py` reproduce the published kernel, order and irradiation trials using the development set. These scripts do not fit a replacement for V. The chosen candidate and the traditional model are frozen before independent evaluation. Compare the choices in `analysis/*.json` and hashes from `freeze.json` with the published record. Numerical libraries can affect the last bits of the saved arrays.

## Independent evaluation

The stored proposal list includes unused reserves. Use `results/attempts.csv` to identify actual attempts, failures, the original host and the SHA-256 of each panel. The design uses an independent seed, excludes training and development neighborhoods and applies the physical distance screen to previous proposals. Each selected system is shared across filters and methods. The 216 balanced systems and the heated supplement have separate rows in the scorecard. Keep this sample on the test side for future work.

Run the following after the fit is frozen. Use the optical folder first. For the 2MASS and INT/WFC i comparison set `TEST_REFERENCE` to the absolute path of that optical folder, including the expanded `blind/` archive, and set `REUSE_TEST_V=1`. Both panels use the same native and Classic V curves. The [addendum](infrared/infrared-protocol.md) describes the four additional filters. `results/classic.npz` stores the result from the observation-independent [Classic browser harness](https://github.com/paulnord/phoebe-lab-preview/tree/75ebf6cf9e73981509393300a840dd1b53616c3f/experiments/survey3). To regenerate the Classic reference, run `scripts/classic_test.py` with that harness on the Python path and its pinned site checkout.

```bash
python3 -m zipfile -e independent-native.zip .
python3 scripts/assess_wave.py
python3 scripts/score_wave.py
python3 ../parity_reference.py
```

The [protocol](protocol.md) defines the checks and the event rule. A primary or secondary event needs at least two samples and prominence of 0.0001. The search uses periodic boundaries. A missed or false event contributes the full absolute depth difference. Timing and width use events matched by both models. A refusal has no RMS or event loss. Use the returned, scored and total columns together.

For browser parity, make the development checkout's `tests` directory and Playwright available in a fresh Python environment. Pass the survey experiment directory as an argument to `../browser_parity.py`. It verifies the browser's exact acceptances, refusals, grid and per-sample agreement with the released choices. `deploy.py` records how the development assets are assembled from the frozen files. Its output contains only methods that passed numerical checks. Browser parity is also required before publication.
