"""Run the pinned ten-passband PHOEBE worker, checkpointing each fresh test parent."""
import argparse
import base64
import concurrent.futures as cf
import gzip
import io
import itertools
import shlex
import socket
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from common import *

HOSTS=("cabbage","boole","ada","somerville")
DEFAULT_ROOT="~/phoebe-corpus-compute/multiband-10k-20261211"


def cmd_for(host,regime):
    # The original panel environment and staged tables are reused on every host.
    root=os.environ.get("MB_NATIVE_ROOT",DEFAULT_ROOT)
    default=("~/phoebe-corpus-compute/v1.1.0/runtime/.venv/bin/python" if host=="somerville"
             else "~/scratch/sz-her-native-pQYptUBk/.venv/bin/python")
    interp=os.environ.get("MB_NATIVE_PYTHON",default)
    args=["nice","-n","8",os.path.expanduser(interp),os.path.expanduser(root)+"/software/panel.py",regime]
    if host in ("local",socket.gethostname().split(".")[0]):
        return args
    return ["ssh","-T","-o","BatchMode=yes","-o","ConnectTimeout=10","-o","ServerAliveInterval=20",
            "-o","ServerAliveCountMax=3",host,shlex.join(args)]


def one(host,g,logs):
    logs.mkdir(parents=True,exist_ok=True)
    with (logs/(g["group_id"]+".log")).open("a") as log:
        proc=subprocess.run(cmd_for(host,g["regime"]),input=json.dumps(g)+"\n",stdout=subprocess.PIPE,
                            stderr=log,text=True,timeout=1500,check=True)
    panels=[json.loads(s[6:]) for s in proc.stdout.splitlines() if s.startswith("PANEL ")]
    if len(panels)!=1 or panels[0]["group_id"]!=g["group_id"]:
        raise ValueError("Missing/mismatched native panel for "+g["group_id"])
    ret=panels[0]
    if not ret["ok"]:
        return {k:v for k,v in ret.items() if k!="payload"}|dict(host=host),None
    raw=base64.b64decode(ret["payload"],validate=True)
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        m=json.loads(z["metadata"].item())
        a=z["flux_native_W_m2"]
        assert a.shape==(10,512) and np.all(np.isfinite(a)&(a>0)) and np.array_equal(GRID,z["phase"])
        assert np.array_equal(np.median(a,axis=1),z["normalization_native_W_m2"])
        assert m["group_id"]==g["group_id"] and m["partition"]==g["partition"] and m["passbands"]==bands()
        assert m["phoebe_version"]=="2.5.4" and m["driver_parameters"]==g["members"][0]["parameters"]
        assert m["neighborhood_id"]==g["neighborhood_id"]
    return dict(ok=True,host=host,group_id=g["group_id"],checksum=hashlib.sha256(raw).hexdigest()),raw


def pilot(hosts):
    # Replay known training settings at full size, including their native V and all nine other bands.
    refs={}
    for r in systems("train"):
        if r["family"] not in refs:
            refs[r["family"]]=r
    wanted={r["id"]:r for r in refs.values()}
    jobs={}
    for path in sorted((BATCH/"sampling").rglob("train_*.jsonl.gz")):
        with gzip.open(path,"rt") as f:
            for line in f:
                g=json.loads(line)
                if g["group_id"] in wanted:
                    jobs[wanted[g["group_id"]]["family"]]=g
    selected=("contact","blackbody","tmap_sdO","detached","semi_primary","semi_secondary")
    todo=[(hosts[j%len(hosts)],jobs[k]) for j,k in enumerate(selected)]
    def replay(task):
        host,g=task
        r=wanted[g["group_id"]]
        receipt,raw=one(host,g,WORK/"native-pilot-logs")
        assert receipt["ok"],receipt
        with np.load(io.BytesIO(raw),allow_pickle=False) as z, np.load(BATCH/"records/train"/r["file"],allow_pickle=False) as s:
            ref=s["flux_native_W_m2"][r["row"]]
            got=z["flux_native_W_m2"]
            diff=got/np.median(got,axis=1)[:,None]-ref/np.median(ref,axis=1)[:,None]
            peak=float(np.max(abs(diff)));rms=float(np.sqrt(np.mean(diff**2)))
            assert peak<1e-8 and rms<1e-9 and np.max(abs(got/ref-1))<1e-8,(r["id"],peak,rms)
            return dict(host=host,family=r["family"],id=r["id"],bands=10,phases=512,max_abs=peak,rms=rms)
    with cf.ThreadPoolExecutor(max_workers=len(todo)) as ex:
        out=list(ex.map(replay,todo))
    dump(RESULTS/"native-pilot.json",dict(passed=True,training_reference_replays=out))
    print("Native pilot passed",len(out),"complete reference systems",flush=True)


