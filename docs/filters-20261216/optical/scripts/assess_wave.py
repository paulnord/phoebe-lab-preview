"""Replay locked models on development and newly computed blind panels, retaining invalid returns."""
from train13 import *
from metrics import morphology,compare_events
from regress import direct_curve,prediction
from geometry import describe,secondary_phase
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
def prepare():
    work=Path('joined/blind');work.mkdir(exist_ok=True)
    groups={g['group_id']:g for g in map(json.loads,gzip.open('design.jsonl.gz','rt'))}
    reference=Path(os.environ.get('TEST_REFERENCE','.'))
    with np.load(reference/'results/classic.npz') as z:
        assert np.array_equal(z['phase'],GRID)
        v=dict(zip(z['ids'],z['v'],strict=True))
    lookup={};modes=defaultdict(list)
    for row in csv.DictReader(open('results/attempts.csv')):
        if row['ok']!='True':continue
        k=row['group_id'];g=groups[k]
        assert k not in lookup and g['partition']=='sealed_test'
        path=Path('blind')/(k+'.npz')
        assert digest(path)==row['checksum']
        with np.load(path) as z:
            y=z['flux_native_W_m2']/z['normalization_native_W_m2'][:,None]
            assert np.array_equal(z['phase'],GRID)
            names=json.loads(z['metadata'].item())['passbands']
            if names==BANDS[1:]:
                with np.load(reference/path) as z0:
                    assert json.loads(z0['metadata'].item())['passbands'][0]=='Johnson:V'
                    assert np.array_equal(z0['phase'],GRID)
                    y=np.vstack([z0['flux_native_W_m2'][0]/z0['normalization_native_W_m2'][0],y])
            else:assert names==BANDS
        p=dict(g['members'][0]['parameters'])
        p.pop('native_physical_inputs')
        lookup[k]=p
        x,prior=describe(p)
        modes[family(p)].append(dict(ids=k,region=g['region'],neighborhood=g['neighborhood_id'],pool='supplement' if g['stratum'].startswith('heated/') else 'balanced',
                       classic=v[k],x=x,prior=prior,y=y,secondary=secondary_phase(p)))
    assert len(lookup)==sum(read('native-status.json')['complete'].values()) and set(modes)==set(GROUPS)
    assert not set(g['neighborhood_id'] for k,g in groups.items() if k in lookup)&{r['neighborhood'] for s in ('train','validation') for r in systems(s)}
    for fam,rows in modes.items():
        np.savez(work/(fam+'.npz'),**{k:np.stack([a[k] for a in rows]) for k in rows[0]},phase=GRID,band=BANDS)
    dump(work/'lookup.json',lookup)
    print('Complete independent systems',len(lookup))
def candidate(d,b,fam):
    with np.load(Path('frozen',model_name(fam,BANDS[b]))) as m:
        scale=m['direct_scale'] if 'direct_scale' in m else np.ones(17)
        gamma,_,order=m['direct_tuning']
        c=m['direct_bias']+np.exp(-gamma*cdist(d['x']*scale,m['centers']*scale,'sqeuclidean'))@m['direct_weights']
        z=direct_curve(d['prior'][:,b],reconstruct(c,int(order),bool(m['cosine'])))
    f=Path('frozen',heatfile(fam,b))
    if fam in HOT and f.is_file():z=thermal.refine(d,b,spec(f),z)
    return z
def evaluate(pair):
    fam,split=pair
    d=load(split,fam)
    if split=='blind':
        params=read('joined/blind/lookup.json')
        d['p']=[params[k] for k in d['ids']]
    else:d['pool']=['development']*len(d['x'])
    if fam in HOT:thermal.basis(d)
    rows=[]
    for b,band in enumerate(BANDS[1:],1):
        z={'prior':d['prior'][:,b],'classic':d['classic'],'candidate':candidate(d,b,fam)}
        with np.load(BASE/model_name(fam,band)) as m:
            for method in ['direct','corrected']:z[method]=prediction(m,d['x'],d['prior'],d['classic'],method)
        if split=='validation':
            with np.load(Path('analysis')/model_name(fam,band)) as val:
                for f,y in zip(('old','new'),(z['direct'],z['candidate'])):np.testing.assert_allclose(val[f],y,rtol=0,atol=1e-10)
        for i,key in enumerate(d['ids']):
            y=d['y'][i,b];sec=d['secondary'][i]
            truth=morphology(y,sec)
            for method,out in z.items():
                curve=out[i]
                ok=bool(np.isfinite(curve).all() and np.min(curve)>0)
                reason='' if ok else 'no Classic V' if method in ['corrected','classic'] and not np.isfinite(d['classic'][i]).all() else 'nonpositive or nonfinite'
                row=dict(id=key,neighborhood=d['neighborhood'][i],region=d['region'][i],family=fam,band=band,
                         pool=d['pool'][i],heated=int(d['x'][i,13]>0),method=method,returned=int(ok),failure=reason,
                         rms=float(np.mean((curve-y)**2)**.5) if ok else '',primary_prominence=truth[0][0],secondary_prominence=truth[1][0])
                if ok:row.update(compare_events(truth,morphology(curve,sec)))
                rows.append(row)
    pd.DataFrame(rows).to_csv(f'analysis/{split}-{fam}.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    print(split,fam,'replayed',len(rows)//5,'pairs')
if __name__=='__main__':
    for f,h in read('freeze.json')['files'].items():assert digest(f)==h,f
    prepare()
    with ProcessPoolExecutor(5) as pool:list(pool.map(evaluate,[(f,s) for f in GROUPS for s in ('validation','blind')]))
    for split in ('validation','blind'):
        a=pd.concat([pd.read_csv(f'analysis/{split}-{f}.csv.gz') for f in GROUPS])
        a.to_csv(f'results/{split}-curves.csv.gz',index=False,compression={'method':'gzip','mtime':0})
