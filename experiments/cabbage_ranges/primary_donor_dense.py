"""Independent 513-phase native checks for the primary-donor preview."""
import argparse,json,numpy as np
from simulate import native,install
from primary_donor import select
arg=argparse.ArgumentParser()
arg.add_argument("--warm",action="store_true")
warm=arg.parse_args().warm
anchor,_=select(warm)
install()
out=[]
for k,v in ([(None,None),('inclination',86),('primary_teff',8970),('primary_teff',7075)] if warm else [(None,None),('inclination',85),('radius_secondary',.237)]):
 p=native.ENGINE.DEFAULTS|anchor|dict(semidetached=True,donor='primary')
 if k:p[k]=v
 x,y=native.ENGINE._raw_model(p,'preview',phases=np.linspace(-.5,.5,513),ntriangles=1800)
 out.append(dict(p=p,flux=y.tolist()))
print(json.dumps(out))
