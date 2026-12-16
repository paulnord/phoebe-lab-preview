"""Rebuild the 13-band browser bundle from three immutable Git trees."""
import hashlib
import io
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/experiment/classic-multiband"
REVIEW = "395148bebcc23737ec2c8a2f627355488adea456"
SURVEY = "75ebf6cf9e73981509393300a840dd1b53616c3f"
CLASSIC = "0db1572c453043a95089eaebcd927245bdca7a34"


def read(revision, path):
    return subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)


def experiment(revision, directory):
    prefix = f"experiments/{directory}"
    pins = json.loads(read(revision, f"{prefix}/inputs/pins.json"))
    assert pins["classic_runtime_commit"] == CLASSIC
    sums = {path: digest for digest, path in
            (row.split() for row in read(revision, f"{prefix}/SHA256SUMS").decode().splitlines())}
    payloads = {}
    for path, digest in sums.items():
        if path == "inputs/brightness.npz" or (path.startswith("models/") and path.endswith(".npz")):
            data = read(revision, f"{prefix}/{path}")
            assert hashlib.sha256(data).hexdigest() == digest
            payloads[Path(path).name] = data
    with np.load(io.BytesIO(payloads.pop("brightness.npz")), allow_pickle=False) as b:
        assert b["passbands"].tolist() == pins["passbands"]
        return payloads, pins["passbands"], b["log_t"], b["log_i"]


def package():
    original, first, temps, lookup = experiment(REVIEW, "classic_multiband")
    survey, extra, temp2, addition = experiment(SURVEY, "survey3")
    assert len(original) == 60 and len(survey) == 18 and not original.keys() & survey.keys()
    assert extra == ["Johnson:V", "OGLE-IV:I", "GaiaDR3:G", "Kepler:mean"]
    assert np.array_equal(temps, temp2) and np.array_equal(lookup[:,0], addition[:,0])
    bands = first + extra[1:]
    buffer = io.BytesIO()
    np.savez_compressed(buffer, log_t=temps, log_i=np.concatenate([lookup,addition[:,1:]],axis=1),
                        passbands=bands)
    # Model-internal indices are local to each experiment. The browser selects
    # the merged brightness row by exact passband ID and preserves every NPZ byte.
    payloads = {**original, **survey, "brightness.npz":buffer.getvalue(),
                "roche.wasm":read(CLASSIC, "site/experiment/four-preview/kernel.wasm")}
    OUT.mkdir(parents=True, exist_ok=True)
    # The Direct overlays are versioned with the workbench. Validate every payload
    # before writing anything, including the original Classic correction arrays.
    expected = json.loads((OUT / "manifest.json").read_bytes())
    assert expected["bands"] == bands
    assert (expected["review"], expected["survey_review"], expected["classic"]) == (REVIEW, SURVEY, CLASSIC)
    for name in expected["direct_kernels"]:
        data = (OUT / name).read_bytes()
        with np.load(io.BytesIO(payloads[name])) as old, np.load(io.BytesIO(data)) as new:
            for key in old.files:
                if not key.startswith("direct_"):
                    assert np.array_equal(old[key], new[key])
        payloads[name] = data
    for name in expected["sha256"]:
        if name.endswith("-heating.json"):
            payloads[name] = (OUT / name).read_bytes()
    assert {k: hashlib.sha256(v).hexdigest() for k, v in payloads.items()} == expected["sha256"]
    for name, data in payloads.items():
        (OUT / name).write_bytes(data)


if __name__ == "__main__":
    package()
