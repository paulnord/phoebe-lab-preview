"""Determine the representation floor separately from regression on the existing U development curves."""
import json,os,sys,hashlib,gzip,csv
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from scipy.linalg import lstsq
from train13 import BASE,load,heatfile,spec,GROUPS,HOT,GRID,thermal
from metrics import morphology,compare_events
from geometry import encode,reconstruct
from regress import direct_curve
import common

out=Path(os.environ['A'])/"u"
out.mkdir(exist_ok=True)
def local_fit(residuals,evt,second,budget,symmetric):
    # Broad continuum with periodic Fourier terms, plus compact cubic splines at physical conjunctions.
    # Use the disc prior only to estimate widths. No measured depth or timing chooses a window.
    k=6 if symmetric else 8
    z=2*np.pi*GRID[:,None]*np.arange(1,k+1)
    cols=[np.ones((len(GRID),1)),np.cos(z)]
    if not symmetric:cols.append(np.sin(z))
    left=budget-sum(a.shape[1] for a in cols)
    rank=0
    for j,center in enumerate([0.,second]):
        count=left//2 + int(j==0)*(left%2)
        width=evt[j][1] or .04
        radius=np.clip(width*1.6,.024,min(.22,.46*min(second,1-second)))
        u=((GRID-center+.5)%1-.5)/radius
        if symmetric:u=np.abs(u)
        # Complete compact support + zero derivatives at the edge of each window.
        knots=np.linspace(-1.,1.,count+4 if not symmetric else 2*count+3)
        # Uniform cubic cardinal splines. Evaluate the entire first/last support,
        # including the portions outside the interior knot interval.
        d=np.abs((u[:,None]-knots[None,2:-2])/(knots[1]-knots[0]))
        basis=(np.maximum(2-d,0.)**3-4*np.maximum(1-d,0.)**3)/6
        if symmetric:
            # Symmetrize and keep one copy of each pair of mirror basis functions.
            basis=(basis+basis[:,::-1])[:,:count]
        cols.append(basis)
    mat=np.column_stack(cols)
    assert mat.shape[1]==budget
    beta,_,rank,_=lstsq(mat,residuals,cond=1.e-9,lapack_driver="gelsy",check_finite=False)
    return mat@beta,rank

def evaluate(fam):
    d=load("validation",fam)
    assert tuple(d['band'][:2])==('Johnson:V','Johnson:U')
    true=d['y'][:,1];v=d['y'][:,0];prior=d['prior'][:,1];diff=prior-d['prior'][:,0]
    z=np.load(BASE/(fam+'--Johnson_U.npz'))
    assert z['passband'].item()=='Johnson:U' and np.array_equal(z['phase'],GRID)
    cos=bool(z['cosine'])
    pred={};order={}
    for m in ('direct','corrected'):
        g,_,o=z[m+'_tuning']
        scale=z['direct_scale'] if m=='direct' and 'direct_scale' in z.files else 1.
        c=z[m+'_bias']+np.exp(-g*cdist(d['x']*scale,z['centers']*scale,'sqeuclidean'))@z[m+'_weights']
        order[m]=int(o)
        delta=reconstruct(c,int(o),cos)
        if m=='direct':
            pred[m]=direct_curve(prior,delta)
            heat=BASE/heatfile(fam,1)
            if fam in HOT and heat.exists():
                thermal.basis(d)
                pred[m]=thermal.refine(d,1,spec(heat),pred[m])
        else:
            pred[m]=d['classic']+diff+delta
    order['raw']=order['direct']
    # Native V here isolates the correction basis. The learned prediction always uses Classic V.
    bases={'raw':np.zeros_like(true),'direct':prior,'corrected':v+diff}
    fourier={};local={m:np.empty_like(true) for m in bases}
    for m,base in bases.items():
        o=order[m]
        fourier[m]=base+reconstruct(encode(true-base),o,cos)
    rows=[]
    for i,(y,sec) in enumerate(zip(true,d['secondary'])):
        ev=morphology(y,sec)
        evt=morphology(prior[i],sec)
        ranks={}
        for o in set(order.values()):
            modes=[m for m in order if order[m]==o]
            budget=1+o*(1 if cos else 2)
            data=np.column_stack([y-bases[m][i] for m in modes])
            fit,rank=local_fit(data,evt,sec,budget,cos)
            for j,m in enumerate(modes):
                local[m][i]=bases[m][i]+fit[:,j]
                ranks[m]=rank
        for m in bases:
            o=order[m]
            for method,mat in [('fourier',fourier[m]),('local',local[m]),('deployed',pred.get(m))]:
                if mat is None:continue
                curve=mat[i]
                valid=bool(np.isfinite(curve).all() and curve.min()>0)
                # Keep nonpositive reconstructions visible as representation errors.
                measure=bool(np.isfinite(curve).all() and (valid or method!='deployed'))
                metrics=compare_events(ev,morphology(curve,sec)) if measure else {}
                row=dict(id=d['ids'][i],family=fam,region=d['region'][i],target=m,method=method,order=o,
                    parameters=1+o*(1 if cos else 2),rank=ranks[m] if method=='local' else '',valid=int(valid),
                    rms=float(np.sqrt(np.mean((y-curve)**2))) if measure else '',
                    maximum=float(np.max(np.abs(y-curve))) if measure else '')
                for e,(depth,width,timing) in zip(('primary','secondary'),ev):
                    row.update({e+'_depth':depth,e+'_width':width if width is not None else ''})
                for e in ['primary','secondary']:
                    for key in ['flag','depth_abs','width_abs','timing_abs']:
                        field=e+'_'+key;row[field]=metrics.get(field,'')
                rows.append(row)
    with gzip.open(out/(fam+'.csv.gz'),'wt') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(fam,len(true),order,flush=True)
if __name__=='__main__':
    for fam in GROUPS:evaluate(fam)
