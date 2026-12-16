"""Heating response on a positive flux scale for any passband, including V."""
from common import *
from geometry import mean_anomaly,blocked,lobe
from scipy.linalg import solve
from scipy.spatial.distance import cdist
from functools import lru_cache
@lru_cache(None)
def brightness():
    with np.load(Path(os.environ["LAB"])/"site/experiment/classic-multiband/brightness.npz") as f:
        return f["log_t"],f["log_i"]
def features(p):
    # Compute the projected illumination and visibility with the pinned disc prior.
    r,s=p['radius_primary'],p['radius_secondary'];q=p['mass_ratio'];e=p['eccentricity']
    i,w=np.deg2rad([p['inclination'],p['omega']])
    t=p['primary_teff'];u=t*p['temperature_ratio'];ef=p['hot_efficiency']
    mean=mean_anomaly(np.pi/2-w,e)+2*np.pi*GRID
    a=mean.copy()
    for _ in range(8):a-=(a-e*np.sin(a)-mean)/(1-e*np.cos(a))
    xx=np.cos(a)-e;yy=np.sqrt(1-e*e)*np.sin(a)
    across=xx*np.sin(w)+yy*np.cos(w);along=xx*np.cos(w)-yy*np.sin(w)
    d=1-e*np.cos(a); sky=np.hypot(along,across*np.cos(i))
    l1=np.where(across>=0,blocked(sky,r,s,t),0);l2=np.where(across<0,blocked(sky,s,r,u),0)
    z=np.sin(i)*across/d;dd=1/d-1
    lt,L=brightness()
    lday=.25*np.log(u**4+.5*ef*t**4*r*r)
    ci=np.cos(i)
    inp=[];shape=[]
    for table in L[1]:
        first,sec,day=np.interp([np.log(t),np.log(u),lday],lt,table)
        weight=np.exp(sec-first)*(s/r)**2;heat=weight*np.expm1(day-sec)
        amp=heat/(1+weight+.5*heat)
        # Strong heating saturates, and a projected disc overlap isolates ingress and egress.
        f=[.42*np.log(t/70000),.6*np.log(u/6000),.55*np.log(r/.13),.7*np.log(s/.2),
           .45*np.log(ef/.65),.8*(s/lobe(q)-.62),.22*float(p['distortion']),
           .52*np.log1p(heat),.4*np.log1p(weight*10),.14*(p.get('hot_loghefrac',-1)+1) if p['hot_atmosphere']=='tmap_sdO' else 0,
           .65*ci,1.0*e*np.sin(w),1.0*e*np.cos(w)]
        h=np.array([amp*z,amp*z*z,amp*z**3,amp*z**4,amp*dd,amp*dd*z,amp*dd*z*z,amp*dd*dd,
                    .35*l1,.35*l1*l1,.40*l2,.40*l2*l2])
        shape.append(h);inp.append(f)
    return np.array(inp),np.array(shape)
def blend(p):
    if not p['irradiation']:return 0.
    # Leave the dense circular M 3-1 corridor unchanged. Fade in outside its physical limits.
    t=p['primary_teff']
    return float(min(1.,max(0.,p['eccentricity']/.08,(t-86000)/12000,(44000-t)/5000,
       (p['mass_ratio']-.65)/.18,(p['period']-.28)/.09,(44-p['inclination'])/10,(.45-p['hot_efficiency'])/.1,
       float(not p['distortion']))))
def basis(d):
    d['mix']=np.array([blend(p) for p in d['p']])
    d['f'],d['h']=[np.stack(v) for v in zip(*(features(p) for p in d['p']))]
def fit(d,b,size,penalty,gamma,indices):
    f=d['f'][indices,b];h=d['h'][indices,b]
    # Select deterministic radial centers in driver space by farthest point sampling.
    centers=[np.argmin(np.sum((f-f.mean(0))**2,axis=1))]
    dist=np.full(len(f),np.inf)
    for _ in range(size-1):
        dist=np.minimum(dist,cdist(f,f[centers[-1:]],'sqeuclidean')[:,0])
        centers.append(np.argmax(dist))
    c=f[centers]
    phi=np.column_stack((np.ones(len(f)),f,np.exp(-gamma*cdist(f,c,'sqeuclidean'))))
    target=np.log(d['y'][indices,b]/d['prior'][indices,b])
    # Marginalize the arbitrary flux scale by centering within each orbit.
    centered=h-h.mean(axis=2,keepdims=True)
    y=target-target.mean(axis=1,keepdims=True)
    G=centered@centered.transpose(0,2,1)
    rhs=phi.T@np.einsum('ijk,ik->ij',centered,y)
    n,k=rhs.shape
    A=((phi[:,:,None]*phi[:,None,:]).reshape(len(f),-1).T@G.reshape(len(f),-1)).reshape(n,n,k,k).transpose(0,2,1,3).reshape(n*k,n*k)
    A.flat[::len(A)+1]+=penalty
    weights=solve(A,rhs.ravel(),assume_a='pos').reshape(n,k)
    return dict(centers=c,weights=weights,gamma=np.array([gamma]))
def apply(d,b,spec,orig):
    f=d['f'][:,b]
    phi=np.column_stack((np.ones(len(f)),f,np.exp(-float(spec['gamma'][0])*cdist(f,spec['centers'],'sqeuclidean'))))
    resid=np.einsum('ij,ijk->ik',phi@spec['weights'],d['h'][:,b])
    y=d['prior'][:,b]*np.exp(resid)
    y/=np.median(y,axis=1,keepdims=True)
    alpha=d['mix'][:,None]
    alpha=np.where((orig.min(axis=1,keepdims=True)<=0)&(d['x'][:,13:14]>0),1.,alpha)
    combined=(1-alpha)*orig+alpha*y
    norm=combined/np.median(combined,axis=1,keepdims=True)
    return np.where(alpha==0,orig,norm)
def refine(d,b,spec,orig):
    amp=d['h'][:,b,0].max(axis=1)
    mix=d['mix']*np.clip((amp-float(spec['gate']))/.10,0.,1.)
    return apply(dict(d,mix=mix),b,spec,orig)
