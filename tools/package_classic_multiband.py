"""Assemble a browser bundle from two immutable phoebe-lab-preview Git trees."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/experiment/classic-multiband"
REVIEW = "395148bebcc23737ec2c8a2f627355488adea456"
CLASSIC = "0db1572c453043a95089eaebcd927245bdca7a34"
EXPERIMENT = "experiments/classic_multiband"


def read(revision, path):
    return subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT)


def package():
    OUT.mkdir(parents=True, exist_ok=True)
    pins = json.loads(read(REVIEW, f"{EXPERIMENT}/inputs/pins.json"))
    assert pins["classic_runtime_commit"] == CLASSIC
    checksums = {path: digest for digest, path in
                 (row.split() for row in read(REVIEW, f"{EXPERIMENT}/SHA256SUMS").decode().splitlines())}
    files = {}
    for path, digest in checksums.items():
        if path == "inputs/brightness.npz" or (path.startswith("models/") and path.endswith(".npz")):
            data = read(REVIEW, f"{EXPERIMENT}/{path}")
            assert hashlib.sha256(data).hexdigest() == digest
            name = Path(path).name
            (OUT / name).write_bytes(data)
            files[name] = digest
    assert len(files) == 61
    roche = read(CLASSIC, "site/experiment/four-preview/kernel.wasm")
    (OUT / "roche.wasm").write_bytes(roche)
    files["roche.wasm"] = hashlib.sha256(roche).hexdigest()
    manifest = dict(review=REVIEW, classic=CLASSIC, bands=pins["passbands"], sha256=files)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    package()
