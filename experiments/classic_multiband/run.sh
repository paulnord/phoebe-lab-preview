#!/usr/bin/env bash
# Rebuild from pinned inputs. MB_WORK points at a writable scratch directory.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
: "${MB_WORK:?Set MB_WORK to a scratch directory}"
: "${MB_CORPUS:?Set MB_CORPUS to the pinned native-corpus checkout}"
export MB_ARCHIVE="${MB_ARCHIVE:-$MB_CORPUS}"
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
# The committed fresh references are sufficient for an offline final replay.
# Rebuilt BLAS outputs can differ in low bits. First compare validation metrics
# with the release, then lock the rebuilt coefficients before reading the test.
if [[ -f results/selection-lock.json ]]; then
    cp results/selection-lock.json "$MB_WORK/published-selection-lock.json"
    mv results/selection-lock.json "$MB_WORK/prior-selection-lock.json"
fi
python3 lock.py freeze
python3 stage.py test
python3 score.py test
python3 report.py
