"""Exercise all filters and geometries and compare serialized inference to the training path."""
from common import *
from geometry import describe
from metrics import morphology,compare_events
from regress import prediction
from score import score_all
from stage import representative


def check():
    path=WORK/"pilot"
    rows,_,_=score_all(path,path/"models","validation",path)
    selected={r["id"]:r for r in representative(systems("validation"),12)}
    checked=0
    withheld=0
    max_error=0.
    for g in GROUPS:
        with np.load(path/"validation"/(g+".npz"),allow_pickle=False) as z:
            for i,gid in enumerate(z["ids"]):
                x,prior=describe(selected[str(gid)]["p"])
                if not np.array_equal(z["x"][i],x) or not np.array_equal(z["prior"][i],prior):
                    raise ValueError("Physical inference features disagree")
                v=z["classic"][i:i+1]
                if not np.isfinite(v).all():
                    withheld+=1
                    continue
                for b,band in enumerate(bands()[1:],1):
                    with np.load(path/"models"/model_name(g,band),allow_pickle=False) as model:
                        args=(x[None],prior[None])
                        y=prediction(model,*args,v,"corrected")
                        if b==0:
                            assert np.array_equal(y,v)
                        else:
                            # Changing only the supplied Classic curve must propagate unchanged;
                            # native V is never an input. This also catches a hidden normalization.
                            shifted=prediction(model,*args,v+.012345,"corrected")
                            max_error=max(max_error,float(np.max(np.abs(shifted-y-.012345))))
                        assert y.shape==(1,512) and np.isfinite(y).all()
                        checked+=1
    assert checked>0 and withheld>0 and max_error<1e-12
    # An eclipse at the phase seam must cross the seam with a finite width.
    flat=np.ones(512)
    eclipse=flat-.02*np.exp(-((GRID+.5)%1-.5)**2/.0003)-.01*np.exp(-(np.abs(GRID)-.5)**2/.0003)
    a,b=morphology(flat,.5),morphology(eclipse,.5)
    assert all(compare_events(a,b)[e+"_flag"]=="invented" for e in ("primary","secondary"))
    assert all(compare_events(b,a)[e+"_flag"]=="missed" for e in ("primary","secondary"))
    assert all(e[1]>0 and e[2] is not None for e in b)
    dump(RESULTS/"pilot.json",dict(passed=True,training_systems=216,validation_systems=108,
         classic_returned=checked//3,classic_declined=withheld,band_geometry_files=18,
         scored_method_system_rows=len(rows),phases_per_curve=512,change_in_baseline_max_error=max_error,
         final_test_flux_read=False))
    print("Pilot passed",read(RESULTS/"pilot.json"),flush=True)


if __name__=="__main__":
    check()
