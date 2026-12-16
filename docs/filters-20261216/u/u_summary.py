"""Reproduce the paired Johnson U representation check. Do not read a sealed test draw."""
import os,pandas as pd,numpy as np
from pathlib import Path
out=Path(os.environ['A'])/'u'
groups=['contact','semi_primary','semi_secondary','detached','blackbody','tmap_sdO']
t=pd.concat([pd.read_csv(out/(g+'.csv.gz')) for g in groups],ignore_index=True)
assert t.id.nunique()==2000 and len(t)==16000
t["narrow"]=t[["primary_width","secondary_width"]].min(axis=1)<=.03
summary=[]
def metric(f):
    a=[]
    for ev in ['primary','secondary']:
        q=f[[ev+'_'+k for k in ['flag','width','depth','width_abs','depth_abs','timing_abs']]].copy()
        q.columns=['flag','width','depth','width_abs','depth_abs','timing_abs']
        a.append(q)
    return pd.concat(a)
for fam in ['all']+groups:
    for sel in ['all','narrow']:
        use=t[(t.family==fam) if fam!='all' else t.family.notna()]
        if sel=='narrow':use=use[use.narrow]
        for (target,method),f in use.groupby(['target','method']):
            q=metric(f)
            e=q[q.width<=.03] if sel=='narrow' else q
            v=e[e.flag.notna()]
            genuine=v[v.width.notna()]
            summary.append(dict(family=fam,population=sel,target=target,method=method,missed_1pct=int(((genuine.flag=='missed') & (genuine.depth>=.01)).sum()),missed_01pct=int(((genuine.flag=='missed')&(genuine.depth>=.001)).sum()),total=len(f),positive=int(f.valid.sum()),
                scored=int(f.rms.notna().sum()),median_rms=f.rms.median() if f.rms.notna().any() else None,p95_rms=f.rms.quantile(.95),peak_abs=f.maximum.max(),
                events=len(genuine),missed=(genuine.flag=='missed').sum(),false_on_curves=(q.flag=='invented').sum(),
                depth_mae=genuine.depth_abs.mean(),p95_abs_depth=genuine.depth_abs.quantile(.95),
                width_mae=genuine.width_abs.mean(),timing_mae=genuine.timing_abs.mean(),
                depth_error_ge_10pct=((genuine.depth>=.01)&(genuine.depth_abs>=.1*genuine.depth)).sum(),
                depth_ge_1pct=(genuine.depth>=.01).sum()))
s=pd.DataFrame(summary)
s.to_csv(out/"summary.csv",index=False)
print(s[(s.family=='all')&((s.target=='direct')|(s.population=='narrow'))][['population','target','method','positive','total','median_rms','p95_rms','events','missed','false_on_curves','depth_mae','missed_1pct','missed_01pct','depth_ge_1pct']].to_string(index=False))
print(s[(s.family!='all')&(s.population=='narrow')&(s.target=='direct')&(s.method=='fourier')][['family','total','events','missed','false_on_curves','depth_mae']].to_string(index=False))
