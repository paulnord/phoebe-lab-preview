from common import *
from concurrent.futures import ThreadPoolExecutor
import itertools
lab=Path(os.environ['LAB'])/'site/experiment/classic-multiband'
m=read(lab/'manifest.json')
for k,v in m['sha256'].items():assert digest(lab/k)==v
T=Path(os.environ['TEN']); S=Path(os.environ['MB_WORK'])
print('Verified all',len(m['sha256']),'assets in release',os.environ['BASE_COMMIT'])
def join(key):
    part,group=key
    fq=Path('joined')/part
    fq.mkdir(exist_ok=True)
    with np.load(T/'full'/part/(group+'.npz')) as a,np.load(S/'full'/part/(group+'.npz')) as b:
        for k in ['ids','region','neighborhood','phase','secondary','x']:
            assert np.array_equal(a[k],b[k]),(part,group,k)
        assert np.array_equal(a['phase'],GRID)
        assert np.max(np.abs(a['y'][:,0]-b['y'][:,0])) < 1.e-8
        assert np.max(np.abs(a['prior'][:,0]-b['prior'][:,0])) < 1.e-8
        bands13=a['band'].tolist()+b['band'].tolist()[1:]
        assert bands13==m['bands'] and a['band'][0]==b['band'][0]=='Johnson:V'
        data={k:a[k] for k in ['ids','region','neighborhood','phase','secondary','x','classic']}
        for k in ['y','prior']:
            data[k]=np.concatenate([a[k],b[k][:,1:]],axis=1)
            assert np.all(np.isfinite(data[k])) and np.min(data[k])>0
        assert np.allclose(np.median(data['y'],axis=2),1,rtol=0,atol=1e-12)
        np.savez(fq/(group+'.npz'),**data,band=bands13)
        print(part,group,len(data['ids']),len(bands13),'bands')
for a,b in [('train',8000),('validation',2000)]:
    x,y=[{r['id']:r['p'] for r in map(json.loads,(p/(a+'.jsonl')).read_text().splitlines())} for p in [T,S]]
    assert len(x)==b and x==y
assert not {r['neighborhood'] for r in systems('train')}&{r['neighborhood'] for r in systems('validation')}
with ThreadPoolExecutor(4) as p: list(p.map(join,itertools.product(['train','validation'],GROUPS)))
dump('joined/pins.json',dict(branch=os.environ['BASE_COMMIT'],bands=m['bands'],fit=8000,validation=2000,manifest=digest(lab/'manifest.json'),files={str(f):digest(f) for f in Path('joined').glob('*/*.npz')}))
