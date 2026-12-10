"""Independent synthetic semi-detached validation after the catalog sample was thin."""
import json,math,sys
from pathlib import Path
from scipy.stats import qmc
from design import lobe
output=Path(sys.argv[1]);output.mkdir(exist_ok=True,parents=True)
rows=[]
for i,z in enumerate(qmc.Sobol(7,scramble=True,seed=60772).random_base2(5)):
 q=.40+.56*z[0];f=.17+.68*z[1]; t=5400+2200*z[2]; tt=3900+2400*z[3]
 inclination=47+39*z[4];period=.42*(8/.42)**z[5];mass=.92+.72*z[6]
 p=dict(inclination=inclination,radius_primary=f*lobe(1/q),radius_secondary=lobe(q),
   temperature_ratio=tt/t,mass_ratio=q,eccentricity=0,omega=90,period=period,epoch=0,
   distortion=True,irradiation=False,contact=False,semidetached=True,donor='secondary',
   fillout_factor=.2,primary_mass=mass,primary_teff=t,shape=f)
 rows.append(dict(id=f'semi_secondary:test:synthetic-{i:02}',mode='semi_secondary',
                  split='test',p=p,kic=f'synthetic-{i:02}'))
(output/'design.json').write_text(json.dumps(rows))
