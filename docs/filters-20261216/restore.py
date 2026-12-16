"""Stage the published row-aligned native panel and independent measurements for the replay."""
import sys,shutil,json,hashlib
from pathlib import Path
import numpy as np
panel=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(panel))
from read_filters import panels, BANDS
pins=json.loads(Path('code/inputs/pins.json').read_text())
assert pins['passbands'][1:]==BANDS
root=Path('native/checkpoint')
root.mkdir(exist_ok=True,parents=True)
for split in ('train','development'):
    count=0
    for row in panels(split):
        k=row['group_id']
        assert k==Path(k).name and k.startswith('mb10k-')
        out=root/(k+'.npz')
        with out.open('wb') as fp:
            np.savez(fp,phase=row['phase'],metadata=json.dumps(row['metadata']),flux_native_W_m2=row['flux_native_W_m2'],
                     normalization_native_W_m2=row['normalization_native_W_m2'])
        count+=1
    assert count==({'train':8000,'development':2000}[split])
baseline=Path('baseline/site/experiment/classic-multiband')
for folder in [baseline,Path('joined/train'),Path('joined/validation'),Path('candidates'),Path('analysis'),Path('final'),Path('frozen')]:
    folder.mkdir(parents=True,exist_ok=True)
shutil.copy('code/inputs/brightness.npz',baseline/'brightness.npz')
shutil.copy('baseline/manifest.json',baseline/'manifest.json')
shutil.copy('../protocol.md','protocol.md')
# Leave the independent native panel compressed until training and selection finish.
# Git source listings omit the final blank line from some original scripts.
# Recreate their exact frozen bytes in the working copy before checking the hashes.
lock=json.loads(Path('freeze.json').read_bytes())
for name,expected in lock['files'].items():
    if name.startswith(('scripts/','code/')):
        file=Path(name)
        raw=file.read_bytes()
        if hashlib.sha256(raw+b'\n').hexdigest()==expected:file.write_bytes(raw+b'\n')
        assert hashlib.sha256(file.read_bytes()).hexdigest()==expected,file
if Path('freeze.json').is_file():Path('freeze.json').rename('published-freeze.json')
print('Training and development files staged. Keep the independent panel sealed during fitting.')
