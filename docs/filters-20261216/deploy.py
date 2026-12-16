"""Install only family and method combinations passing a wave's locked numerical checks."""
import os,json,csv,sys,subprocess,hashlib,io,shutil
from pathlib import Path
import numpy as np
app=Path(os.environ['LAB'])
base=app/'site/experiment/classic-multiband'
relative=base.relative_to(app)
def old(name):
    return subprocess.check_output(['git','-C',app,'show',os.environ['BASE_COMMIT']+':'+str(relative/name)])
def load(path):return json.loads(path.read_bytes())
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def save(path,d):
    path.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
m=json.loads(old('manifest.json'))
with np.load(io.BytesIO(old('brightness.npz'))) as z:
    t=z['log_t'];lookup=z['log_i']
for name,h in m['sha256'].items():
    if name!='brightness.npz':assert sha(base/name)==h,name
validated={}
for wave in sys.argv[1:]:
    root=Path(os.environ['A'])/wave
    lock=load(root/'freeze.json')
    for f,h in lock['files'].items():assert sha(root/f)==h,f
    guard={r['family']:r['include']=='True' for r in csv.DictReader(open(root/'scores/family-checks.csv'))}
    flags=load(root/'scores/numeric.json')
    extra=lock['bands'][1:]
    assert set(extra)==set(flags) and not set(extra)&set(m['bands'])
    with np.load(root/'code/inputs/brightness.npz') as z:
        assert np.array_equal(z['log_t'],t) and np.array_equal(z['log_i'][:,0],lookup[:,0])
        assert z['passbands'].tolist()==lock['bands']
        lookup=np.concatenate([lookup,z['log_i'][:,1:]],axis=1)
    m['bands'].extend(extra)
    m.setdefault('selection_checksums',{})[wave]=sha(root/'freeze.json')
    files={}
    for band in extra:
        validated[band]={}
        assert set(guard)==set(flags[band])
        for fam,rec in flags[band].items():
            name=f"{fam}--{band.replace(':','_')}.npz"
            methods=validated[band][fam]=[k for k in ['corrected','direct'] if not any(rec['release_direct' if k=='direct' else k].values())]
            if not methods:continue
            src=root/'frozen' if guard[fam] else root/'baseline'/relative
            with np.load(src/name) as z:
                assert z['family']==fam and z['passband']==band
                keep={k:z[k] for k in z.files if all(not k.startswith(q+'_') for q in {'direct','corrected'}-set(methods))}
                keep['band_index']=np.int64(m['bands'].index(band))
                for k in methods:assert keep[k+'_weights'].flags.f_contiguous
                if 'direct_scale' in keep:m['direct_kernels'].append(name)
                np.savez_compressed(base/name,**keep)
            files[name]=sha(base/name)
            heating=name.replace('.npz','-heating.json')
            if 'direct' in methods and (src/heating).exists():
                shutil.copy(src/heating,base/heating)
                files[heating]=sha(base/heating)
    m['sha256'].update(files)
    save(root/'scores/models.json',files)
if sys.argv[1:]:
    np.savez_compressed(base/'brightness.npz',log_t=t,log_i=lookup,passbands=m['bands'])
    m['sha256']['brightness.npz']=sha(base/'brightness.npz')
    m['validated']=validated
    save(base/'manifest.json',m)
(base/'availability.mjs').write_text("""// Exported from the same per-method decisions as the model manifest.
// An absent method or an unknown combination outside the original panel stays disabled.
const original = new Set("""+json.dumps(m['bands'][:13])+""");
const validated = """+json.dumps(validated,indent=2)+""";
export function methodsFor(band, group) {
  if (original.has(band)) return ['corrected', 'direct'];
  return validated[band]?.[group]?.slice() ?? [];
}
""")
print('Bands',len(m['bands']),'assets',len(m['sha256']))

if sys.argv[1:]:
    for name in ['availability.mjs','load.mjs','predict.mjs']:
        m['sha256'][name]=sha(base/name)
    save(base/'manifest.json',m)
