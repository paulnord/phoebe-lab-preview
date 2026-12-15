"""Freeze fresh input-only Sobol designs, guard distances, and same-stratum reserves."""
import csv
import gzip
import hashlib
import json
import os
import sys
from collections import Counter,defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import qmc

HERE=Path(__file__).resolve().parent
WORK=Path(os.environ["MB_WORK"])
ARCHIVE=Path(os.environ["MB_ARCHIVE"])/"batches/v1.2.0-batch/expansion"
sys.path.insert(0,str(ARCHIVE/"software"))
import design as d

SEED=2026121503
QUOTA=40
FIELDS=("period_d","q_M2_over_M1","M1_Msun","T1_K","T2_K","R1_over_a","R2_over_a","eccentricity")
STRATA=[(r,a) for r in (*d.BROAD,*d.TARGETED) for a in (
        ("blackbody","tmap_sdO") if r in ("broad-hot","m31-overlap") else ("ordinary",))]


def m31_screen(u,occupied):
    """Skip costly Roche solves if the input cell is already owned.

    This is the prefix of the pinned M 3-1 proposal calculation. Surviving
    proposals are constructed and checked again by the unmodified sampler.
    """
    mix=float(u[0])
    weights=-np.log(np.maximum(u[25:29],1e-14))
    weights/=weights.sum()
    center=(1-mix)*d.M31+mix*(weights@d.OVERLAP)
    v=center+(u[1:10]*2-1)*[.042,.12,.14,10000.,1650.,.16,.16,.20,.20]
    limits=[(.12,.28),(.30,.78),(.17,.65),(44000,86000),(3500.,8800.),(.04,.99),
            (.08,.99),(.45,1.),(0.,np.cos(np.deg2rad(44)))]
    if any(not lo<=x<=hi for x,(lo,hi) in zip(v,limits)):
        raise d.Rejected("outside design envelope","M 3-1 input bounds")
    cell=d.neighborhood("detached",dict(period=float(v[0]),mass_ratio=float(v[2]),primary_teff=float(v[3])))
    if cell in occupied:
        raise d.Rejected("occupied train, validation or historical neighborhood","")
    return cell


def freeze():
    archive=Path(os.environ["MB_ARCHIVE"])
    pins=json.loads((HERE/"inputs/pins.json").read_text())
    assert hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest()=="37b3bd82434db21d00d9d2f73b6f0959ae92143575acb8d8e2c5e4216040e400"
    historical=defaultdict(list)
    occupied=set()
    for name,sha in pins["earlier_input_indexes"].items():
        assert hashlib.sha256((archive/name).read_bytes()).hexdigest()==sha
        with gzip.open(archive/name,"rt") as f:
            for r in csv.DictReader(f):
                mode="semi_"+r["donor"] if r["donor"] else r["geometry"]
                v=[float(r[k]) for k in FIELDS]
                historical[mode].append(np.r_[np.log(v[:7])/d.SCALES,v[7]/.055])
                if r.get("neighborhood_id"): occupied.add(r["neighborhood_id"])
    for role in ("train","validation"):
        for line in (WORK/(role+".jsonl")).read_text().splitlines():
            row=json.loads(line);p=row["p"]
            historical[row["mode"]].append(d.metric(p,p["radius_primary"],p["radius_secondary"]))
            occupied.add(row["neighborhood"])
    # Exclude the full previous blind stream, even refused and unused candidates.
    previous=HERE.parent/"classic_multiband/inputs/fresh-proposals.jsonl.gz"
    old_candidates=0
    with gzip.open(previous,"rt") as f:
        for line in f:
            g=json.loads(line)
            p=g["members"][0]["parameters"]
            historical[g["mode"]].append(d.metric(p,*g["proposed_radii_over_a"]))
            # Earlier blind neighborhoods stay test-only. Exclude the actual settings by physical distance.
            old_candidates+=1
    prev={k:cKDTree(v) for k,v in historical.items()}
    fresh=defaultdict(d.Near)
    all_groups=[]
    summary={}
    for region,atmosphere in STRATA:
        key=region+"/"+atmosphere
        seed=int.from_bytes(hashlib.sha256((str(SEED)+"/"+key).encode()).digest()[:4],"big")
        stream=qmc.Sobol(d=30,scramble=True,seed=seed)
        # TMAP and ordinary atmosphere refusals consume a whole panel.
        need=QUOTA*(9 if region=="broad-hot" else 6)
        draws=good=0
        rejects=Counter()
        while good<need and draws<2097152:
            for u in stream.random(256):
                draws+=1
                try:
                    if region=="m31-overlap":
                        expected_cell=m31_screen(u,occupied)
                    p,g=d.proposal(region,u)
                    if region=="m31-overlap":
                        assert expected_cell==d.neighborhood(g["mode"],p)
                    cell=d.neighborhood(g["mode"],p)
                    if cell in occupied:
                        raise d.Rejected("occupied train, validation or historical neighborhood","")
                    metric=d.metric(p,*g["proposed_radii_over_a"])
                    distance=prev[g["mode"]].query(metric,p=np.inf)[0]
                    if distance<=1.:
                        raise d.Rejected("within source exclusion distance","")
                    if fresh[g["mode"]].distance(metric)<=.15:
                        raise d.Rejected("near previous test proposal","")
                    variants=d.variants(p,g,region,u)
                    v=(next(z for z in variants if z["variant"]==atmosphere) if atmosphere!="ordinary"
                       else variants[min(int(u[29]*len(variants)),len(variants)-1)])
                except d.Rejected as exc:
                    rejects[exc.reason]+=1;continue
                except (ArithmeticError,ValueError,RuntimeError):
                    rejects["invalid geometry"]+=1;continue
                gid=f"survey3-blind-20261215-{region}-{atmosphere}-{good:04d}"
                v["id"]=gid
                g.update(group_id=gid,group_size=1,partition="sealed_test",stratum=key,sequence=good,
                         sobol_index=draws-1,neighborhood_id=cell,members=[v],region=region,
                         prior_min_distance=float(distance))
                fresh[g["mode"]].add(metric)
                all_groups.append(g);good+=1
                if good==need:break
        if good<need:
            raise RuntimeError(f"{key}: only {good} fresh candidates in {draws} draws")
        summary[key]=dict(seed=seed,draws=draws,candidates=good,goal=QUOTA,rejections=dict(rejects))
        print(key,good,"candidates from",draws,"draws",flush=True)
    data="".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in all_groups).encode()
    path=HERE/"inputs/fresh-proposals.jsonl.gz"
    path.write_bytes(gzip.compress(data,compresslevel=6,mtime=0))
    receipt=dict(seed=SEED,prior_pool_sha256=hashlib.sha256(previous.read_bytes()).hexdigest(),
                 excluded_previous_test_proposals=old_candidates,quota_per_stratum=QUOTA,strata=summary,candidate_sha256=hashlib.sha256(data).hexdigest(),
                 base_design_sha256=hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest(),
                 archive_revision=pins["earlier_corpus_commit"],excluded_source_systems=sum(pins["split_counts"].values()),
                 excluded_neighborhoods=len(occupied),min_scaled_distance_to_earlier=min(r["prior_min_distance"] for r in all_groups),
                 same_test_minimum_distance=.15,selection="first 40 complete native panels per stratum in frozen order")
    (HERE/"inputs/fresh-design.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    freeze()
