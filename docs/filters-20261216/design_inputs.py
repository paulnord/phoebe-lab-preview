"""Draw input-only test proposals, excluding the old corpus and every previous proposal."""
from reserve import historical,base,d
from pathlib import Path
from collections import defaultdict
from scipy.stats import qmc
from scipy.spatial import cKDTree
import os,numpy as np,hashlib,json,gzip
def records(p):
    return [json.loads(line) for line in gzip.open(p,'rt')]
def main():
    old,occupied,pools=historical()
    assert hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest()==json.load(open(base.HERE/'inputs/fresh-design.json'))['base_design_sha256']
    extra=defaultdict(list)
    for name in ['train','blind']:
        for g in records(Path(os.environ['OLD_TUNE'])/(name+'.jsonl.gz')):
            if name=='train': occupied.add(g['neighborhood_id'])
            extra[g['mode']].append(d.metric(g['members'][0]['parameters'],*g['proposed_radii_over_a']))
    for f in [Path(os.environ['D'])/'design.jsonl.gz']:
        for g in records(f):
            # Test-only cells stay on the test side. Exclude every prior draw in the full physical metric.
            extra[g['mode']].append(d.metric(g['members'][0]['parameters'],*g['proposed_radii_over_a']))
    for k,m in extra.items():old[k]=cKDTree(np.vstack([old[k].data,m]))
    seen=defaultdict(d.Near);out=[];receipt={};bands=['Johnson:V','Cousins:R','SDSS:u','SDSS:i','SDSS:z','2MASS:J','2MASS:H','2MASS:Ks']
    for region,atm in list(base.STRATA)+[('heated','blackbody'),('heated','tmap_sdO')]:
        label=region+'/'+atm
        n=0;seed=int.from_bytes(hashlib.sha256(('filters_20261216_fresh/'+label).encode()).digest()[:4],'big')
        stream=qmc.Sobol(d=30,scramble=True,seed=seed)
        name='broad-hot' if region=='heated' else region
        goal=36 if region=='heated' else 24
        total=160 if region=='heated' else 115
        draw=0
        while n<total and draw<2097152:
            for u in stream.random(256):
                draw+=1
                if region=='heated':u[12]*=.54
                try:
                    if name=='m31-overlap':base.m31_screen(u,occupied)
                    p,g=d.proposal(name,u);m=g['mode']
                    cell=d.neighborhood(m,p)
                    if cell in occupied:continue
                    vector=d.metric(p,*g['proposed_radii_over_a'])
                    dist=old[m].query(vector,p=np.inf)[0]
                    if dist<=1 or seen[m].distance(vector)<=.30:continue
                    vs=d.variants(p,g,name,u)
                    v=next(z for z in vs if z['variant']==atm) if atm!='ordinary' else vs[int(u[29]*len(vs))]
                except (d.Rejected,ArithmeticError,ValueError,RuntimeError):continue
                if region=='heated':assert v['parameters']['irradiation']
                uid=f'newfilters-{region}-{atm}-{n:03d}'
                v['id']=uid
                g.update(group_id=uid,group_size=1,partition='sealed_test',stratum=label,sequence=n,
                         sobol_index=draw-1,neighborhood_id=cell,members=[v],region=name,
                         prior_min_distance=float(dist),passbands=bands)
                out.append(g);seen[m].add(vector);n+=1
                if n==total:break
        assert n==total,(label,n)
        receipt[label]=dict(total=n,goal=goal,seed=seed,draws=draw)
        print(label,n,draw,flush=True)
    assert len({g['group_id'] for g in out})==len(out)
    assert not occupied.intersection(g['neighborhood_id'] for g in out)
    raw=gzip.compress(b''.join((json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode() for r in out),mtime=0)
    Path('design.jsonl.gz').write_bytes(raw)
    Path('design.json').write_text(json.dumps(dict(strata=receipt,sha256=hashlib.sha256(raw).hexdigest(),
        min_gap=min(g['prior_min_distance'] for g in out),source_cells_excluded=len(occupied)),indent=2)+'\n')
if __name__=='__main__':main()
