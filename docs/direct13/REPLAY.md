# Reproduce the 13-filter development selection

These scripts reproduce the model choices that preceded independent testing. The [family checks](family-checks.csv) determine which choices reached the notebook. The [frozen file list](freeze.json) identifies selected files. Scratch output from the first pass may include unused alternatives.

## Inputs

Use the two published experiments to stage their full training and validation samples. Both have a 512-point phase grid and share the same physical systems.

- [Ten-filter training inputs and instructions](https://github.com/paulnord/phoebe-lab-preview/tree/395148bebcc23737ec2c8a2f627355488adea456/experiments/classic_multiband)
- [Survey training inputs, pinned corpus and Python modules](https://github.com/paulnord/phoebe-lab-preview/tree/75ebf6cf9e73981509393300a840dd1b53616c3f/experiments/survey3)
- [Development baseline](https://github.com/paulnord/phoebe-lab-preview/tree/20af3811bdfcecff73cfc35c3fcb6b647e3c9244)

Use Python with NumPy and SciPy. Copy this directory to a scratch location and run the following commands there. Set `LAB` to the baseline checkout, `TEN` and `MB_WORK` to the respective ten-filter and survey work directories, and `SURVEY_BENCH` to the survey checkout’s `experiments/survey3` directory. Both work directories should contain `train.jsonl`, `validation.jsonl`, `full/train` and `full/validation`.

```bash
export BASE_COMMIT=20af3811bdfcecff73cfc35c3fcb6b647e3c9244
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$SURVEY_BENCH"
mkdir -p joined analysis candidates final
python3 prepare.py
for family in contact semi_primary semi_secondary detached blackbody tmap_sdO
do
    python3 code/train13.py "$family"
    python3 code/choose.py "$family"
done
for family in detached semi_secondary tmap_sdO
do
    python3 code/extend.py "$family"
done
```

Compare the records in `analysis/*.json` with [selection.csv](selection.csv). A kernel index of −1 retains the original Fourier regression. A thermal entry of `base` retains the existing heating behavior. The scale vectors and regularization settings appear in [train13.py](code/train13.py) and [extend.py](code/extend.py). For each selected model, check the numerical coefficients with tolerances appropriate for the BLAS implementation. The checksum list describes the original byte representation.

## Independent comparison

The [test protocol](protocol.md) defines the fixed quotas and model release checks. [design.jsonl.gz](design.jsonl.gz) contains the ordered input stream including unused reserves. [attempts.csv](attempts.csv) identifies the attempted prefix of each group. Keep these systems separate from future tuning. The [per-curve test scores](blind-curves.csv.gz) include both frozen predictions and abstentions. [Accepted files](accepted.json) lists the actual overrides in the development workbench.
