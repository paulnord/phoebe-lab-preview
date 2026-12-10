"""Map each successful trial to Lab coordinates; do not read observed curves."""
import argparse,csv,io,json,zipfile
from pathlib import Path
from design import row

def prepare(source):
 with zipfile.ZipFile(source) as z:
  def records(name):
   with z.open(name+'.csv') as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))
  ctx={r['ephem_id']:r for r in records('summary')}
  rows=[]
  for t in records('trials'):
   if t['status']!='ok':continue
   result=row({**ctx[t['ephem_id']],**t,'selected_geometry':t['geometry']})
   if result is not None:rows.append(result|{'id':t['ephem_id']+'|'+t['geometry']})
  if len({q['id'] for q in rows})!=len(rows):raise ValueError('Duplicate ephemeris/geometry trial')
 return rows

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 a.output.write_text(json.dumps(prepare(a.archive))+'\n')
