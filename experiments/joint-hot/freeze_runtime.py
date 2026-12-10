"""Pin the two fitted objects and the evaluation rules before scoring held-out data."""
from joint_context import *

def main():
    lock=read(OUT/"fit-lock.json")
    folder=ROOT/"site/experiment/hot-wide/joint"
    hashes={name+".json.gz":lock[key] for name,key in (("weights","weights"),("policy","policy"))}
    for name,expected in hashes.items():
        assert hashlib.sha256(gzip.decompress((folder/name).read_bytes())).hexdigest()==expected
    text="export const fingerprints = "+json.dumps(hashes,indent=2)+";\n"
    pointer=folder/"fingerprints.mjs"
    if not pointer.exists() or pointer.read_text()!=text: pointer.write_text(text)
    files=[folder/"preview.mjs",pointer,folder.parent/"wide-hot.mjs",folder.parent/"preview.mjs",
           ROOT/"site/assets/app.js",WIDE/"src/metrics.py"]
    frozen=dict(candidate=digest(OUT/"fit-lock.json"),files={str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f):digest(f) for f in files},
         split="All pre-existing final and independent sets are replay panels. The new 160-design panel is sealed and excluded from fitting, parameter selection and confidence calibration.",
         thresholds=dict(rms=.01,depth=.02,width=.02,timing=.01,event_depth=.005,event_width=.006,step_error=.02),
         release="Previously passing hot predictions must still render and pass. Qualifying green/yellow zones need at least five passes, at least 90 percent passing, no missed or invented eclipses, and no calibrated curves on native refusals. Check ordinary identity, route identity, and 33 ms input-to-draw budget.")
    target=OUT/"evaluation-lock.json"
    if target.exists(): assert read(target)==frozen
    else: write(target,frozen)
    print("Locked joint weights, physical routing and evaluation criteria",digest(target))

if __name__=="__main__": main()
