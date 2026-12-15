"""Publish completed raw test panels and their membership, including native refusals."""
import gzip
from common import *
from native import projected, proposals


def pack():
    from lock import verify
    verify()
    folder=WORK/"fresh-native"
    spec=read(INPUTS/"fresh-design.json")
    goal=spec["quota_per_stratum"]
    rows=[];raw=[];normal=[];meta=[];attempts=[];counts={}
    for g in proposals():
        k=g["stratum"]; gid=g["group_id"]
        receipt=folder/(gid+".json")
        if counts.get(k,0)==goal:
            assert not receipt.exists()
            continue
        assert receipt.is_file(),gid
        data=read(receipt)
        attempts.append(dict(id=gid,region=g["region"],stratum=k,sequence=g["sequence"],host=data["host"],
                        accepted=int(data["ok"]),failed_band=data.get("failed_band",""),reason=data.get("reason",""),joint_detail=data.get("joint_detail",""),detail=data.get("detail",""),cause=data.get("cause","")))
        if not data["ok"]:
            continue
        counts[k]=counts.get(k,0)+1
        path=folder/(gid+".npz")
        assert digest(path)==data["checksum"]
        with np.load(path,allow_pickle=False) as z:
            m=json.loads(z["metadata"].item())
            assert m["group_id"]==gid and m["passbands"]==bands() and np.array_equal(z["phase"],GRID)
            assert m["observation"]["phase_zero"]=="t0_supconj" and m["observation"]["flux_normalization"]=="median_all"
            row=projected(g)|dict(curve_ids=m["curve_ids"],file="fresh-native.npz",row=len(rows))
            rows.append(row);meta.append(m);raw.append(z["flux_native_W_m2"]);normal.append(z["normalization_native_W_m2"])
    assert set(counts)==set(spec["strata"]) and set(counts.values())=={goal}
    assert len({cid for row in rows for cid in row["curve_ids"]})==4*len(rows)
    occupied={r["neighborhood"] for role in ("train","validation") for r in systems(role)}
    assert not occupied.intersection(r["neighborhood"] for r in rows)
    np.savez_compressed(INPUTS/"fresh-native.npz",ids=[r["id"] for r in rows],curve_ids=[r["curve_ids"] for r in rows],
                        phase=GRID,passband=bands(),flux_native_W_m2=np.stack(raw),normalization_native_W_m2=np.stack(normal))
    def lines(s):
        return "".join(json.dumps(r,separators=(",",":"),sort_keys=True)+"\n" for r in s).encode()
    (INPUTS/"fresh-metadata.jsonl.gz").write_bytes(gzip.compress(lines(meta),compresslevel=6,mtime=0))
    (WORK/"test.jsonl").write_bytes(lines(rows))
    write_csv(INPUTS/"fresh-split.csv.gz",[{k:r[k] for k in ("id","neighborhood","source_split","split","region","mode",
              "family","variant","file","row")}|dict(zip(bands(),r["curve_ids"],strict=True)) for r in rows])
    write_csv(RESULTS/"fresh-attempts.csv",attempts)
    print("Test panels packaged",counts,flush=True)


if __name__=="__main__":
    pack()
