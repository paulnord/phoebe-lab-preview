"""Select on development data and keep prior coefficients when a gain is unsupported."""
from train13 import *
from metrics import morphology,compare_events
from regress import direct_curve
from collections import Counter
def valid(z):
    return (z.min(axis=1)>0)&np.isfinite(z).all(axis=1)
def base_flux(x,f,b):
    with np.load(BASE/model_name(f,BANDS[b])) as m:
        g,r,o=m['direct_tuning']
        c=m['direct_bias']+np.exp(-g*cdist(x['x'],m['centers'],'sqeuclidean'))@m['direct_weights']
        return direct_curve(x['prior'][:,b],reconstruct(c,int(o),bool(m['cosine'])))
def apply_model(d,b,raw,ht):
    return thermal.refine(d,b,ht,raw) if ht is not None else raw
def quality(err):
    return np.array([np.quantile(err,.95),np.sqrt(np.mean(err**2)),np.median(err)])
def events(z,sec,truth,idx):
    rows=[compare_events(truth[i],morphology(z[i],sec[i])) for i in idx]
    result={}
    for j,e in enumerate(['primary','secondary']):
        for what in ['missed','invented']:
            result[e+'_'+what]=np.array([r[e+'_flag']==what for r in rows])
        for k in ['depth','width','timing']:
            result[e+'_'+k]=np.array([r[e+'_'+k+'_abs'] if r[e+'_'+k+'_abs']!='' else np.nan for r in rows])
        result[e+'_prominent']=result[e+'_missed']&np.array([truth[i][j][0]>=.001 for i in idx])
    return result
def guard(a,c,active):
    # No extra prominent misses on the matched cohort. Allow one shallow discrepancy per event type.
    count=0;depths=[]
    for e in ['primary','secondary']:
        if c[e+'_prominent'].sum()>a[e+'_prominent'].sum():return None
        for k in ['missed','invented']:
            key=e+'_'+k
            delta=int(c[key].sum())-int(a[key].sum())
            if delta>1:return None
            count+=delta
        for k in ['width','timing']:
            delta=c[e+'_'+k]-a[e+'_'+k]
            mask=np.isfinite(delta)
            if mask.any() and np.mean(delta[mask])>1/512:return None
        key=e+'_depth'
        d=c[key].mean()/max(1e-9,a[key].mean())
        if d>1.06:return None
        depths.append(d)
    if count>1 or np.mean(depths)>1.02:return None
    return float(np.mean(depths)),count
def trim(c,o,cos):
    return c[...,:o+1] if cos else np.concatenate([c[...,:o+1],c[...,97:97+o]],axis=-1)