def proposals():
    with gzip.open(INPUTS/"fresh-proposals.jsonl.gz","rt") as f:
        return [json.loads(s) for s in f]


def projected(g):
    p=dict(g["members"][0]["parameters"])
    p.pop("native_physical_inputs")
    return dict(id=g["group_id"],split="test",source_split="fresh",region=g["region"],
                mode=g["mode"],family=family(p),variant=g["members"][0]["variant"],
                neighborhood=g["neighborhood_id"],p=p)


def generate(hosts,slots):
    from lock import verify
    verify()
    assert read(RESULTS/"native-pilot.json")["passed"]
    folder=WORK/"fresh-native"
    folder.mkdir(exist_ok=True)
    spec=read(INPUTS/"fresh-design.json")
    goal=spec["quota_per_stratum"]
    groups=defaultdict(list)
    for g in proposals():
        groups[g["stratum"]].append(g)
    success=Counter();refused=Counter();inflight=Counter();cursor=Counter()
    pending={};retries=Counter()
    def commit(g,receipt,raw):
        if raw is not None:
            path=folder/(g["group_id"]+".npz")
            path.with_suffix(".tmp").write_bytes(raw)
            path.with_suffix(".tmp").replace(path)
        dump(folder/(g["group_id"]+".json"),receipt)
    # Resume at the same ordered candidates, even if completed jobs were reported out of order.
    previous={}
    for g in itertools.chain.from_iterable(groups.values()):
        path=folder/(g["group_id"]+".json")
        if path.exists():
            r=read(path)
            assert r["group_id"]==g["group_id"]
            if r["ok"]: assert digest(path.with_suffix(".npz"))==r["checksum"]
            previous[g["group_id"]]=r
    def status(state):
        dump(WORK/"native-status.json",dict(state=state,complete=sum(success.values()),goal=len(groups)*goal,
            refusals=sum(refused.values()),active=len(pending),
            strata={k:dict(ok=success[k],refused=refused[k],in_flight=inflight[k]) for k in groups}))
    available=[h for _ in range(slots) for h in hosts]
    with cf.ThreadPoolExecutor(max_workers=len(available)) as ex:
        while sum(success.values())<goal*len(groups):
            while available:
                eligible=[k for k in groups if success[k]+inflight[k]<goal and cursor[k]<len(groups[k])]
                if not eligible:break
                k=min(eligible,key=lambda s:(success[s]+inflight[s],cursor[s],s))
                g=groups[k][cursor[k]]
                cursor[k]+=1
                if g["group_id"] in previous:
                    (success if previous[g["group_id"]]["ok"] else refused)[k]+=1
                    continue
                host=available.pop(0)
                fut=ex.submit(one,host,g,WORK/"native-logs")
                pending[fut]=(host,k,g)
                inflight[k]+=1
            status("generating")
            if not pending:
                if sum(success.values())<goal*len(groups):
                    raise RuntimeError("Frozen reserves exhausted: "+str(dict(success)))
                break
            done,_=cf.wait(pending,return_when=cf.FIRST_COMPLETED)
            for fut in done:
                host,k,g=pending.pop(fut)
                try:
                    receipt,raw=fut.result()
                except (subprocess.SubprocessError,OSError,ValueError) as exc:
                    retries[g["group_id"]]+=1
                    if retries[g["group_id"]]>3:raise
                    print("Retrying infrastructure failure",g["group_id"],host,str(exc)[:130],flush=True)
                    other=available.pop(0) if available else host
                    if other!=host:available.append(host)
                    pending[ex.submit(one,other,g,WORK/"native-logs")]=(other,k,g)
                    continue
                commit(g,receipt,raw)
                (success if receipt["ok"] else refused)[k]+=1
                available.append(host);inflight[k]-=1
    status("complete")
    print("Fresh panels complete",dict(success),"refusals",dict(refused),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["pilot","generate"])
    parser.add_argument("--hosts",default=",".join(HOSTS))
    parser.add_argument("--slots",type=int,default=8)
    args=parser.parse_args()
    if args.stage=="pilot":pilot(args.hosts.split(","))
    else:generate(args.hosts.split(","),args.slots)
