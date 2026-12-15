"""Check the offline candidate entry point on stored validation controls and an unsupported filter."""
import argparse
import gzip
import subprocess
import sys
import tempfile
from common import *
from predict import run
from prepare import extract


def make_fixtures():
    with gzip.open(RESULTS/"validation-curves.csv.gz","rt") as f:
        rows=[r for r in csv.DictReader(f) if r["band"]=="Johnson:B" and r["method"]=="classic"]
    examples=[]
    by_id={r["id"]:r for r in systems("validation")}
    for area,group,returned in [("eccentric-grazing","detached",1),("m31-overlap","blackbody",1),
                                ("broad-semi-primary","semi_primary",0)]:
        gid=min(r["id"] for r in rows if r["region"]==area and r["family"]==group and int(r["returned"])==returned)
        examples.append(by_id[gid])
    dump(INPUTS/"example-settings.json",examples[0]["p"])
    dump(INPUTS/"replay-examples.json",examples)


def verify_package():
    import csv
    with gzip.open(RESULTS/"validation-curves.csv.gz","rt") as f:
        refs={(r["id"],r["band"],r["method"]):r for r in csv.DictReader(f)}
    chosen=read(INPUTS/"replay-examples.json")
    truth=extract(chosen)
    largest=0.;curves=declines=0
    for i,r in enumerate(chosen):
        for method in ("classic","corrected","direct"):
            result=run(r["p"],bands(),method,r["region"])
            assert np.array_equal(result["phase"],GRID)
            for j,band in enumerate(bands()):
                ref_method="classic" if method=="corrected" and j==0 else method
                ref=refs[r["id"],band,ref_method]
                pred=result["predictions"][band]
                assert pred["available"]==bool(int(ref["returned"]))
                if not pred["available"]:
                    assert pred["relative_flux"] is None
                    declines+=1
                    continue
                y=np.asarray(pred["relative_flux"])
                error=abs(float(np.sqrt(np.mean((truth[i,j]-y)**2)))-float(ref["rms"]))
                assert error<5e-10,(r["id"],method,band,error)
                largest=max(largest,error);curves+=1
    for missing in ("GaiaDR3:G","Kepler:K2"):
        try:run(chosen[0]["p"],[missing])
        except ValueError as exc:assert "Unsupported passband" in str(exc)
        else:raise AssertionError("Unexpected band accepted")
    with tempfile.TemporaryDirectory() as scratch:
        output=Path(scratch)/"curve.json"
        subprocess.run([sys.executable,str(HERE/"predict.py"),str(INPUTS/"example-settings.json"),
                        "--band","SDSS:r","--output",str(output)],check=True)
        check=read(output)
        assert check["predictions"]["SDSS:r"]["available"] and len(check["phase"])==512
    return dict(checked_predictions=curves,checked_abstentions=declines,systems=len(chosen),
                max_abs_rms_difference=largest,unknown_filter_rejections=2,cli_phase_count=512)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--make-fixtures",action="store_true")
    parser.add_argument("--receipt",type=Path)
    args=parser.parse_args()
    if args.make_fixtures:make_fixtures()
    results=verify_package()
    if args.receipt:dump(args.receipt,results)
    print(json.dumps(results))
