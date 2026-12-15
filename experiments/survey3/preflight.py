"""Record the exact native corpus and require the same worker implementation on every host."""
import argparse
import shlex
import socket
import subprocess
from common import *

def receipt():
    def rev(expression):
        return subprocess.check_output(["git","-C",CORPUS,"rev-parse",expression],text=True).strip()
    assert digest(EXT/"provenance/table-manifest.json")==read(INPUTS/"pins.json")["table_manifest_sha256"]
    assert read(EXT/"summary.json")["profiles"]=={"train":8000,"development":2000}
    assert read(EXT/"summary.json")["passbands"]==bands()[1:]
    assert read(EXT/"provenance/pilot-check.json")==read(RESULTS/"native-pilot.json")
    assert read(EXT/"provenance/blind-pilot.json")==read(RESULTS/"blind-pilot.json")
    subprocess.run(["sha256sum","--quiet","-c","SHA256SUMS"],cwd=EXT,check=True)
    subprocess.run(["sha256sum","--quiet","-c","SHA256SUMS"],cwd=BATCH,check=True)
    files={str(p.relative_to(EXT/"method")):digest(p) for p in sorted((EXT/"method").rglob("*.py"))}
    data=dict(commit=rev("HEAD"),parent=CORPUS_REV,batch=str(EXT.relative_to(CORPUS)),
              tree=rev("HEAD:"+str(EXT.relative_to(CORPUS))),sha256sums=digest(EXT/"SHA256SUMS"),
              original_tree=rev("HEAD:"+str(BATCH.relative_to(CORPUS))),software=files)
    path=RESULTS/"corpus.json"
    if path.exists():
        assert read(path)==data
    else:
        dump(path,data)
    print("Corpus verified",data["commit"])


def workers(hosts):
    from native import DEFAULT_ROOT
    root=os.path.expanduser(os.environ.get("MB_NATIVE_ROOT",DEFAULT_ROOT))
    data=read(RESULTS/"corpus.json")["software"]
    for h in hosts:
        cmd=["sha256sum"]+[root+"/software/"+name for name in data]
        if h not in ("local",socket.gethostname().split(".")[0]):
            cmd=["ssh","-T","-o","BatchMode=yes",h,shlex.join(cmd)]
        hashes=[line.split()[0] for line in subprocess.check_output(cmd,text=True).splitlines()]
        assert hashes==list(data.values()),h
        print("Worker checked",h)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--hosts",default="")
    args=parser.parse_args()
    receipt()
    if args.hosts:workers(args.hosts.split(","))
