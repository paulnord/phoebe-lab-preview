"""Shared paths, source pins, and deterministic serialization."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
WORK = Path(os.environ.get("MB_WORK", HERE / ".work")).resolve()
CORPUS = Path(os.environ.get("MB_CORPUS", WORK / "corpus")).resolve()
BATCH = CORPUS / "batches/multiband-10k-20261211"
EXT = CORPUS / "batches/survey3-20261215"
CORPUS_REV = "c55e3b5ace11ee742a67e9beff1b92c3b239541e"
CLASSIC_REV = "0db1572c453043a95089eaebcd927245bdca7a34"
ARCHIVE_REV = "025ceb9ba5ae3dd75df7f15bdc7f09eaa7f976f7"
GRID = np.arange(512, dtype=float) / 512 - 0.5
INPUTS = HERE / "inputs"
RESULTS = HERE / "results"
MODELS = HERE / "models"
GROUPS = ("contact", "semi_primary", "semi_secondary", "detached", "blackbody", "tmap_sdO")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(path)


def write_csv(path, rows, fields=None):
    rows = list(rows)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields or list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data, compresslevel=6, mtime=0) if path.suffix == ".gz" else data)


def systems(split):
    if split == "test":
        with gzip.open(INPUTS/"fresh-split.csv.gz","rt") as f:
            membership=list(csv.DictReader(f))
        with gzip.open(INPUTS/"fresh-metadata.jsonl.gz","rt") as f:
            metadata=[json.loads(line) for line in f]
        rows=[]
        for record, meta in zip(membership,metadata,strict=True):
            assert record["id"] == meta["group_id"] and record["source_split"] == "fresh"
            controls=dict(meta["driver_parameters"])
            controls.pop("native_physical_inputs")
            rows.append(dict(id=record["id"],region=record["region"],mode=record["mode"],
                             family=record["family"],neighborhood=record["neighborhood"],p=controls,
                             split="test",variant=record["variant"],curve_ids=meta["curve_ids"]))
        return rows
    return [json.loads(s) for s in (WORK / (split + ".jsonl")).read_text().splitlines()]


def bands():
    return read(INPUTS / "pins.json")["passbands"]


def family(p):
    if p.get("hot_atmosphere") in ("blackbody", "tmap_sdO"):
        return p["hot_atmosphere"]
    if p.get("contact"):
        return "contact"
    if p.get("semidetached"):
        return "semi_" + p["donor"]
    return "detached"


def model_name(group, band):
    return f"{group}--{band.replace(':', '_')}.npz"
