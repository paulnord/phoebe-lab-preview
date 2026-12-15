"""Freeze the physical-system split using indexes and proposal metadata only."""
import csv
import gzip
import hashlib
import json
import subprocess
from collections import Counter, defaultdict

from common import *


def split_manifest():
    assert subprocess.check_output(["git", "-C", CORPUS, "rev-parse", "HEAD:batches/multiband-10k-20261211"], text=True).strip() == "205e52369d4fa0affa137a751925a659145950b4"
    assert digest(BATCH / "SHA256SUMS") == "2291a942872e698c04982905deafb80dbe21a60faa1e3d3f808bbada9d28d13e"
    panel = read(BATCH / "summary.json")["passbands"]
    assert len(set(panel)) == 10 and panel[0] == "Johnson:V"
    indexed = defaultdict(dict)
    for role in ("train", "development"):
        with gzip.open(BATCH / f"index/{role}.csv.gz", "rt") as f:
            for row in csv.DictReader(f):
                b = int(row["band_row"])
                assert row["protected_split"] == role and row["passband"] == panel[b]
                assert int(row["native_phase_count"]) == 512
                group = indexed[row["protected_group"]]
                assert b not in group
                group[b] = (role, row["file"], int(row["design_row"]), row["curve_id"])
    assert len(indexed) == 10000
    parts = {}
    for path in sorted((BATCH / "sampling").rglob("*.jsonl.gz")):
        if not path.name.startswith(("train_", "development_")):
            continue
        with gzip.open(path, "rt") as f:
            for line in f:
                proposal = json.loads(line)
                gid = proposal["group_id"]
                if gid not in indexed:
                    continue
                assert gid not in parts and len(proposal["members"]) == 1
                group = indexed[gid]
                assert sorted(group) == list(range(10))
                assert len({v[:3] for v in group.values()}) == 1
                role, shard, row, _ = group[0]
                assert role == proposal["partition"]
                member = proposal["members"][0]
                p = dict(member["parameters"])
                p.pop("native_physical_inputs")
                group_key = proposal["neighborhood_id"]
                # Never divide a source neighborhood, including hot-atmosphere or inclination siblings.
                split = "validation" if role == "development" else "train"
                parts[gid] = dict(id=gid, neighborhood=group_key, split=split, source_split=role,
                                  region=proposal["region"], mode=proposal["mode"], family=family(p),
                                  variant=member["variant"], file=shard, row=row, p=p,
                                  curve_ids=[group[b][3] for b in range(10)])
    assert len(parts) == 10000
    ordered = [parts[k] for k in sorted(parts)]
    assert len({c for r in ordered for c in r["curve_ids"]}) == 100000
    # Keep the original split, shard order, group and V curve IDs.
    # These three additional IDs are deterministic even before native flux exists.
    panel = ["Johnson:V","OGLE-IV:I","GaiaDR3:G","Kepler:mean"]
    for r in ordered:
        r["curve_ids"] = [r["curve_ids"][0]] + [hashlib.sha256(
            ("survey3-20261215/"+r["id"]+"/"+band).encode()).hexdigest() for band in panel[1:]]
    checks = defaultdict(set)
    # Independent controls common to atmosphere and inclination sweeps. Dropping
    # one coordinate also catches a repeated anchor with a one-slider change.
    for r in ordered:
        p = r["p"]
        keys = ["period", "primary_mass", "mass_ratio", "primary_teff", "temperature_ratio"]
        core = tuple(round(np.log(p[k]), 7) for k in keys)
        for j in range(len(core)):
            checks[(r["mode"],j,core[:j]+core[j+1:])].add(r["split"])
        checks[r["neighborhood"]].add(r["split"])
    if any(len(value) != 1 for value in checks.values()):
        raise ValueError("Related physical systems cross splits")
    WORK.mkdir(parents=True, exist_ok=True)
    for split in ("train", "validation"):
        with (WORK / (split + ".jsonl")).open("w") as f:
            for r in ordered:
                if r["split"] == split:
                    f.write(json.dumps(r, sort_keys=True) + "\n")
    write_csv(INPUTS / "split.csv.gz", [
        {k:r[k] for k in ("id","neighborhood","source_split","split","region","mode","family","variant","file","row")}
        | dict(zip(panel,r["curve_ids"], strict=True)) for r in ordered])
    dump(INPUTS / "pins.json", dict(
        corpus_repository="paulnord/phoebe-native-corpus", corpus_commit=CORPUS_REV,
        batch=str(BATCH.relative_to(CORPUS)), batch_tree="205e52369d4fa0affa137a751925a659145950b4",
        batch_checksums_sha256=digest(BATCH / "SHA256SUMS"), earlier_input_indexes=read(BATCH/"sampling/freeze.json")["source_indexes"],
        earlier_corpus_commit=ARCHIVE_REV, runtime_repository="paulnord/phoebe-lab-preview",
        classic_runtime_commit=CLASSIC_REV, classic_site_tree="7e11beb1fdc9835723024908347e5ca7b4c9449c",
        notebook_source_commit="f739cae960c2803e9fec98f315572ece0afef498",
        extension=str(EXT.relative_to(CORPUS)), table_manifest_sha256=digest(EXT/"provenance/table-manifest.json"),
        passbands=panel, split_counts=dict(Counter(r["split"] for r in ordered)),
        split_sha256=digest(INPUTS / "split.csv.gz"), phase_sha256=hashlib.sha256(GRID.astype("<f8").tobytes()).hexdigest(),
        phase_zero="PHOEBE t0_supconj", flux="per-band native flux / median of 512 native phases"))
    print("Complete paired systems", read(INPUTS/"pins.json")["split_counts"], flush=True)


