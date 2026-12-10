"""Compare the actual JavaScript predictions to the fitting implementation, including difficult work rows."""
import collections
import subprocess
from joint_context import *
import numpy as np
import model
import learn as bridge
from fit_joint import predict

def main():
    spec=json.loads(gzip.decompress((ROOT/"site/experiment/hot-wide/joint/weights.json.gz").read_bytes()))
    core=model.prepare(spec);res={m:bridge.bake(f) for m,f in spec["residuals"].items()}
    selected=[];groups=collections.Counter()
    for r in rows(OUT/"training-curves.jsonl.gz"):
        mode=r["parameters"]["hot_atmosphere"]
        if all(groups[mode,k]>=24 for k in ("ordinary","signed intermediate")): continue
        positive,_=model.predict(core,r["parameters"],bridge.GRID)
        kind="signed intermediate" if positive is None else "ordinary"
        if groups[mode,kind]<24:
            groups[mode,kind]+=1;selected.append((r,kind))
    jobs=[dict(id=r["id"],star="abell46",parameters=r["parameters"]) for r,_ in selected]
    run=subprocess.run(["node",str(HERE/"routes.mjs")],input=json.dumps(jobs),text=True,capture_output=True,check=True)
    maximum=0.;compared=collections.Counter();withheld=0
    for (row,kind),line in zip(selected,run.stdout.splitlines(),strict=True):
        result=json.loads(line);assert row["id"]==result["id"]
        if not result["joint"]:
            withheld+=1;continue
        mode=row["parameters"]["hot_atmosphere"]
        waveform=predict(core,res[mode],row)
        assert waveform is not None and len(waveform)==len(result["joint"]["y"])
        difference=float(np.max(np.abs(waveform-result["joint"]["y"])))
        maximum=max(maximum,difference);assert difference<2e-9,(row["id"],difference)
        compared[mode+"/"+kind]+=1
    assert len(compared)==4,compared
    write(OUT/"runtime-parity.json",dict(compared=compared,guarded=withheld,max_absolute_difference=maximum))
    print("Python/JavaScript parity",compared,"maximum difference",maximum,"guarded",withheld)

if __name__=="__main__":main()
