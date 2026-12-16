"""Report availability, matched comparisons and prespecified checks using locked predictions."""
import pandas as pd
import numpy as np
from common import *
ROOT=Path('scores')
events=['primary','secondary']
def rootmean(a):return float(np.mean(np.square(a))**.5)
def count(a):return int(a.sum())
def side(a,b=None):
    if b is None:b=a
    valid=a.returned.eq(1)&b.returned.eq(1)
    g=a.loc[valid]
    out=dict(total=len(a),systems=a.index.get_level_values(0).nunique(),returned=count(a.returned),
        coverage=float(a.returned.mean()),lost=count(b.returned>a.returned),scored=len(g),
        median=float(g.rms.median()) if len(g) else None,p95=float(g.rms.quantile(.95)) if len(g) else None,
        pooled=rootmean(g.rms) if len(g) else None)
    for event in events:
        k=event+'_flag'
        both=g[k].eq('matched')&b.loc[valid,k].eq('matched')
        out.update({event+'_'+name:count(g[k].eq(flag)) for name,flag in [('missed','missed'),('false','invented'),('matched','matched'),('absent','absent')]})
        out[event+'_joint']=count(both)
        for q in ['depth','timing','width']:
            x=g.loc[:] if q=='depth' else g.loc[both]
            t=x[event+'_'+q+'_abs'].astype(float)
            out[event+'_'+q+'_mae']=float(t.mean()) if len(t) else None
            out[event+'_'+q+'_p95']=float(t.quantile(.95)) if len(t) else None
    return out
def separate(frame):
    vals={k:d.set_index(['id','band']).sort_index() for k,d in frame.groupby('method')}
    assert all(a.index.is_unique and a.index.equals(next(iter(vals.values())).index) for a in vals.values())
    return vals
def compare(a,b):
    return side(a,b),side(b,a)
def family_guard(v):
    data=separate(v)
    a,b=compare(data['direct'],data['candidate'])
    checks=dict(independent=a['systems']>=20,coverage=b['lost']==0,pooled=b['pooled']<a['pooled'],tail=b['p95']<=1.05*a['p95'])
    for e in events:
        for var in ['width','timing']:
            key=e+'_'+var+'_mae'
            checks[key]=b[key] is not None and b[key]<=a[key]+1/512
    return dict(include=all(checks.values()),failed=', '.join(k for k,v in checks.items() if not v),
         **{'direct_'+k:v for k,v in a.items()},**{'candidate_'+k:v for k,v in b.items()})
def gate(a,b,is_direct):
    checks={'sample':a['scored']>=20,'coverage':a['coverage']>=.95 if is_direct else a['lost']==0,
            'pooled':a['scored']>0 and a['pooled']<b['pooled'],'p95':a['scored']>0 and a['p95']<=1.05*b['p95']}
    return ', '.join(k for k,v in checks.items() if not v)
def bootstrap(a,b,rng):
    mask=a.returned.eq(1)&b.returned.eq(1)
    x=a.loc[mask,['neighborhood','rms']].copy()
    x['count']=1
    x['a']=x.rms**2
    x['b']=b.loc[mask,'rms']**2
    z=x.groupby('neighborhood')[['count','a','b']].sum().to_numpy()
    out={'pairs':len(x),'neighborhoods':len(z)}
    if len(z)<2:return out
    vals=[]
    for _ in range(50):
        block=z[rng.integers(0,len(z),size=(100,len(z)))].sum(axis=1)
        vals.extend(np.sqrt(block[:,2]/block[:,0])-np.sqrt(block[:,1]/block[:,0]))
    low,high=np.quantile(vals,[.025,.975])
    return dict(**out,delta=rootmean(x.b**.5)-rootmean(x.a**.5),lo=low,hi=high)
def sections(df,split):
    yield split,'all',df
    for name,sub in df.groupby('family'):yield split,name,sub
    for (region,name),sub in df.groupby(['region','family']):yield split,region+'/'+name,sub
    if split=='blind':
        for pool,sub in df.groupby('pool'):
            yield pool,'all',sub
            for (region,name),v in sub.groupby(['region','family']):yield pool,region+'/'+name,v
    yield split,'irradiated',df[(df.region=='broad-hot')&df.heated.eq(1)]
def main():
    for f,h in read('freeze.json')['files'].items():assert digest(f)==h,f
    data={s:pd.read_csv('results/'+s+'-curves.csv.gz') for s in ['validation','blind']}
    families={fam:family_guard(d) for fam,d in data['blind'].groupby('family')}
    write_csv(ROOT/'family-checks.csv',[dict(family=fam,**row) for fam,row in families.items()])
    rows=[];checks=[];boot=[];flags={};rng=np.random.default_rng(20261216)
    for split,df in data.items():
        for section,area,g in sections(df,split):
            for band,frame in [('all',g),*g.groupby('band')]:
                if not len(frame):continue
                keys=dict(section=section,area=area,band=band)
                d=separate(frame)
                d['release_direct']=pd.concat([d['candidate' if row['include'] else 'direct'].loc[d['direct'].family.eq(fam)] for fam,row in families.items()]).sort_index()
                assert d['release_direct'].index.equals(d['direct'].index)
                for method,q in d.items():
                    rows.append(dict(**keys,method=method,compared_with='available',**side(q)))
                for first,second in [('direct','corrected'),('direct','candidate'),('release_direct','corrected'),('prior','release_direct'),('classic','corrected')]:
                    a,b=compare(d[first],d[second])
                    for method,ref,val in [(first,second,a),(second,first,b)]:
                        rows.append(dict(**keys,method=method,compared_with=ref,**val))
                    if area=='all' and first in ['direct','release_direct']:
                        boot.append(dict(**keys,first=first,second=second,**bootstrap(d[first],d[second],rng)))
                    if area in GROUPS and band!='all' and first in ['classic','prior']:
                        why=gate(b,a,first=='prior')
                        checks.append(dict(**keys,method=second,reference=first,failed=why,
                            ref_pooled=a['pooled'],ref_p95=a['p95'],**b))
                        flags.setdefault(band,{}).setdefault(area,{}).setdefault(second,{})[split]=why
        print(split,'complete')
    write_csv(ROOT/'scores.csv',rows)
    write_csv(ROOT/'comparison-bootstrap.csv',boot)
    write_csv(ROOT/'method-checks.csv',checks)
    for band,modes in flags.items():
        for fam,models in modes.items():
            for checks in models.values():assert set(checks)==set(data)
            print(band,fam,*[name for name,checks in models.items() if not any(checks.values())])
    dump(ROOT/'numeric.json',flags)
if __name__=='__main__':main()
