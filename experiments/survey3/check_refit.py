"""Refit every released model from the staged train and validation panels and compare inference."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from common import *
from regress import fit,prediction


def one(job):
    group,b,out=job
    band=bands()[b]
    fit(WORK/"full",out,group,b)
    name=model_name(group,band)
    err=0.
    with np.load(MODELS/name,allow_pickle=False) as old, np.load(out/name,allow_pickle=False) as new:
        with np.load(WORK/"full/validation"/(group+".npz"),allow_pickle=False) as z:
            data=z["x"],z["prior"],z["classic"]
        for method in (("direct","corrected") if b else ("direct",)):
            assert np.array_equal(old[method+"_tuning"],new[method+"_tuning"]),(name,method)
            a=prediction(old,*data,method);c=prediction(new,*data,method)
            valid=np.isfinite(a)
            assert np.array_equal(valid,np.isfinite(c))
            if valid.any():
                err=max(err,float(np.max(abs(a[valid]-c[valid]))))
    assert err<5e-9,(name,err)
    return err


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--receipt",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    destination=WORK/"independent-refit"
    with ProcessPoolExecutor(args.jobs) as ex:
        errors=list(ex.map(one,[(g,b,destination) for g in GROUPS for b in range(1,4)]))
    report=dict(model_files=len(errors),all_selected_hyperparameters_equal=True,
                max_abs_validation_prediction_change=max(errors),blind_flux_used=False)
    if args.receipt:dump(args.receipt,report)
    print(json.dumps(report))
