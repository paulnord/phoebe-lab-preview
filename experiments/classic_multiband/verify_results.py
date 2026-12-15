"""Audit the released counts, shared cohorts and pooled errors independently from the scorer."""
import csv
import gzip
from collections import Counter, defaultdict
from common import *
from lock import verify


def load_table(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as f:
        return list(csv.DictReader(f))


def check_results():
    verify()
    panel=bands()
    source=load_table(INPUTS/"split.csv.gz")
    fresh=load_table(INPUTS/"fresh-split.csv.gz")
    assert Counter(r["split"] for r in source)=={"train":8000,"validation":2000}
    assert all(r["split"]=="test" and r["source_split"]=="fresh" for r in fresh)
    attempts=load_table(RESULTS/"fresh-attempts.csv")
    accepted={r["id"] for r in attempts if int(r["accepted"])}
    assert accepted=={r["id"] for r in fresh}
    assert len({r["id"] for r in attempts})==len(attempts)
    by_stratum=defaultdict(list)
    for r in attempts:by_stratum[r["stratum"]].append(r)
    design=read(INPUTS/"fresh-design.json")
    assert set(by_stratum)==set(design["strata"])
    for block in by_stratum.values():
        assert [int(r["sequence"]) for r in block]==list(range(len(block)))
        assert sum(int(r["accepted"]) for r in block)==design["quota_per_stratum"]
        assert int(block[-1]["accepted"])==1
    records=source+fresh
    assert len({r["id"] for r in records})==len(records)==10360
    assert len({r[b] for r in records for b in panel})==103600
    roles=defaultdict(set)
    for r in records:roles[r["neighborhood"]].add(r["split"])
    assert all(len(v)==1 for v in roles.values())
    counts={}
    for role,manifest in [("validation",[r for r in source if r["split"]=="validation"]),("test",fresh)]:
        curve_rows=load_table(RESULTS/(role+"-curves.csv.gz"))
        groups={r["id"] for r in manifest}
        assert {r["id"] for r in curve_rows}==groups
        assert len(curve_rows)==len(groups)*29
        metric=load_table(RESULTS/(role+"-metrics.csv"))
        keys=defaultdict(list)
        for row in curve_rows:
            for reg,family in ((row["region"],row["family"]),("all","all")):
                keys[row["band"],reg,family,row["method"]].append(row)
        ncheck=0
        for m in metric:
            b,reg,g,method,cohort=[m[k] for k in ("band","region","family","method","cohort")]
            rr=keys[b,reg,g,method]
            use={r["id"] for r in rr if int(r["returned"])}
            assert len(rr)==int(m["eligible"]) and len(use)==int(m["returned"])
            if cohort=="common":
                for other in (("classic","direct") if b==panel[0] else ("classic","corrected","direct")):
                    use.intersection_update(r["id"] for r in keys[b,reg,g,other] if int(r["returned"]))
            vals=[r for r in rr if r["id"] in use]
            assert len(vals)==int(m["scored"])
            if not vals:
                assert not m["flux_rms"]
                continue
            value=np.sqrt(sum(float(r["rms"])**2 for r in vals)/len(vals))
            assert np.isclose(value,float(m["flux_rms"]),atol=1e-13,rtol=1e-11)
            for e in ("primary","secondary"):
                assert sum(int(m[e+"_"+f]) for f in ("matched","invented","missed","absent"))==len(vals)
                assert sum(int(r["native_"+e]) for r in vals)==int(m[e+"_matched"])+int(m[e+"_missed"])
                for f in ("invented","missed"):
                    assert sum(r[e+"_flag"]==f for r in vals)==int(m[e+"_"+f])
                for feature in ("depth","width","timing"):
                    field=e+"_"+feature
                    errors=[float(r[field+"_abs"]) for r in vals if r[field+"_abs"]!=""]
                    expected=m[field+"_mae"]
                    if errors:
                        assert np.isclose(sum(errors)/len(errors),float(expected),atol=1e-13,rtol=1e-11)
                    else:
                        assert expected==""
            ncheck+=1
        counts[role]=dict(systems=len(groups),method_system_comparisons=len(curve_rows),
                          metric_rows=len(metric),nonempty_metrics_verified=ncheck)
    d1=load_table(RESULTS/"validation-decisions.csv")
    d2=load_table(RESULTS/"test-comparison.csv")
    assert [(r["band"],r["region"],r["family"],r["validation_decision"]) for r in d1]==[
        (r["band"],r["region"],r["family"],r["validation_decision"]) for r in d2]
    with np.load(INPUTS/"fresh-native.npz",allow_pickle=False) as z:
        assert z["ids"].tolist()==[r["id"] for r in fresh]
        assert z["passband"].tolist()==panel and np.array_equal(z["phase"],GRID)
        assert z["curve_ids"].tolist()==[[r[b] for b in panel] for r in fresh]
        assert z["flux_native_W_m2"].shape==(360,10,512)
        assert np.array_equal(z["normalization_native_W_m2"],np.median(z["flux_native_W_m2"],axis=-1))
    return dict(counts=counts,complete_panels=len(records),unique_curve_ids=103600,
                ordered_native_attempts=len(attempts),native_refusals=len(attempts)-len(accepted),
                overlaps_across_neighborhood_splits=0,all_validation_decisions_preserved=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--receipt",type=Path)
    args=parser.parse_args()
    result=check_results()
    if args.receipt:dump(args.receipt,result)
    print(json.dumps(result))