def extract(rows):
    """Open labels only for requested membership. Train and test are in separate shard trees."""
    panel = bands()
    grouped = defaultdict(list)
    for i, r in enumerate(rows):
        grouped[(r["source_split"], r["file"])].append((i,r))
    target = np.empty((len(rows), len(panel), len(GRID)), dtype=np.float64)
    for (source, filename), members in grouped.items():
        with np.load(BATCH/"records"/source/filename, allow_pickle=False) as parent, np.load(
                EXT/"records"/source/filename, allow_pickle=False) as z:
            assert parent["passband"][0]=="Johnson:V" and np.array_equal(parent["phase"],GRID)
            assert np.array_equal(parent["group_id"],z["group_id"])
            assert z["passband"].tolist() == panel[1:] and np.array_equal(z["phase"], GRID)
            assert z["protected_split"].item() == source
            indices = [r["row"] for _, r in members]
            flux = np.concatenate((parent["flux_native_W_m2"][indices,:1],z["flux_native_W_m2"][indices]),axis=1)
            norm = np.concatenate((parent["normalization_native_W_m2"][indices,:1],z["normalization_native_W_m2"][indices]),axis=1)
            assert np.isfinite(flux).all() and np.all(flux > 0) and np.array_equal(np.median(flux,axis=-1), norm)
            ids, gids, meta = z["curve_id"][indices], z["group_id"][indices], z["metadata"][indices]
            vid = parent["curve_id"][indices,0]
            for j, (i,r) in enumerate(members):
                m = json.loads(meta[j])
                assert gids[j] == r["id"] == m["physical_design_id"]
                assert vid[j]==r["curve_ids"][0]
                assert r["curve_ids"][1:] == ids[j].tolist() == m["curve_ids"]
                assert m["observation"]["phase_zero"] == "t0_supconj" and m["observation"]["flux_normalization"] == "median_all"
                assert m["phase_sha256"] == read(INPUTS/"pins.json")["phase_sha256"]
                assert all(m["driver_parameters"][k] == v for k,v in r["p"].items())
                target[i] = flux[j] / norm[j,:,None]
    return target


if __name__ == "__main__":
    split_manifest()
