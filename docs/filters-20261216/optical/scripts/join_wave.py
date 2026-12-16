"""Attach additional native bands to the protected replay panel by whole-system ID."""
from common import *
from geometry import describe
import sys
source=Path(sys.argv[1])
def build(split,fam):
    root=Path('joined')/split
    cache=root/(fam+'.reference.npz')
    if not cache.exists():
        d=np.load(Path(os.environ['D'])/'joined'/split/(fam+'.npz'))
        data={k:d[k] for k in ('phase','x','classic','ids','secondary','region','neighborhood')}
        assert np.array_equal(d['phase'],GRID) and d['band'][0]=='Johnson:V'
        rows={r['id']:r for r in systems(split)}
        vals=[]
        for j,uid in enumerate(d['ids']):
            r=rows[uid]
            assert (r['neighborhood'],r['region'],family(r['p']))==(data['neighborhood'][j],data['region'][j],fam)
            x,p=describe(r['p'])
            np.testing.assert_allclose(x,data['x'][j],rtol=2e-13,atol=2e-14)
            vals.append(p)
        prior=np.stack(vals)
        np.testing.assert_allclose(prior[:,0],d['prior'][:,0],rtol=2e-13,atol=2e-14)
        np.savez(cache,**data,prior=prior,band=bands(),y_v=d['y'][:,0])
        print(split,fam,len(vals),'V prior and input replay confirmed')
    if '--prepare' in sys.argv:return
    with np.load(cache) as z: panel=dict(z)
    assert panel['band'].tolist()==bands()
    y=np.empty_like(panel['prior'])
    y[:,0]=panel.pop('y_v')
    for j,uid in enumerate(panel['ids']):
        with np.load(source/'checkpoint'/(uid+'.npz'),allow_pickle=False) as z:
            m=json.loads(str(z['metadata']))
            assert m['group_id']==uid and m['neighborhood_id']==panel['neighborhood'][j]
            assert m['partition']=={'train':'train','validation':'development'}[split] and m['passbands']==bands()[1:]
            assert np.array_equal(z['phase'],GRID)
            raw=z['flux_native_W_m2']
            assert np.isfinite(raw).all() and raw.min()>0
            norm=np.median(raw,axis=1)
            np.testing.assert_array_equal(norm,z['normalization_native_W_m2'].reshape(-1))
            y[j,1:]=raw/norm[:,None]
    np.savez(root/(fam+'.npz'),**panel,y=y)
    print(split,fam,y.shape)
for split in ('train','validation'):
    for fam in GROUPS:build(split,fam)
