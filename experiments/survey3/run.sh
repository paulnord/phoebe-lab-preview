#!/usr/bin/env bash
set -euo pipefail
export MB_WORK="${MB_WORK:-$PWD/.work}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1
python3 prepare.py
python3 preflight.py
python3 audit.py
for role in train validation; do python3 stage.py "$role" --pilot; done
python3 batch.py --pilot --jobs 3
python3 pilot.py
for role in train validation; do python3 stage.py "$role"; done
python3 batch.py --hosts "${MB_HOSTS:-local}" --jobs 3
python3 score.py validation
python3 check_refit.py --jobs 3 --receipt results/refit-check.json
python3 lock.py freeze
python3 lock.py verify
