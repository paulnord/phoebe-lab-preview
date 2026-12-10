"""Fit local grazing calibrations; acceptance uses separate systems, not slider rows."""
import argparse,json,math,subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar

ROOT=Path(__file__).resolve().parents[2]
TAU=2*np.pi
def lobe(q):
    u=np.cbrt(q)
    return .49*u*u/(.6*u*u+np.log1p(u))
def geometry(p):
    r=p['radius_primary'];s=p['radius_secondary']
    if p['semidetached']:
        if p['donor']=='primary':r=lobe(1/p['mass_ratio'])
        else:s=lobe(p['mass_ratio'])
    c=np.cos(np.deg2rad(p['inclination']))
    contrast=np.expm1(26160/p['primary_teff'])/np.expm1(26160/(p['primary_teff']*p['temperature_ratio']))
    return r,s,c,contrast,r*r+contrast*s*s
def feat(p):
    r,s,_,_,_=geometry(p)
    return [math.log(r/s),3*(r+s),.8*math.log(p['mass_ratio']),1.5*math.log(p['temperature_ratio']),
            .48*math.log(p['period']),.6*math.log(p['primary_teff']/6500),.25*math.log(p['primary_mass']/1.2)]
def lens(d,r,s):
    ca=np.clip((d*d+r*r-s*s)/(2*d*r),-1,1)
    cb=np.clip((d*d+s*s-r*r)/(2*d*s),-1,1)
    rad=np.maximum((r+s-d)*(d+r-s)*(d-r+s)*(d+r+s),0)
    out=(r*r*np.arccos(ca)+s*s*np.arccos(cb)-.5*np.sqrt(rad))/np.pi
    return np.maximum(np.where(d>=r+s,0,np.where(d<=abs(r-s),min(r,s)**2,out)),0)
def mode(p):
    return 'semi_'+p['donor'] if p['semidetached'] else 'roche' if p['distortion'] else 'sphere'
def fit_anchor(rows):
    po=rows[0]['p'];x=[];y=[];X=[];Y=[]
    scales=[];amps=[]
    for k in (0,1):
        d=[];truth=[];surface=[];weight=[]
        for a in rows:
            p=a['p'];r,s,c,contrast,norm=geometry(p);ph=np.asarray(a['phases']);angle=TAU*ph
            close=np.abs((ph-k*.5+.5)%1-.5)<.075
            sep=np.hypot(np.sin(angle),c*np.cos(angle))
            loss=np.maximum(0,np.asarray(a['horizon'])-np.asarray(a['flux']))
            d.extend(sep[close]);truth.extend(loss[close]);surface.extend(np.full(close.sum(),(1 if k==0 else contrast)/norm))
            # Equalize per-curve influence without fitting numerical noise.
            weight.extend(np.full(close.sum(),1/max(.0007,loss[close].max(initial=0))))
        if max(truth)<.0003:return None
        d,y0,f,w=map(np.asarray,(d,truth,surface,weight))
        def fit(scale):
            v=lens(d,scale*r,scale*s)*f
            amp=np.clip(np.dot(v*w,y0*w)/max(1e-25,np.dot(v*w,v*w)),.2,2.)
            return np.mean(((v*amp-y0)*w)**2),amp
        opt=minimize_scalar(lambda z:fit(z)[0],method='bounded',bounds=(.82,1.15),options={'xatol':1e-7})
        scales.append(float(opt.x));amps.append(float(fit(opt.x)[1]))
    for a in rows:
        p=a['p'];r,s,c,contrast,light=geometry(p);ph=np.asarray(a['phases'])
        q=p['mass_ratio'];tide=(q*r**5+contrast*s**5/q)/light
        grid=np.linspace(-.5,.5,49)
        y0=np.interp(grid,ph,np.asarray(a['horizon']))
        y0/=np.mean(y0)
        X.extend(tide*np.column_stack([(1-c*c)**((3 if k==1 else k)/2)*np.cos(k*TAU*grid) for k in range(1,7)]))
        Y.extend(y0-1)
    h=np.linalg.lstsq(np.asarray(X),np.asarray(Y),rcond=None)[0]
    if mode(po)=='sphere': h[:]=0.0
    return dict(x=feat(po),scale=scales,amp=amps,horizon=h.tolist())
def run(args):
    data=[json.loads(l) for l in [line for path in args.native for line in path.read_text().splitlines()]]
    good=[a for a in data if 'flux' in a];anchors=defaultdict(list)
    for a in good:
        if a['split'] in ('train','refine'):anchors[a['anchor']].append(a)
    specs={}
    for anchor,group in sorted(anchors.items()):
        if len(group)<4:continue
        fitted=fit_anchor(group)
        if fitted is None:continue
        m=mode(group[0]['p'])
        spec=specs.setdefault(m,dict(anchors=[],band=[-.065,.075],maxDistance=.39,bandwidth=.13 if m in ('sphere','roche') else .10,
          bounds=dict(period=[.95,4.0],primary_mass=[.85,1.65],primary_teff=[5800,7800],
                      temperature_ratio=[.68,1.07],mass_ratio=[.39,1.23],inclination=[50,88]),
          accepted=False))
        spec['anchors'].append(fitted)
    model=dict(schema=1,passband='Johnson:V',modes=specs)
    args.model.write_text(json.dumps(model,separators=(',',':'))+'\n')
    args.report.write_text(json.dumps(dict(attempted=len(data),finite=len(good),errors=[(a['id'],a['error']) for a in data if 'error' in a]),indent=2)+'\n')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('model','report'):cli.add_argument(k,type=Path)
    cli.add_argument('native',type=Path,nargs='+')
    run(cli.parse_args())
