"""Validate independent inclination perturbations that were not fitted."""
import json, subprocess,sys
from pathlib import Path
import numpy as np

def main(d):
 read=lambda p:json.loads(p.read_text())
 index=lambda p:{x['id']:x for line in p.read_text().splitlines() if (x:=json.loads(line))}
 anchor=index(d/'training-native.jsonl')
 sweep=index(d/'sweeps'/'training-native.jsonl')
 design={x['id']:x for x in read(d/'training-design.json')}
 rows=read(d/'sweeps'/'training-design.json')
 pairs=[]
 for s in rows:
  ident=s['id'].removesuffix(':inclination')
  if 'flux' not in anchor.get(ident,{}) or 'flux' not in sweep.get(s['id'],{}):continue
  pairs.append((design[ident],s))
 engine=Path(__file__).with_name('verify_broad_preview.mjs')
 vals=read(d/'broad-model.json')
 out=json.loads(subprocess.check_output(['node',str(engine),str(d/'broad-model.json')],input=json.dumps([r for pair in pairs for r in pair]),text=True))
 for mode in vals['modes']:
  counts=0; similarity=[]; ratio=[]
  for j,(x,y) in enumerate(pairs):
   if x['mode']!=mode or any(z is None for z in out[2*j:2*j+2]):continue
   counts+=1
   ref=np.asarray(sweep[y['id']]['flux'])-anchor[x['id']]['flux']
   test=np.asarray(out[2*j+1])-out[2*j]
   amplitude=np.sqrt(np.mean(ref**2))
   # Near face-on some differences are too small to score robustly.
   if amplitude<.00035:continue
   refn=np.linalg.norm(ref);testn=np.linalg.norm(test)
   similarity.append(float(ref@test/max(1e-15,refn*testn)))
   ratio.append(float(testn/refn))
  print(mode,dict(paired=counts,measurable=len(similarity),median_cosine=float(np.median(similarity)) if similarity else None,
                  positive_direction=sum(x>0 for x in similarity),amplitude_ratios=ratio))

if __name__=='__main__':main(Path(sys.argv[1]))
