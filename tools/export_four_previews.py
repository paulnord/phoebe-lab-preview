"""Export inference-only NumPy weights from the verified four-model training run."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export(run, out):
    out.mkdir(parents=True, exist_ok=True)
    schema = run / "shared/features.json"
    inputs_hash = digest(run / "shared/manifest.csv.gz")
    config = json.loads((run / "code/candidates.json").read_text())
    manifest = {"format": 1, "phases": 512, "phase_zero": "t0_supconj",
                "passband": "Johnson:V", "normalization": "native whole-orbit median",
                "corpus": config["batch_commit"], "runner": config["kit"],
                "training_manifest_sha256": inputs_hash, "features_sha256": digest(schema),
                "classic_workbench_commit": "084cb75438aa479a5407630ec4a3be5fbe4f50c0",
                "models": {}}
    (out / schema.name).write_bytes(schema.read_bytes())
    scaler = None
    for arch in ("dense", "wide", "deep", "circular"):
        folder = run / "models" / arch
        source = folder / "best.pt"
        meta = json.loads((folder / "full.json").read_text())
        if digest(source) != meta["checkpoint_sha256"] or meta["manifest_sha256"] != inputs_hash:
            raise ValueError(f"{arch} checkpoint or training manifest mismatch")
        # Load only the local trusted run after checking the checksum. The workbench never loads a pickle.
        ck = torch.load(source, map_location="cpu", weights_only=False)
        if ck["identity"]["architecture"] != arch or ck["progress"]["epoch"] != meta["best_epoch"]:
            raise ValueError(f"Wrong checkpoint for {arch}")
        arrays = {k.removeprefix("weights."): v.numpy() for k, v in ck["model"].items()}
        save = out / f"{arch}.npz"
        np.savez_compressed(save, **arrays)
        pair = (ck["mean"], ck["std"])
        if scaler is None:
            scaler = pair
            np.savez_compressed(out / "scaling.npz", mean=pair[0], std=pair[1])
        else:
            for x, y in zip(scaler, pair):
                np.testing.assert_array_equal(x, y)
        manifest["models"][arch] = {"file": save.name, "sha256": digest(save),
                                    "checkpoint_sha256": digest(source), "epoch": meta["best_epoch"],
                                    "harmonics": None if arch == "circular" else config["harmonics"]}
    manifest["scaling_sha256"] = digest(out / "scaling.npz")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    export(args.run, args.out)
