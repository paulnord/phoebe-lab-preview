"""Read the two original experiments and write this run into its own directory."""
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("JOINT_RESULTS", ROOT / ".qa/joint-hot-final"))
WIDE = Path(os.environ.get("HOT_WIDE", Path.home() / "phoebe-hot-wide"))
BRIDGE = Path(os.environ.get("M31_EXPERIMENT", Path.home() / "phoebe-m31-bridge/experiments/m31-bridge"))
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
os.environ.update(HOT_WIDE=str(WIDE), PHOEBE_PBDIR=str(WIDE / "tables"),
                  PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE", PHOEBE_ENABLE_PLOTTING="FALSE",
                  PYTHONDONTWRITEBYTECODE="1")
sys.dont_write_bytecode = True
sys.path[:0] = [str(BRIDGE), str(WIDE / "src"), str(WIDE / "kit")]
MODES = ("blackbody", "tmap_sdO")
ZONES = ("m31", "middle", "overlap")
FIELDS = ("inclination", "period", "primary_mass", "mass_ratio", "radius_primary", "radius_secondary",
          "primary_teff", "temperature_ratio", "hot_efficiency")

def read(path):
    return json.loads(path.read_bytes())

def rows(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        return [json.loads(line) for line in f]

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
    tmp.replace(path)

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def geometry(p):
    return tuple(round(p[k], 11) for k in FIELDS)
