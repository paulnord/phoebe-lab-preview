#!/usr/bin/env bash
# Refit in a disposable review checkout. The released files serve as references.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
: "${MB_WORK:?Set MB_WORK to a scratch directory}"
: "${MB_CORPUS:?Set MB_CORPUS to the pinned native-corpus checkout}"
export MB_ARCHIVE="${MB_ARCHIVE:-$MB_CORPUS}"
mkdir -p "$MB_WORK"
python3 lock.py verify
cp results/selection-lock.json "$MB_WORK/published-selection-lock.json"
cp results/validation-metrics.csv "$MB_WORK/published-validation.csv"
python3 prepare.py
python3 alignment.py
python3 audit.py
python3 stage.py train --pilot
python3 stage.py validation --pilot
python3 batch.py --pilot
python3 pilot.py
python3 stage.py train
python3 stage.py validation
python3 batch.py --hosts "${MB_HOSTS:-local}"
python3 score.py validation
python3 - <<'PY'
import csv, os
from pathlib import Path
from math import isclose
def rows(path):
    with path.open() as f: return list(csv.DictReader(f))
old = rows(Path(os.environ["MB_WORK"])/"published-validation.csv")
new = rows(Path("results/validation-metrics.csv"))
for a,b in zip(old,new,strict=True):
    for k,v in a.items():
        if k.endswith(("_rms","_mae")) and v:
            assert isclose(float(v),float(b[k]),abs_tol=2e-8,rel_tol=1e-6),(k,v,b[k])
        else:
            assert v == b[k],(k,v,b[k])
PY
# Preserve the released lock and create a separate lock for the coefficients
# actually rebuilt on this BLAS implementation.
mv results/selection-lock.json "$MB_WORK/prior-selection-lock.json"
python3 lock.py freeze
python3 stage.py test
python3 score.py test
python3 report.py
