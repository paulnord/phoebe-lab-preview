"""Run band jobs per geometry locally or on a comma-separated list of SSH hosts."""
import argparse
import concurrent.futures as cf
import itertools
import shlex
import socket
import subprocess
import sys
from common import *
from regress import fit


def local_group(data, output, group, jobs):
    with cf.ProcessPoolExecutor(max_workers=jobs) as pool:
        results = [pool.submit(fit,data,output,group,b) for b in range(1,4)]
        for fut in results:
            fut.result()


def call(cmd):
    subprocess.run(cmd, check=True)


def distribute(host,groups,args,output):
    local = host in ("local","localhost",socket.gethostname().split(".")[0])
    path = WORK / ("pilot" if args.pilot else "full")
    if not local:
        # Private directory under the worker account; stage only train and validation by family.
        base=f"phoebe-preview-training/{WORK.name}/worker"
        code=base+"/code"
        remote_out=base+"/models"
        remote=lambda words: call(["ssh","-o","BatchMode=yes",host,shlex.join([str(v) for v in words])])
        remote(["mkdir","-p",code,base+"/data/train",base+"/data/validation",remote_out])
        call(["rsync","-a",*[str(HERE/n) for n in ("batch.py","common.py","regress.py","geometry.py")],host+":"+code+"/"])
    for group in groups:
        if local:
            local_group(path,output,group,args.jobs)
        else:
            for split in ("train","validation"):
                call(["rsync","-a",str(path/split/(group+".npz")),host+":"+base+"/data/"+split+"/"])
            remote(["env","OPENBLAS_NUM_THREADS=1","OMP_NUM_THREADS=1","MKL_NUM_THREADS=1","python3",code+"/batch.py",
                    "--worker",group,"--data",base+"/data","--output",remote_out,"--jobs",args.jobs])
            call(["rsync","-a","--include",group+"--*","--exclude","*",host+":"+remote_out+"/",str(output)+"/"])
        print(host,group,"3 band jobs complete",flush=True)
    return [(g,host) for g in groups]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--hosts",default="local")
    parser.add_argument("--jobs",type=int,default=3)
    parser.add_argument("--pilot",action="store_true")
    parser.add_argument("--worker",choices=GROUPS)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.worker:
        local_group(args.data,args.output,args.worker,args.jobs)
        return
    if not args.pilot and not read(RESULTS/"pilot.json")["passed"]:
        raise RuntimeError("Pilot has not passed")
    hosts=args.hosts.split(",")
    output=WORK/"pilot/models" if args.pilot else MODELS
    output.mkdir(parents=True,exist_ok=True)
    groups=("detached","contact","semi_primary","semi_secondary","blackbody","tmap_sdO")
    # Largest geometry is assigned to a dedicated host in a four-host run.
    allocations=[[] for _ in hosts]
    for j,g in enumerate(groups):
        allocations[[0,1,2,3,1,2][j] if len(hosts)==4 else j%len(hosts)].append(g)
    with cf.ThreadPoolExecutor(max_workers=len(hosts)) as ex:
        futures=[ex.submit(distribute,h,a,args,output) for h,a in zip(hosts,allocations) if a]
        receipts=dict(itertools.chain.from_iterable(f.result() for f in futures))
    assert len(list(output.glob("*.npz")))==18
    if not args.pilot:
        trials=[read(output/(model_name(g,b)+".json")) for g in GROUPS for b in bands()[1:]]
        dump(RESULTS/"validation-tuning.json",trials)
        dump(RESULTS/"workers.json",dict(host_by_geometry=receipts,band_jobs=18))
        for g in GROUPS:
            for b in bands()[1:]:
                (output/(model_name(g,b)+".json")).unlink()


if __name__=="__main__":
    main()
