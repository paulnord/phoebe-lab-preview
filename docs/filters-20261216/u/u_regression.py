"""Describe regression distance, coverage and event failures without changing the U predictor."""
from train13 import BASE,load,GROUPS
from pathlib import Path
from scipy.spatial.distance import cdist
import pandas as pd,numpy as np,os
out=Path(os.environ['A'])/'u'
rows=[];events=[]
for fam in GROUPS:
    d=load('validation',fam)
    r=pd.read_csv(out/(fam+'.csv.gz'))
    with np.load(BASE/(fam+'--Johnson_U.npz')) as m:
        scale=m['direct_scale'] if 'direct_scale' in m else np.ones(17)
        nearest=cdist(d['x']*scale,m['centers']*scale).min(1)
    a=pd.DataFrame(dict(id=d['ids'],family=fam,region=d['region'],neighborhood=d['neighborhood'],distance=nearest,
        quartile=1+pd.qcut(nearest,4,labels=False),classic_available=np.isfinite(d['classic']).all(axis=1))).set_index('id')
    for method in ('fourier','local','deployed','correction'):
        target='corrected' if method=='correction' else 'direct'
        w=r[(r.target==target)&(r.method==('deployed' if method=='correction' else method))].set_index('id').loc[a.index]
        a[method+'_rms']=w.rms
        a[method+'_positive']=w.valid
        if method=='fourier':
            a['narrow']=w[['primary_width','secondary_width']].min(axis=1)<=.03
            a['contrast']=w[['primary_depth','secondary_depth']].max(axis=1)
        for event in ['primary','secondary']:
            narrow=w[event+'_width'].le(.03)
            for limit in [0,.001,.01]:
                use=narrow&w[event+'_depth'].ge(limit)
                e=w.loc[use]
                detect=e[event+'_flag']
                events.append(dict(family=fam,event=event,min_depth=limit,method=method,n=len(e),scored=detect.notna().sum(),
                    unavailable=detect.isna().sum(),missed=detect.eq('missed').sum(),matched=detect.eq('matched').sum(),
                    nonpositive=(e.valid.eq(0)&detect.notna()).sum()))
    rows.append(a)
full=pd.concat(rows)
full.to_csv(out/'regression.csv.gz',compression=dict(method='gzip',mtime=0))
e=pd.DataFrame(events)
e.to_csv(out/'events.csv',index=False)
stats=[]
for name,g in [('all',full),*full.groupby('family')]:
    for cohort,h in [('all',g),('narrow',g[g.narrow])]:
        for quartile,r in [('all',h),*h.groupby('quartile')]:
            if not len(r):continue
            paired=r[r.fourier_positive.eq(1)&r.local_positive.eq(1)&r.deployed_positive.eq(1)]
            stats.append(dict(family=name,cohort=cohort,distance_quartile=quartile,total=len(r),median_distance=r.distance.median(),
              direct=r.deployed_positive.sum(),classic=r.classic_available.sum(),corrected=r.correction_positive.sum(),
              paired=len(paired),**{m+'_p95':paired[m+'_rms'].quantile(.95) for m in ['fourier','local','deployed']},
              paired_deployed_worse=(paired.deployed_rms>paired.fourier_rms).sum()))
q=pd.DataFrame(stats);q.to_csv(out/'regression-summary.csv',index=False)
print(q[q.family.eq('all')].round(6).to_string(index=False))
print(e.groupby(['min_depth','method'])[['n','scored','nonpositive','missed','unavailable']].sum())
