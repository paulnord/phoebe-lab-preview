"""Materialize one role at a time. Only the final command is allowed to read test flux."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from classic import classic_session
from common import *
from geometry import describe, secondary_phase
from prepare import extract


def representative(rows, n):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["region"],r["family"])].append(r)
    return sorted([r for block in groups.values() for r in sorted(block,key=lambda v:
                   hashlib.sha256(("pilot/"+v["id"]).encode()).digest())[:n]],key=lambda r:r["id"])


def stage(split, pilot=False):
    if split == "test":
        from lock import verify
        verify()
    rows = systems(split)
    if pilot:
        rows = representative(rows,24 if split=="train" else 12)
    else:
        assert split in ("train","validation","test")
    root = WORK / ("pilot" if pilot else "full") / split
    root.mkdir(parents=True,exist_ok=True)
    # Determine inputs and predictions separately from native label extraction.
    with ProcessPoolExecutor(max_workers=6) as pool:
        desc = list(pool.map(describe, [r["p"] for r in rows],chunksize=20))
    if split == "train":
        records = [dict(v=np.full(len(GRID),np.nan),reason="training target uses paired native curves") for r in rows]
    else:
        with classic_session() as predict:
            records = predict([r["p"] for r in rows])
    if split == "test":
        with np.load(INPUTS/"fresh-native.npz",allow_pickle=False) as z:
            assert z["ids"].tolist()==[r["id"] for r in rows]
            assert z["passband"].tolist()==bands() and np.array_equal(z["phase"],GRID)
            flux=z["flux_native_W_m2"]
            norm=z["normalization_native_W_m2"]
            assert np.array_equal(np.median(flux,axis=-1),norm)
            y=flux/norm[:,:,None]
    else:
        y = extract(rows)
    for group in GROUPS:
        indices = [i for i,r in enumerate(rows) if r["family"] == group]
        pack = dict(ids=[rows[i]["id"] for i in indices],region=[rows[i]["region"] for i in indices],
                    neighborhood=[rows[i]["neighborhood"] for i in indices],phase=GRID,band=bands(),
                    secondary=[secondary_phase(rows[i]["p"]) for i in indices],
                    classic=np.stack([records[i]["v"] for i in indices]),
                    reason=[records[i].get("reason","") for i in indices],tier=[records[i].get("tier","") for i in indices],
                    route=[records[i].get("route","") for i in indices],
                    x=np.stack([desc[i][0] for i in indices]),prior=np.stack([desc[i][1] for i in indices]),
                    y=y[indices])
        np.savez(root/(group+".npz"),**pack)
    print("Staged",len(rows),"systems in",root,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("split",choices=["train","validation","test"])
    parser.add_argument("--pilot",action="store_true")
    args=parser.parse_args()
    stage(args.split,args.pilot)
