from panel13 import *
from collections import defaultdict,Counter
def one(g,h):
    path=Path('blind')/(g['group_id']+'.json')
    if path.exists():
        r=read(path)
        assert r['group_id']==g['group_id']
        if r['ok']:assert r['checksum']==digest(path.with_suffix('.npz'))
        return r
    for i in range(5):
        try:
            return run(g,h if i<2 else 'cabbage','blind')
        except (subprocess.SubprocessError,OSError,ValueError,AssertionError) as err:
            print('worker retry',h,i,g['group_id'],str(err)[:120],flush=True)
            if i==4:raise
            time.sleep(2+i*3)
def main():
    for f,h in read('freeze.json')['files'].items():assert digest(f)==h
    plan=read('design.json')['strata'];streams=defaultdict(list)
    for line in gzip.open('design.jsonl.gz','rt'):
        g=json.loads(line)
        assert g['sequence']==len(streams[g['stratum']])
        streams[g['stratum']].append(g)
    assert all(len(streams[k])==s['total'] for k,s in plan.items())
    attempts=Counter();success=Counter();busy=Counter();todo={};seen={}
    caps=read('capacity.json')
    free=[h for i in range(max(s['workers'] for s in caps.values())) for h in hosts if i<caps[h]['workers']]
    turns=0;recovered=sum(1 for _ in Path('blind').glob('*.json'))
    with cf.ThreadPoolExecutor(len(free)) as ex:
        while True:
            while free:
                valid=[k for k in plan if success[k]+busy[k]<plan[k]['goal'] and attempts[k]<plan[k]['total']]
                if not valid:break
                k=min(valid,key=lambda k:(success[k]+busy[k])/plan[k]['goal'])
                g=streams[k][attempts[k]]
                h=free.pop(0)
                todo[ex.submit(one,g,h)]=(h,k)
                if turns<sum(s['workers'] for s in caps.values()) and recovered<10:time.sleep(.10)
                turns+=1;attempts[k]+=1;busy[k]+=1
            if not todo:break
            dump('native-status.json',dict(tried=dict(attempts),complete=dict(success),running=dict(busy),count=len(seen)))
            done,_=cf.wait(todo,return_when=cf.FIRST_COMPLETED)
            for f in done:
                h,k=todo.pop(f);r=f.result()
                seen[r['group_id']]=r
                success[k]+=int(r['ok']);busy[k]-=1;free.append(h)
                if len(seen)%25==0:print(time.strftime('%T'),len(seen),'processed,',sum(success.values()),'complete of 288',flush=True)
    assert all(success[k]==s['goal'] or attempts[k]==s['total'] for k,s in plan.items())
    rows=[seen[g['group_id']] for k in plan for g in streams[k][:attempts[k]]]
    write_csv('results/attempts.csv',[{k:r.get(k,'') for k in ['group_id','stratum','neighborhood','ok','reason','failed_band','detail','cause','host','checksum']} for r in rows])
    dump('native-status.json',dict(tried=dict(attempts),complete=dict(success),running=dict(busy),count=len(seen)))
    print('Fresh complete native panels:',sum(success.values()),success,'attempted',len(seen))
if __name__=='__main__':main()
