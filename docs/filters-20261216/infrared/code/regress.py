"""Train one geometry and passband on complete curves. A fit stores only physical centers and coefficients."""
import argparse
import itertools
from scipy.linalg import cho_factor, cho_solve
from scipy.spatial.distance import cdist
from common import *
from geometry import MAX_ORDER, encode, reconstruct


def kernel(distance, gamma):
    return np.exp(-gamma*distance)


def add_delta(classic_v, delta):
    return classic_v + delta


def direct_curve(prior, fitted):
    raw = prior+fitted
    return raw/np.median(raw,axis=-1,keepdims=True)


def prediction(spec, x, prior, classic_v, method):
    b = int(spec["band_index"])
    if method == "classic" or (method=="corrected" and b==0):
        return classic_v.copy()
    gamma, _, order = spec[method+"_tuning"]
    centers = spec["centers"]
    k = kernel(cdist(x,centers,"sqeuclidean"), gamma)
    coef = spec[method+"_bias"] + k @ spec[method+"_weights"]
    residual = reconstruct(coef,int(order),bool(spec["cosine"]))
    if method == "direct":
        return direct_curve(prior[:,b],residual)
    return add_delta(classic_v, prior[:,b]-prior[:,0]+residual)


def score(y, target, mask):
    if not mask.any():
        return None
    a, b = y[mask], target[mask]
    valid = np.all(np.isfinite(a)&(a>0),axis=1)
    losses = np.ones(len(a))  # fixed squared-flux penalty for an unusable full curve
    losses[valid] = np.mean((a[valid]-b[valid])**2,axis=1)
    return float(np.sqrt(losses.mean()))


def fit(path, out, group, b):
    with np.load(path/"train"/(group+".npz"),allow_pickle=False) as z:
        names=z["band"].tolist()
        x=z["x"]
        y=z["y"]
        prior=z["prior"]
        assert np.array_equal(z["phase"],GRID)
        direct=y[:,b]-prior[:,b]
        paired=(y[:,b]-y[:,0])-(prior[:,b]-prior[:,0])
        if b == 0:
            assert not np.any(paired)
        targets = np.column_stack((encode(direct),encode(paired)))
    with np.load(path/"validation"/(group+".npz"),allow_pickle=False) as z:
        assert z["band"].tolist()==names and np.array_equal(z["phase"],GRID)
        xv=z["x"]
        truth=z["y"][:,b]
        pv=z["prior"]
        cv=z["classic"]
    has_v=np.isfinite(cv).all(axis=1)
    cosine=group in ("contact","semi_primary","semi_secondary")
    orders=(24,48) if cosine else (48,96)
    full_distance=cdist(x,x,"sqeuclidean")
    val_distance=cdist(xv,x,"sqeuclidean")
    size=targets.shape[1]//2
    bias=targets.mean(axis=0)
    best={}
    tried=[]
    for gamma,ridge in itertools.product((.25,.85),(.003,.045)):
        k=kernel(full_distance,gamma)
        k.flat[::len(k)+1]+=ridge
        weights=cho_solve(cho_factor(k,lower=True,overwrite_a=True,check_finite=False), targets-bias,check_finite=False)
        out_coef=bias+kernel(val_distance,gamma) @ weights
        for order in orders:
            for i,method in enumerate(("direct","corrected") if b else ("direct",)):
                a=slice(i*size,(i+1)*size)
                resid=reconstruct(out_coef[:,a],order,cosine)
                if method=="direct":
                    pred=direct_curve(pv[:,b],resid)
                    metric=score(pred,truth,np.ones(len(truth),dtype=bool))
                else:
                    pred=add_delta(cv,pv[:,b]-pv[:,0]+resid)
                    metric=score(pred,truth,has_v)
                tried.append(dict(method=method,gamma=gamma,ridge=ridge,order=order,validation_rms=metric))
                # Fixed first setting for cells with no usable Classic validation predictions.
                rank=np.inf if metric is None else metric
                if method not in best or rank<best[method][0]:
                    best[method]=(rank,(gamma,ridge,order),weights[:,a].copy(),bias[a].copy())
    spec=dict(centers=x,band_index=b,passband=names[b],family=group,phase=GRID,cosine=cosine)
    for method,(_,tuning,w,mean) in best.items():
        order=tuning[2]
        keep=list(range(order+1))
        if not cosine:
            keep.extend(range(MAX_ORDER+1,MAX_ORDER+1+order))
        spec.update({method+"_tuning":np.array(tuning),method+"_weights":w[:,keep],method+"_bias":mean[keep]})
    filename=model_name(group,names[b])
    out.mkdir(parents=True,exist_ok=True)
    tmp=out/(filename+".tmp")
    with tmp.open("wb") as f:
        np.savez_compressed(f,**spec)
    tmp.replace(out/filename)
    dump(out/(filename+".json"),dict(family=group,passband=names[b],train=len(x),validation=len(xv),
        validation_classic=int(has_v.sum()),trials=tried,
        selected={m:list(v[1]) for m,v in best.items()}))
    # Replay the exact serialized weights through the independent evaluation entry point.
    with np.load(out/filename,allow_pickle=False) as saved:
        for method in best:
            mask=has_v if method=="corrected" else np.ones(len(xv),dtype=bool)
            replay=score(prediction(saved,xv,pv,cv,method),truth,mask)
            assert replay is None or np.isclose(replay,best[method][0],rtol=1e-9,atol=1e-12)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("group",choices=GROUPS)
    parser.add_argument("band_index",type=int)
    args=parser.parse_args()
    fit(args.data,args.output,args.group,args.band_index)
