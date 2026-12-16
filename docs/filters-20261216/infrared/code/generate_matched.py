"""Replay only the independent systems with a verified V reference, leaving refusals on the record."""
from generate import *
def matched():
    assert os.environ['REUSE_TEST_V']=='1'
    lock=read('freeze.json')
    for f,h in lock['files'].items():assert digest(f)==h,f
    reference=Path(os.environ['TEST_REFERENCE'])
    assert digest('design.jsonl.gz')==digest(reference/'design.jsonl.gz')
    groups={g['group_id']:g for g in map(json.loads,gzip.open('design.jsonl.gz','rt'))}
    full=list(csv.DictReader(open(reference/'results/attempts.csv')))
    rows=[r for r in full if r['ok']=='True']
    for r in rows:assert digest(reference/'blind'/(r['group_id']+'.npz'))==r['checksum']
    caps=read('capacity.json')
    available=[h for i in range(max(s['workers'] for s in caps.values())) for h in hosts if i<caps[h]['workers']]
    st=Counter();attempts=Counter();todo={};out={}
    waiting=iter(rows)
    started=0
    with cf.ThreadPoolExecutor(len(available)) as ex:
        while True:
            while available:
                r=next(waiting,None)
                if r is None:break
                k=r['group_id']
                h=available.pop(0)
                todo[ex.submit(one,groups[k],h)]=h
                attempts[r['stratum']]+=1
                if started<sum(v['workers'] for v in caps.values()):time.sleep(.10)
                started+=1
            if not todo:break
            done,_=cf.wait(todo,return_when=cf.FIRST_COMPLETED)
            for job in done:
                available.append(todo.pop(job))
                r=job.result()
                out[r['group_id']]=r
                st[r['stratum']]+=int(r['ok'])
            dump('native-status.json',dict(tried=dict(attempts),complete=dict(st),count=len(out)))
    assert len(out)==len(rows)
    write_csv('results/attempts.csv',[{k:out[r['group_id']].get(k,'') for k in ['group_id','stratum','neighborhood','ok','reason','failed_band','detail','cause','host','checksum']} for r in rows])
    print('Independent panels',sum(st.values()),'of',len(rows))
if __name__=='__main__':matched()
