"""Publish a local, portable copy of the actual training corpus and supporting review evidence."""
import shutil
import tarfile
from joint_context import *

def main():
    fit=read(OUT/"fit-lock.json")
    scores=read(OUT/"summary.json")
    directory=HERE/"data"
    directory.mkdir(exist_ok=True)
    corpus=OUT/"training-curves.jsonl.gz"
    assert digest(corpus)==fit["training_corpus"]
    shutil.copyfile(corpus,directory/corpus.name)
    assets=ROOT/"site/experiment/hot-wide/joint"
    model=json.loads(gzip.decompress((assets/"weights.json.gz").read_bytes()))
    trained={}
    for mode in MODES:
        count=sum(n for k,n in fit["counts"].items() if k.endswith("/"+mode))
        sizes=[len(term["x"]) for term in model["models"][mode]]
        assert sizes[0]==len(model["support"][mode])==len(model["residuals"][mode]["x"])==count
        trained[mode]=dict(continuum=sizes[0],primary_eclipse_shapes=sizes[1],secondary_eclipse_shapes=sizes[2],phase_correction=count)
    write(directory/"provenance.json",dict(phoebe="2.5.4",passband="Johnson:V",native_tables=fit["table_sha256"],
          sources=fit["counts"],trained=trained,training_sha256=fit["training_corpus"],weights_sha256=fit["weights"],policy_sha256=fit["policy"],
          previous_training_digests={"hot-wide curves":fit["source_locks"][str(WIDE/"runs/curves.jsonl")],
                                    "bridge native curves":fit["source_locks"][str(BRIDGE/"results/native-curves.jsonl.gz")]},
          excluded=["historical final","historical independent","M31 pilot light curves for fitting","bridge sealed","slider sweeps","fresh 160 paired designs"]))
    shutil.copyfile(OUT/"coverage.csv",directory/"validation-by-zone.csv")
    included=["REPORT.md","summary.json","training-curves.jsonl.gz","training-ranges.csv","joint-sweeps.png",
              "fit-lock.json","evaluation-lock.json","blind-designs.json","blind-design-lock.json","blind-proposal-rejections.json",
              "blind-native.jsonl.gz","blind-curves.jsonl.gz","blind-scores.jsonl.gz","blind-summary.json",
              "replay-curves.jsonl.gz","replay-scores.jsonl.gz","replay-summary.json","coverage.csv",
              "sweeps.csv","sweeps.json","real-sliders.json","runtime-parity.json","browser/browser-results.json","development-trials.json.gz"]
    if (OUT/"historical-regressions.csv").is_file(): included.append("historical-regressions.csv")
    with tarfile.open(OUT/"joint-review.tar.gz","w:gz",compresslevel=4) as bundle:
        for name in included: bundle.add(OUT/name,arcname=name)
        for name in ("weights.json.gz","policy.json.gz","fingerprints.mjs","preview.mjs"):
            bundle.add(assets/name,arcname="candidate/"+name)
        bundle.add(directory/"provenance.json",arcname="provenance.json")
        for source in sorted(HERE.iterdir()):
            if source.is_file() and source.suffix in (".py",".mjs",".sh",".json",".md"):
                bundle.add(source,arcname="experiments/joint-hot/"+source.name)
        bundle.add(BRIDGE/"results/official-fingerprints.json",arcname="official-fingerprints.json")
    print("Combined training corpus",digest(directory/corpus.name),"cross-example comparisons",scores["cross_example_comparisons"])

if __name__=="__main__":main()
