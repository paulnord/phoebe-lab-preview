"""Content lock written after validation. Verify it before computing or reading fresh test targets."""
import argparse
from common import *

LOCK=RESULTS/"selection-lock.json"
FILES=("common.py","preflight.py","prepare.py","audit.py","responses.py","geometry.py","classic.py",
       "classic-harness.js","stage.py","regress.py","batch.py","metrics.py","score.py","pilot.py",
       "fresh_design.py","native.py","lock.py","pack_fresh.py","predict.py")


def inputs():
    files=[HERE/x for x in FILES]
    files += [INPUTS/x for x in ("protocol.md","pins.json","split.csv.gz","brightness.npz","fresh-design.json","fresh-proposals.jsonl.gz")]
    files += [RESULTS/x for x in ("validation-metrics.csv","validation-decisions.csv","validation-curves.csv.gz",
             "validation-tuning.json","pilot.json","overlap-audit.json","blind-pilot.json","native-pilot.json","corpus.json")]
    files += [MODELS/model_name(group,b) for group in GROUPS for b in bands()[1:]]
    return sorted(files)


def freeze():
    hashes={str(p.relative_to(HERE)):digest(p) for p in inputs()}
    assert read(INPUTS/"pins.json")["split_counts"]=={"train":8000,"validation":2000}
    assert read(RESULTS/"native-pilot.json")["passed"] and read(RESULTS/"pilot.json")["passed"] and read(RESULTS/"blind-pilot.json")["passed"]
    if LOCK.exists():
        assert hashes==read(LOCK)["sha256"],"existing selection lock differs"
    else:
        dump(LOCK,dict(sha256=hashes,selection="Gaussian kernel settings and Fourier order chosen on validation RMS",
             decision="At least 20 common systems and five neighborhoods; both paired neighborhood-bootstrap 95% lower gain bounds positive; no more than max(2, 2% of conjunctions) additional missed/invented events against either control.",
             test="Fresh Sobol seed and ordered replacements frozen before native simulation; 40 successes per stratum."))
    print("Verified selection lock",digest(LOCK),flush=True)


def verify():
    for name,sha in read(LOCK)["sha256"].items():
        assert digest(HERE/name)==sha, "Selection lock mismatch: "+name


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["freeze","verify"])
    if parser.parse_args().action=="freeze":freeze()
    else:verify()
