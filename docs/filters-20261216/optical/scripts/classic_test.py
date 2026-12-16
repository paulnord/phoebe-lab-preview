"""Run the pinned Classic V selector once per independent system without observations."""
from classic import classic_session
from common import *
for path,h in read('freeze.json')['files'].items():assert digest(path)==h
groups={g['group_id']:g for g in map(json.loads,gzip.open('design.jsonl.gz','rt'))}
ids=[r['group_id'] for r in csv.DictReader(open('results/attempts.csv')) if r['ok']=='True']
def controls(k):
    p=dict(groups[k]['members'][0]['parameters'])
    p.pop('native_physical_inputs')
    return p
with classic_session() as predict:
    responses=predict([controls(k) for k in ids])
curves=np.stack([rec.pop('v') for rec in responses])
np.savez_compressed('results/classic.npz',ids=ids,phase=GRID,v=curves)
dump('results/classic.json',dict(zip(ids,responses,strict=True)))
print('Classic returned',int(np.isfinite(curves).all(1).sum()),'of',len(ids))
