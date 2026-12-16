"""Preserve PHOEBE's first reported failure and distinguish a V refusal from a new-band refusal."""
import re,gzip,json,csv,os,sys
from pathlib import Path
from collections import Counter
root=Path(os.environ['A'])/sys.argv[1]
groups={g['group_id']:g for g in map(json.loads,gzip.open(root/'design.jsonl.gz','rt'))}
bands=json.loads((root/'freeze.json').read_bytes())['bands'][int(sys.argv[1]=='infrared'):]
labels=dict(zip(['observed_lc']+[f'filter{i:02d}_lc' for i in range(1,len(bands))],bands))
items=[]
for r in csv.DictReader(open(root/'results/attempts.csv')):
    g=groups[r['group_id']]
    p=g['members'][0]['parameters']
    ref=r['failed_band']
    body=r.get('cause','') or r.get('detail','')
    where=re.search("component='([^']+)' and dataset='([^']+)'(?: at time=([^ ]+))?",body)
    star,dataset,t=where.groups() if where else ('','','')
    affected=labels.get(dataset,ref) if r['ok']=='False' else ''
    if affected=='joint':affected='joint mesh' if r['reason']=='surface mesh' else 'joint calculation'
    which='CK2004' if star=='secondary' else p.get('hot_atmosphere','CK2004') if star else ''
    items.append(dict(group_id=r['group_id'],stratum=r['stratum'],neighborhood=r['neighborhood'],mode=g['mode'],host=r['host'],
      primary=p.get('hot_atmosphere','CK2004'),companion='CK2004',ok=r['ok'],reason=r['reason'],first_failure=affected,
      component=star,atmosphere=which,dataset=dataset,time=t,detail=body))
with (root/'scores/native-locations.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
    w.writeheader();w.writerows(items)
counts=Counter((r['reason'],r['first_failure'],r['component'],r['atmosphere']) for r in items if r['ok']=='False')
print(counts)
print(Counter(r['stratum'] for r in items if r['ok']=='True'))
