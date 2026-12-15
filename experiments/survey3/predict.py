"""Predict one complete passband curve from Classic controls, without native target data."""
import argparse
import csv
import sys
from classic import classic_session
from common import *
from geometry import describe
from regress import prediction


def parse_controls(parameters):
    required=("primary_mass","primary_teff","mass_ratio","period","inclination","temperature_ratio",
              "radius_primary","radius_secondary","eccentricity","omega","irradiation","distortion","contact","semidetached")
    missing=[k for k in required if k not in parameters]
    if missing:
        raise ValueError("Missing physical controls: "+", ".join(missing))
    p={k:parameters[k] for k in required}
    for k in ("donor","epoch","fillout_factor","hot_atmosphere","hot_efficiency","hot_loghefrac"):
        if k in parameters: p[k]=parameters[k]
    for k in ("contact","semidetached","irradiation","distortion"):
        if type(p[k]) is not bool:raise ValueError(k+" must be boolean")
    for k in required[:10]:
        if isinstance(p[k],bool) or not isinstance(p[k],(int,float)) or not np.isfinite(p[k]):
            raise ValueError(k+" must be finite")
    for k in ("primary_mass","primary_teff","mass_ratio","period","temperature_ratio","radius_primary","radius_secondary"):
        if p[k]<=0:raise ValueError(k+" must be positive")
    if not 0<=p["eccentricity"]<1 or not 0<=p["inclination"]<=90:
        raise ValueError("Invalid inclination or eccentricity")
    if p["contact"] and p["semidetached"]:raise ValueError("Conflicting geometries")
    if (p["contact"] or p["semidetached"]) and p["eccentricity"]!=0:
        raise ValueError("Constrained families require a circular orbit")
    if p["semidetached"] and p.get("donor") not in ("primary","secondary"):
        raise ValueError("Supply the semi-detached donor")
    if p["contact"] and not 0<=p.get("fillout_factor",-1)<=1:
        raise ValueError("Supply a physical contact fill-out factor")
    if p.get("hot_atmosphere") in (None,"standard"):
        p.pop("hot_atmosphere",None)
    elif p["hot_atmosphere"] not in ("blackbody","tmap_sdO") or p["contact"] or p["semidetached"]:
        raise ValueError("Unsupported atmosphere or geometry")
    if "hot_atmosphere" in p and not 0<=p.get("hot_efficiency",-1)<=1:
        raise ValueError("Supply the hot irradiation efficiency")
    if p.get("hot_atmosphere")=="tmap_sdO" and not np.isfinite(p.get("hot_loghefrac",np.nan)):
        raise ValueError("Supply the TMAP helium abundance")
    p["omega"]=p["omega"]%360
    p.setdefault("fillout_factor",.25)
    p.setdefault("epoch",0.)
    return p


def run(parameters,requested,method="corrected",region=None):
    p=parse_controls(parameters)
    panel=bands()[1:]
    if any(b not in panel for b in requested):
        raise ValueError("Unsupported passband. The exact IDs are "+", ".join(panel))
    group=family(p)
    x,prior=describe(p)
    classic=dict(v=np.full(512,np.nan))
    if method!="direct":
        with classic_session() as evaluate:
            classic=evaluate([p])[0]
    with (RESULTS/"validation-decisions.csv").open() as f:
        evidence=[r for r in csv.DictReader(f) if r["family"]==group]
    if region is not None and not any(r["region"]==region for r in evidence):
        raise ValueError("Sampling region does not match this geometry")
    out={}
    for band in requested:
        with np.load(MODELS/model_name(group,band),allow_pickle=False) as m:
            y=prediction(m,x[None],prior[None],classic["v"][None],method)[0]
            edge=bool(np.any((x<m["centers"].min(axis=0))|(x>m["centers"].max(axis=0))))
        decisions={r["region"]:r["validation_decision"] for r in evidence if r["band"]==band and (region is None or r["region"]==region)}
        ok=np.isfinite(y).all() and np.all(y>0)
        if not ok:
            status="unavailable"
        elif method=="classic" or (method=="corrected" and band=="Johnson:V"):
            status="Classic V baseline"
        elif method=="direct":
            status="direct comparison model"
        elif edge:
            status="outside training feature bounds"
        elif decisions and all(v=="earned on validation" for v in decisions.values()):
            status="validation-supported candidate"
        else:
            status="experimental correction, see regional validation"
        out[band]=dict(available=bool(ok),status=status,reason=None if ok else classic.get("reason","invalid model flux"),
                    classic_tier=classic.get("tier"),classic_route=classic.get("route"),
                    outside_training_feature_bounds=edge,validation_decisions_for_correction=decisions,
                    relative_flux=y.tolist() if ok else None)
    return dict(phase=GRID.tolist(),phase_zero="superior conjunction",geometry=group,method=method,predictions=out)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings",type=Path,help="JSON physical controls with constrained radii divided by separation")
    parser.add_argument("--band",action="append",help="Exact manifest ID. Omit for the three survey bands.")
    parser.add_argument("--method",default="corrected",choices=["classic","corrected","direct"])
    parser.add_argument("--region",help="Optional corpus sampling region for its validation verdict")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    try:result=run(read(args.settings),args.band or bands()[1:],args.method,args.region)
    except ValueError as exc:parser.error(str(exc))
    if args.output:dump(args.output,result)
    else:print(json.dumps(result,allow_nan=False))
