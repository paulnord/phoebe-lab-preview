"""Prepare the pinned 13-filter replay in an isolated directory, with V only as reference."""
import json,sys,os,shutil,hashlib
from pathlib import Path
import numpy as np
from astropy.io import fits
wave=Path.cwd()
source=Path(sys.argv[1]).resolve()
D=Path(os.environ['D'])
B=Path(os.environ['SURVEY_BENCH'])
app=Path(os.environ['LAB'])/'site/experiment/classic-multiband'
base=Path('baseline/site/experiment/classic-multiband')
for folder in ['code/inputs','joined/train','joined/validation','analysis','final','candidates','frozen','scores',base]:
    Path(folder).mkdir(exist_ok=True,parents=True)
assert not Path('freeze.json').exists()
for f in ('geometry','regress','metrics','common'):
    shutil.copy(B/(f+'.py'),'code')
for f in ('train13','extend','choose','thermal'):
    s=(D/'code'/(f+'.py')).read_text()
    if f in ('train13','extend'):
        s=s.replace("y=t['y']-t['prior']","y=t['y'][:,1:]-t['prior'][:,1:]").replace('13,-1)','len(BANDS)-1,-1)')
    if f=='choose':
        s=s.replace("c['weights'][:,b]", "c['weights'][:,b-1]").replace("c['bias'][b]","c['bias'][b-1]").replace('trim(c[:,b],','trim(c[:,b-1],')
    s=s.replace('enumerate(BANDS):','enumerate(BANDS[1:],1):')
    Path('code',f+'.py').write_text(s)
tables=json.loads((source/'inputs/responses.json').read_text())
names=['Johnson:V']+list(tables)
npz=np.load(app/'brightness.npz')
assert npz['passbands'][0]==names[0]
t=npz['log_t']
lookup=np.empty((2,len(names),len(t)))
lookup[:,0]=npz['log_i'][:,0]
for i,band in enumerate(names[1:],1):
    file=source/'tables'/tables[band]['file']
    assert hashlib.sha256(file.read_bytes()).hexdigest()==tables[band]['sha256']
    curve=fits.getdata(file,'PTFTABLE')
    wl,w=curve['wl'],curve['fl']
    if tables[band]["weighting"]=="photon":w=w*wl
    else:assert tables[band]["weighting"]=="energy"
    values=wl**-5/np.expm1(0.01438776877/(np.exp(t)[:,None]*wl))
    lookup[:,i]=np.log(np.trapezoid(values*w,wl,axis=1))
np.savez_compressed(base/'brightness.npz',log_t=t,log_i=lookup,passbands=names)
shutil.copy(base/'brightness.npz','code/inputs')
Path('code/inputs/pins.json').write_text(json.dumps(dict(passbands=names,tables=tables),indent=2)+'\n')
(base/'manifest.json').write_text(json.dumps(dict(bands=names))+'\n')
print(names)
