"""Reproduce the local, unheated primary-donor PHOEBE preview."""
import argparse,json,math
from collections import Counter
from scipy.stats import qmc
from pathlib import Path
anchor=dict(inclination=89.8,radius_secondary=.229,temperature_ratio=.82,mass_ratio=.24,period=1.1113642,primary_mass=.93,primary_teff=6213)
bounds=dict(inclination=(81,90),radius_secondary=(.200,.244),temperature_ratio=(.73,.94),mass_ratio=(.20,.32),period=(.90,1.35),primary_mass=(.75,1.18),primary_teff=(5450,7200))
warm_anchor=dict(inclination=90,radius_secondary=.241,temperature_ratio=.775,mass_ratio=.22,period=1.1113642,primary_mass=.88,primary_teff=8570)
warm_bounds=dict(inclination=(82,90),radius_secondary=(.214,.249),temperature_ratio=(.70,.89),mass_ratio=(.205,.29),period=(.93,1.32),primary_mass=(.74,1.12),primary_teff=(6950,9800))
def select(warm):
    return (warm_anchor,warm_bounds) if warm else (anchor,bounds)

def design(directory,warm=False):
    anchor,bounds=select(warm)
    rows=[]
    def row(split,i,p):
        q=p['mass_ratio']**(1/3);l=.49*q*q/(.6*q*q+math.log1p(q))
        if p['radius_secondary']>.96*l:return
        rows.append(dict(mode='semi_primary',id=f'semi_primary:{split}:{i}',split=split,p=dict(radius_primary=.30,contact=False,semidetached=True,donor='primary',eccentricity=0,omega=90,epoch=0,distortion=False,irradiation=False,**p)))
    for split,seed,n in [('train',9164694,6),('tune',3187,4),('test',4561,4)]:
        for i,z in enumerate(qmc.Sobol(7,scramble=True,seed=seed+int(warm)*2718).random_base2(n)):
            row(split,i,{k:lo+(hi-lo)*v for (k,(lo,hi)),v in zip(bounds.items(),z)})
    row('test','anchor',anchor)
    for k,step in dict(inclination=2,mass_ratio=.025,radius_secondary=.008,temperature_ratio=.045,period=.09,primary_mass=.10,primary_teff=400).items():
        for sign in (-1,1):
            if bounds[k][0] <= anchor[k]+sign*step <= bounds[k][1]:row('test',f'{k}:{sign}',anchor|{k:anchor[k]+sign*step})
    directory.mkdir(parents=True,exist_ok=True)
    (directory/'design.json').write_text(json.dumps(rows)+'\n')
    print(len(rows),'native jobs')

def train(directory,output,warm=False):
    _,bounds=select(warm)
    from fit import fit
    design=json.loads((directory/'design.json').read_text())
    result={r['id']:r for line in (directory/'native.jsonl').read_text().splitlines() if (r:=json.loads(line))}
    if set(result)!={r['id'] for r in design}:raise RuntimeError('Incomplete native experiment')
    rows=[r|result[r['id']] for r in design]
    model,metrics=fit([r for r in rows if 'flux' in r],bounds=bounds|{'shape':(.0,.96)})
    metrics['native_failures']=dict(Counter(r['error'] for r in rows if 'error' in r))
    (directory/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    anchor=next((r for r in metrics.get('test_rows',[]) if r['id']=='semi_primary:test:anchor'),{})
    if not model or not anchor.get('covered') or anchor['rms']>.015 or anchor['peak']>.05:
        raise RuntimeError('Primary-donor preview did not pass the held-out anchor check')
    output.write_text(json.dumps(dict(schema=1,passband='Johnson:V',modes={'semi_primary':model}),separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in metrics.items() if k!='test_rows'},indent=2))
    print('Holdout anchor:',anchor)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('directory',type=Path)
    arg.add_argument('--output',type=Path,help='Fit an existing completed native design and write the UI model')
    arg.add_argument('--warm',action='store_true',help='Use the warmer primary-donor neighborhood')
    a=arg.parse_args()
    if a.output:train(a.directory,a.output,a.warm)
    else:design(a.directory,a.warm)
