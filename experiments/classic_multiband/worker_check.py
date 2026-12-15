"""Verify that every native worker has the exact published PHOEBE adapter and input templates."""
import argparse
import shlex
import socket
import subprocess
from common import *


def check(hosts):
    base=Path(os.path.expanduser(os.environ.get("MB_NATIVE_ROOT","~/phoebe-corpus-compute/multiband-10k-20261211")))
    files={str(base/"software"/s):digest(BATCH/"method"/s) for s in (
        "common.py","worker.py","panel.py","native_inputs.py","tables.py",
        "pinned/hot.py","pinned/ordinary.py","pinned/native_planck.py")}
    for name in ("templates.json","table-manifest.json"):
        files[str(base/"inputs"/name)]=digest(BATCH/"provenance"/name)
    for host in hosts:
        args=["sha256sum",*files]
        if host not in ("local",socket.gethostname().split(".")[0]):
            args=["ssh","-o","BatchMode=yes",host,shlex.join(args)]
        text=subprocess.check_output(args,text=True)
        assert {line.split(maxsplit=1)[1].strip():line.split()[0] for line in text.splitlines()}==files
    dump(RESULTS/"native-worker-inputs.json",dict(hosts=hosts,source_commit=CORPUS_REV,
        sha256={str(Path(path).relative_to(base)):s for path,s in files.items()}))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--hosts",default="cabbage,boole,ada,somerville")
    check(parser.parse_args().hosts.split(","))