def run(fam):
    hot=fam in HOT;cos=fam in GROUPS[:3]
    v=load('validation',fam)
    if hot:thermal.basis(v)
    coefs=[]
    for j in range(len(TRIALS)):
        with np.load(trial(fam,j)) as z:coefs.append(z['coef'])
    choices=[];allrows=[]
    for b,band in enumerate(BANDS[1:],1):
        y=v['y'][:,b];src=BASE/heatfile(fam,b)
        oldheat=spec(src) if src.exists() else None
        base=base_flux(v,fam,b)
        old=apply_model(v,b,base,oldheat)
        mask=valid(old);idx=np.flatnonzero(mask)
        truth=[morphology(curve,sec) for curve,sec in zip(y,v['secondary'])]
        ev=events(old,v['secondary'],truth,idx)
        current=np.sqrt(np.mean((old-y)**2,axis=1))
        q0=quality(current[mask])
        areas=[v['region']==k for k in np.unique(v['region'])]
        if hot:
            active=(v['region']=='broad-hot')&(v['x'][:,13]>0)
            areas.extend([active,(v['region']=='broad-hot')&~active])
        elif cos:
            active=np.array([p['inclination']>=75 and p['primary_teff']<6500 for p in v['p']])
        else:active=v['region']=='broad-detached'
        # Compare the thermal candidates with the frozen Direct model, then evaluate the strongest
        # ones jointly with the new orbital regression. No holdout panel is accessed here.
        heatlist=[('base',None,oldheat)]
        if hot:
            variants=[]
            for i in range(3):
                h=spec(Path('candidates')/(str(i)+'-'+heatfile(fam,b)))
                for gate in [.05,.1,.2,.25,.32]:
                    ht=dict(h,gate=gate)
                    z=apply_model(v,b,base,ht)
                    err=np.sqrt(np.mean((z-y)**2,axis=1))
                    ratio=quality(err[mask&active])/quality(current[mask&active])
                    variants.append((float(.48*ratio[0]+.40*ratio[1]+.12*ratio[2]),i,gate,ht))
            heatlist.extend([(i,g,h) for loss,i,g,h in sorted(variants)[:5]])
            for gate in (.1,.25,.32):
                heatlist.append(next((i,g,h) for _,i,g,h in variants if g==gate and i==0))
        raw=[(-1,0,base)]
        for j,c in enumerate(coefs):
            for order in ([24,48] if cos else [48,96]):
                z=direct_curve(v['prior'][:,b],reconstruct(trim(c[:,b-1],order,cos),order,cos))
                raw.append((j,order,z))
        rank=[];tests=[]
        for kk,(i,gate,h) in enumerate(heatlist):
            for j,o,u in raw:
                if j==-1 and i=='base':continue
                z=apply_model(v,b,u,h)
                if not valid(z)[mask].all():continue
                err=np.sqrt(np.mean((z-y)**2,axis=1))
                ratio=quality(err[mask])/q0
                if ratio[0]>=1 or ratio[1]>=1 or ratio[2]>1.05:continue
                if any(np.quantile(err[a&mask],.95)>1.05*np.quantile(current[a&mask],.95) for a in areas):continue
                focus=quality(err[active&mask])/quality(current[active&mask])
                if focus[0]>1.08 or focus[1]>1.06:continue
                score=float(.40*ratio[0]+.33*ratio[1]+.10*ratio[2]+.09*focus[0]+.08*focus[1])
                if score>.993:continue
                rank.append((score,j,o,kk))
        shortlist=sorted(rank)[:14]
        if hot:
            shortlist+=sorted(k for k in rank if k[1]==-1)[:8]
        best=None
        for score,j,o,k in dict.fromkeys(shortlist):
            i,gate,h=heatlist[k]
            u=next(z for a,c,z in raw if a==j and o==c)
            z=apply_model(v,b,u,h)
            result=guard(ev,events(z,v['secondary'],truth,idx),active)
            if result is None:continue
            depth,delta=result
            total=score*.80+depth*.20+delta*.003
            if total>=.995:continue
            if best is None or total<best[0]: best=(total,j,o,i,gate,z)
        if best is None:best=(1.,-1,0,'base',None,old)
        loss,j,o,i,gate,z=best
        err=np.sqrt(np.mean((z-y)**2,axis=1))
        q1=quality(err[mask])
        row=dict(family=fam,band=band,kernel=j,order=o,thermal=i,gate=gate,score=loss,checked=len(shortlist),
                 n=len(y),old_n=int(mask.sum()),new_n=int(valid(z).sum()),old_p95=float(q0[0]),new_p95=float(q1[0]),old_rms=float(q0[1]),new_rms=float(q1[1]))
        choices.append(row)
        name=model_name(fam,band)
        if j>=0:
            with np.load(BASE/name) as a,np.load(trial(fam,j)) as c:
                data=dict(a)
                data.update(direct_tuning=np.array([float(c['gamma']),float(c['ridge']),float(o)]),
                    direct_bias=trim(c['bias'][b-1],o,cos),direct_weights=np.asfortranarray(trim(c['weights'][:,b-1],o,cos)),
                    direct_scale=c['scale'])
                np.savez_compressed(Path('final')/name,**data)
        if i!='base':
            out=read(Path('candidates')/(str(i)+'-'+heatfile(fam,b)))
            out.update(gate=gate)
            dump(Path('final')/heatfile(fam,b),out)
        print(band,j,i,'paired P95',round(q0[0]*100,3),round(q1[0]*100,3),'coverage',row['old_n'],row['new_n'],flush=True)
        np.savez(Path('analysis')/name,old=old,new=z)
    dump(Path('analysis')/(fam+'.json'),choices)
if __name__=='__main__':run(sys.argv[1])
