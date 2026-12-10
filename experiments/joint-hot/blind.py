"""Seal fresh independent physical designs and compute paired native validation references."""
import argparse
import collections
import concurrent.futures
import math
import multiprocessing
import random
from joint_context import *
import design_bridge as bridge
import run_batch as kit
from horizon import horizon
from metrics import reason

SEED = "joint-hot-2026-12-10-v1"
STARS = ("abell46", "g2837", "abell63", "ou5", "hen211")

def wide_designs(manifest):
    out, rejected = [], []
    for star in STARS:
        candidates = [r for r in manifest if r["star"] == star and r["ok"] and r["split"] == "train"]
        for j in range(8):
            regime = ("deep", "partial", "onset", "no_eclipse")[j % 4]
            pool = sorted((r for r in candidates if r["regime"] == regime), key=lambda r:r["id"])
            group = f"joint-wide-{star}-{j}"
            rng = random.Random(SEED + group)
            for trial in range(1000):
                parent = rng.choice(pool)
                c = bridge.coords(parent["parameters"])
                for key, amplitude in (("period", .065), ("primary_mass", .06), ("mass_ratio", .08),
                                       ("primary_teff", .05), ("secondary_teff", .08),
                                       ("fill_primary", .08), ("fill_secondary", .08), ("hot_efficiency", .055)):
                    c[key] *= 1 + rng.uniform(-amplitude, amplitude)
                if max(c["fill_primary"], c["fill_secondary"]) >= 1:
                    rejected.append(dict(group=group, attempt=trial, reason="geometric")); continue
                p = bridge.unpack(c)
                impact = rng.uniform(*{"deep":(.06,.50), "partial":(.57,.89), "onset":(.93,1.045),
                                       "no_eclipse":(1.06,1.24)}[regime])
                cos_i = impact * (p["radius_primary"] + p["radius_secondary"])
                if cos_i >= .72 or not (.35 <= c["hot_efficiency"] <= 1):
                    rejected.append(dict(group=group, attempt=trial, reason="envelope")); continue
                p["inclination"] = math.degrees(math.acos(cos_i))
                out.append(dict(id=group, group=group, zone="wide", star=star, path=parent["id"],
                                kind=regime, parameters=p, lobe_fill=[c["fill_primary"],c["fill_secondary"]]))
                break
            else: raise RuntimeError(group)
    return out, rejected

def seal():
    archive = rows(WIDE/"runs/manifest.jsonl")
    designs, rejected = [], []
    for i, zone in enumerate(ZONES):
        for j in range(40):
            group, bad = bridge.random_group(SEED, i, j)
            designs.extend(dict(r, star="m31") for r in group)
            rejected.extend(bad)
    wide, bad = wide_designs(archive)
    designs += wide
    rejected += bad
    seen = {geometry(r["parameters"]) for r in archive + read(WIDE/"dev-validation/manifest.json")["rows"]}
    for name in ("pilot", "training", "sealed", "micro", "sweeps"):
        seen.update(geometry(r["parameters"]) for r in read(BRIDGE/"results"/(name+"-designs.json")))
    keys = {geometry(r["parameters"]) for r in designs}
    assert len(keys) == len(designs) == len({r["group"] for r in designs}) == 160 and keys.isdisjoint(seen)
    plan = OUT/"blind-designs.json"
    if plan.exists():
        assert read(plan)==designs
    else:
        write(plan, designs)
    write(OUT/"blind-proposal-rejections.json", rejected)
    write(OUT/"blind-design-lock.json", dict(seed=SEED,sha256=digest(plan),zones=collections.Counter(d["zone"] for d in designs),
          independent=True, atmospheres=MODES, triangles=3500, phases=513, native_horizon_phases=65))

def simulate(d):
    pair = []
    for mode in MODES:
        spec = dict(id=d["id"]+"-"+mode, design=d["id"], star=d["star"], group=d["group"], zone=d["zone"],
                    path=d["path"], split="independent", parameters=dict(d["parameters"],hot_atmosphere=mode),
                    passband="Johnson:V", ntriangles=3500, phase_count=513)
        r = kit.simulate(spec)
        if r["ok"]: r["horizon"] = horizon(r)
        else: r["refusal_class"] = reason(r)
        pair.append(r)
    return pair

def native(workers):
    path = OUT/"blind-designs.json"
    assert digest(path) == read(OUT/"blind-design-lock.json")["sha256"]
    kit.preflight(WIDE/"tables",False)
    kit.worker_init()
    designs = sorted(read(path), key=lambda r:hashlib.sha256(r["id"].encode()).digest())
    with concurrent.futures.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("fork")) as pool:
        pending = {}
        for design in designs:
            target = OUT/"blind-native"/(design["id"]+".json")
            if not target.exists(): pending[pool.submit(simulate,design)] = target
        for i,future in enumerate(concurrent.futures.as_completed(pending),1):
            write(pending[future], future.result())
            if i%10==0 or i==len(pending): print(f"{i}/{len(pending)} pairs saved",flush=True)

if __name__ == "__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["seal","native"]);p.add_argument("--workers",type=int,default=20)
    args=p.parse_args()
    if args.stage=="seal": seal()
    else: native(args.workers)
