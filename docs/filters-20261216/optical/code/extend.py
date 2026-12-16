"""Second validation pass. Additional smoothed Direct fits for the three families with remaining unchanged bands."""
from train13 import *
from choose import run
import choose
WIDE=[.34,.62,.98,.73,.58,.58,1.5,1.5,1.4,.60,1.25,1.1,1.3,1.25,1.3,1.,.8]
SEPARATION=[.5,.63,1.25,.65,.85,.35,1.15,1.05,2.,.65,.6,.65,.85,.85,1.2,1.,.75]
ADDITIONAL=[(UNIT,.22,.12),(UNIT,.4,.16),(ORBIT,.35,.2),(WIDE,.4,.03),(WIDE,.65,.12),
 (SEPARATION,.38,.025),(SEPARATION,.66,.07),(MIX,.24,.08),(MIX,.18,.012),(COLOUR,.7,.14)]
def main(fam):
    off=len(TRIALS)
    t=load('train',fam);v=load('validation',fam)
    cosine=fam in GROUPS[:3]
    y=t['y'][:,1:]-t['prior'][:,1:]
    n=len(y)
    target=encode(y.reshape(-1,512))[:,:49 if cosine else 193].reshape(n,-1)
    bias=target.mean(0)
    for j,(scale,gamma,ridge) in enumerate(ADDITIONAL,off):
        x=t['x']*scale
        k=np.exp(-gamma*cdist(x,x,'sqeuclidean'))
        k.flat[::n+1]+=ridge
        w=cho_solve(cho_factor(k,lower=True,overwrite_a=True),target-bias)
        pred=bias+np.exp(-gamma*cdist(v['x']*scale,x,'sqeuclidean'))@w
        np.savez(trial(fam,j),scale=scale,gamma=gamma,ridge=ridge,bias=bias.reshape(len(BANDS)-1,-1),
                 weights=w.reshape(n,len(BANDS)-1,-1),coef=pred.reshape(len(pred),len(BANDS)-1,-1))
    TRIALS.extend(ADDITIONAL)
    run(fam)
if __name__=='__main__':main(sys.argv[1])
