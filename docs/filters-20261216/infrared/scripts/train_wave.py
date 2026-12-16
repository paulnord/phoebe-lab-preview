"""Fit isolated traditional and enhanced models. Freeze both before any independent scoring."""
from train13 import *
import regress,extend,choose,shutil,subprocess,datetime
from concurrent.futures import ProcessPoolExecutor
def one(fam):
    marker=Path('analysis',fam+'.ready')
    if marker.exists():
        assert all(digest(f)==h for f,h in read(marker).items())
        return
    for b,band in enumerate(BANDS[1:],1):
        name=model_name(fam,band)
        if not (BASE/(name+'.json')).exists():
            regress.fit(Path('joined'),BASE,fam,b)
        print(fam,band,'baseline')
    if not Path('candidates',fam+'.done').exists():train(fam)
    choose.run(fam)
    if fam in ('detached','semi_secondary','tmap_sdO'):
        shutil.copy('analysis/'+fam+'.json','analysis/'+fam+'.initial.json')
        extend.main(fam)
    rows=read('analysis/'+fam+'.json')
    assert [r['band'] for r in rows]==BANDS[1:]
    keep=[Path('analysis',fam+'.json')]
    for b,r in enumerate(rows,1):
        name=model_name(fam,r['band'])
        src=(Path('final') if r['kernel']>=0 else BASE)/name
        dst=Path('frozen',name)
        shutil.copy(src,dst)
        keep.extend([BASE/name,BASE/(name+'.json'),dst])
        if r['thermal']!='base':
            aux=heatfile(fam,b)
            shutil.copy(Path('final',aux),Path('frozen',aux))
            keep.append(Path('frozen',aux))
    dump(marker,{str(f.resolve().relative_to(Path.cwd())):digest(f) for f in keep})
def freeze():
    files={}
    for fam in GROUPS:
        files.update(read('analysis/'+fam+'.ready'))
    for f in sorted([*Path('code').glob('*.py'),*INPUTS.glob('*'),*Path('scripts').glob('*.py'),BASE/'brightness.npz',BASE/'manifest.json',
                     *Path('.').glob('*protocol.md'),Path('design.json'),Path('design.jsonl.gz')]):
        files[str(f.resolve().relative_to(Path.cwd()))]=digest(f)
    assert not Path('freeze.json').exists() and not list(Path('blind').glob('*.npz'))
    dump('freeze.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,bands=BANDS,classic=CLASSIC_REV,
         prior_models=os.environ['BASE_COMMIT'],partition='8000 training + 2000 development'))
    print('Frozen',digest('freeze.json'),flush=True)
if __name__=='__main__':
    assert not Path('freeze.json').exists()
    # Each fresh child has an isolated candidate list.
    with ProcessPoolExecutor(max_workers=5,max_tasks_per_child=1) as pool:list(pool.map(one,GROUPS))
    freeze()
