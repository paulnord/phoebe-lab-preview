"""Compare holdout physical settings with historical source runs and Classic reference centers."""
import csv
import gzip
import importlib.util
from collections import Counter, defaultdict
from scipy.spatial import cKDTree
from common import *


def archives():
    src = Path(os.environ.get("MB_ARCHIVE", CORPUS))
    rows = defaultdict(list)
    counts = {}
    fields = ("period_d","q_M2_over_M1","M1_Msun","T1_K","T2_K","R1_over_a","R2_over_a","eccentricity")
    for path, checksum in read(INPUTS/"pins.json")["earlier_input_indexes"].items():
        assert digest(src/path) == checksum
        count = 0
        with gzip.open(src/path,"rt") as f:
            for r in csv.DictReader(f):
                mode = "semi_"+r["donor"] if r["donor"] else r["geometry"]
                rows[mode].append([float(r[k]) for k in fields])
                count += 1
        counts[path] = count
    return rows,counts


def classic_references():
    """Use period, q, primary mass and temperature to detect even radius/inclination sweeps."""
    sources = defaultdict(list)
    def add(name,mode,p):
        sources[name].append((mode, [p["period"],p["mass_ratio"],p["primary_mass"],p["primary_teff"]]))
    with gzip.open(REPO/"experiments/joint-hot/data/training-curves.jsonl.gz","rt") as f:
        for line in f:
            add("joint hot runs","detached",json.loads(line)["parameters"])
    spec = importlib.util.spec_from_file_location("observed_design",REPO/"experiments/observed_ranges/generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for mode in module.DOMAINS:
        for _,p in module.design(mode,"full"):
            add("observed-range proposals",mode,p)
    assets = REPO/"site/experiment"
    for name in ("cabbage-range-model.json.gz","long-contact-blackbody.json","broad-blackbody-preview.json",
                 "primary-donor-neighborhood.json"):
        data = json.load(gzip.open(assets/name)) if name.endswith(".gz") else read(assets/name)
        for model in [data]+([data["warmPrimaryDonor"]] if "warmPrimaryDonor" in data else []):
            for mode,fit in model["modes"].items():
                # Inverse of the four invariant coordinates in cabbage-range-predict.mjs.
                scale = .35 if fit.get("variant") == "photo" else 1.
                for x in fit["centers"]:
                    values = np.exp([x[7]/(.31*scale),x[5]/.45,x[9]/(.22*scale),x[8]/(.4*scale)])
                    sources[name].append(("detached" if mode=="sphere" else mode, values*[1,1,1.2,6000]))
    for name in ("semi-radius.json","primary-temperature-model.json"):
        for track in read(assets/name)["tracks"]:
            p = track["fixed"]
            mode = "semi_"+p["donor"] if name=="semi-radius.json" or p.get("semidetached") else family(p)
            for t in track.get("temperatures",[p.get("primary_teff")]):
                add(name,mode,p|{"primary_teff":t})
    return sources


def execute():
    archives_by_mode, counts = archives()
    extra = classic_references()
    from native import projected, proposals
    fresh=[projected(g) for g in proposals()]
    rows = fresh + systems("validation")
    with gzip.open(HERE.parent/"classic_multiband/inputs/fresh-proposals.jsonl.gz","rt") as f:
        previous=[projected(json.loads(line)) for line in f]
    for r in previous:
        p=r["p"]
        extra.setdefault("previous blind proposal stream",[]).append((r["mode"],[p["period"],p["mass_ratio"],p["primary_mass"],p["primary_teff"]]))
    owners=defaultdict(set)
    for r in systems("train")+rows:
        p=r["p"]
        core=tuple(round(np.log(p[k]),7) for k in ("period","primary_mass","mass_ratio","primary_teff","temperature_ratio"))
        for j in range(len(core)):
            owners[(r["mode"],j,core[:j]+core[j+1:])].add(r["split"])
        owners[r["neighborhood"]].add(r["split"])
    assert all(len(v)==1 for v in owners.values())
    small = defaultdict(list)
    for mode, old in archives_by_mode.items():
        small[mode] += [r[:4] for r in old]
    for data in extra.values():
        for mode,coords in data:
            small[mode].append(coords)
    scores = {}
    for mode,old in archives_by_mode.items():
        sub = [r for r in rows if r["mode"] == mode]
        if not sub:
            continue
        points = []
        for r in sub:
            p = r["p"]
            points.append([p["period"],p["mass_ratio"],p["primary_mass"],p["primary_teff"],
                           p["primary_teff"]*p["temperature_ratio"],p["radius_primary"],p["radius_secondary"],p["eccentricity"]])
        old = np.array(old)
        points = np.array(points)
        def transform(a):
            return np.column_stack((np.log(a[:,:7])/[.18,.13,.18,.085,.085,.10,.10], a[:,7]/.055))
        distance = cKDTree(transform(old)).query(transform(points),p=np.inf)[0]
        broad = np.log(small[mode])
        query = np.log(points[:,:4])
        # Any three of these four matching is a conservative sweep/rounding check.
        projected = np.min([cKDTree(np.delete(broad,j,axis=1)).query(np.delete(query,j,axis=1),p=np.inf)[0]
                            for j in range(4)],axis=0)
        for split in ("test","validation"):
            idx = np.array([r["split"]==split for r in sub])
            scores[mode+"/"+split] = dict(n=int(idx.sum()),min_archive_linf=float(distance[idx].min()),
                min_three_control_log_distance=float(projected[idx].min()),
                archive_matches=int(np.count_nonzero(distance[idx] <= .03)),
                candidate_sweep_matches=int(np.count_nonzero(projected[idx] <= 1e-5)))
    dump(RESULTS/"overlap-audit.json",dict(historical_index_rows=counts,related_settings_cross_role=0,
        additional_reference_rows={k:len(v) for k,v in extra.items()},by_geometry_split=scores,
        test_scope="entire frozen fresh candidate and reserve pool, before PHOEBE execution",
        three_control_log_tolerance=1e-5, physical_index_radii_tolerance=.03,
        archive_sha256=read(INPUTS/"pins.json")["earlier_input_indexes"]))
    assert all(not (v["archive_matches"] or v["candidate_sweep_matches"]) for v in scores.values()), scores
    print("Classic overlap audit passed",counts,flush=True)


if __name__=="__main__":
    execute()
