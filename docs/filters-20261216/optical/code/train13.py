"""Refit alternative Direct kernels on complete panels. Choice uses validation only."""
from common import *
from geometry import encode, reconstruct
from scipy.linalg import cho_solve,cho_factor
from scipy.spatial.distance import cdist
import thermal,sys
BASE=Path(os.environ['LAB'])/'site/experiment/classic-multiband'
BANDS=read(BASE/'manifest.json')['bands']
HOT=('blackbody','tmap_sdO')
# Relative inverse length scales, in the same order as geometry.describe.
UNIT=[1.]*17
SHAPE=[1.65,.45,1.25,1.1,.85,.65,1.,1.,1.6,.55,1.,1.,.6,.8,.6,1.5,.8]
COLOUR=[.86,.65,.95,.85,1.05,.7,.9,1.,3.7,1.3,.85,1.,.8,.65,.8,1.,1.]
MIX=[1.05,.55,1.15,1.1,.9,.65,.85,.95,2.25,.8,.85,1.,.75,.55,.8,1.25,.9]
ORBIT=[.75,.8,1.3,.85,.77,.45,1.3,1.3,1.45,.42,.94,.85,1.,1.,1.,1.,1.]
HEAT=[.82,.6,1.,.8,.42,.6,.7,.85,1.8,.55,.8,.8,.8,1.1,.36,1.,1.]
TRIALS=[(UNIT,.45,.015),(UNIT,1.3,.08),(SHAPE,.5,.025),(SHAPE,.95,.05),
        (COLOUR,.35,.025),(COLOUR,.85,.05),(MIX,.45,.015),(MIX,.8,.05),
        (ORBIT,.35,.015),(ORBIT,.65,.045),(HEAT,.55,.02),(HEAT,.9,.06)]
def load(split,fam):
    with np.load(Path("joined")/split/(fam+".npz")) as z:
        a={k:z[k] for k in z.files}
    if split!='blind':
        p={r['id']:r['p'] for r in systems(split)}
        a['p']=[p[k] for k in a['ids']]
    return a
def heatfile(fam,b):
    return model_name(fam,BANDS[b]).replace('.npz','-heating.json')
def spec(path):
    return {k:np.asarray(v) for k,v in read(path).items() if k in ['centers','gamma','weights','gate']}
def trial(fam,num):
    return Path('candidates')/(fam+'-'+str(num)+'.npz')
def train(fam):
    t=load('train',fam);v=load('validation',fam)
    cosine=fam in GROUPS[:3]
    y=t['y'][:,1:]-t['prior'][:,1:]
    order=48 if cosine else 96
    n=len(y)
    target=encode(y.reshape(-1,512))[:,:order+1 if cosine else 193].reshape(n,-1)
    bias=target.mean(0);rhs=target-bias
    # Each filter is its own set of targets. Reuse the design factorization across all filters.
    for j,(scale,gamma,ridge) in enumerate(TRIALS):
        x=t['x']*scale
        k=np.exp(-gamma*cdist(x,x,'sqeuclidean'))
        k.flat[::n+1]+=ridge
        w=cho_solve(cho_factor(k,lower=True,overwrite_a=True),rhs)
        pred=bias+np.exp(-gamma*cdist(v['x']*scale,x,'sqeuclidean'))@w
        np.savez(trial(fam,j),scale=scale,gamma=gamma,ridge=ridge,bias=bias.reshape(len(BANDS)-1,-1),
                 weights=w.reshape(n,len(BANDS)-1,-1),coef=pred.reshape(len(pred),len(BANDS)-1,-1))
        print(fam,'kernel',j,flush=True)
    if fam in HOT:
        thermal.basis(t)
        idx=np.flatnonzero(t['x'][:,13]>0)
        for b,band in enumerate(BANDS[1:],1):
            for i,(penalty,gamma) in enumerate([(.005,.7),(.04,.55),(.02,1.1)]):
                mod=thermal.fit(t,b,72,penalty,gamma,idx)
                payload={k:np.ascontiguousarray(a).tolist() for k,a in mod.items()}
                payload.update(family=fam,band=band,train=int(len(idx)),ridge=penalty)
                dump(Path('candidates')/(str(i)+'-'+heatfile(fam,b)),payload)
            print(fam,'thermal',band,flush=True)
    Path('candidates',fam+'.done').write_text('ok\n')
if __name__=='__main__':train(sys.argv[1])
