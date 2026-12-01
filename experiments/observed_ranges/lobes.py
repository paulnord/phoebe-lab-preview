"""Tabulate native volume-equivalent Roche radii for circular, aligned binaries."""
import json, sys
from pathlib import Path
import numpy as np
from phoebe.distortions.roche import roche_misaligned_critical_requiv
p=Path(sys.argv[1]);qs=np.linspace(.14,1.50,193)
spin=np.array([0.,0.,1.])
radii=[[float(q),*[float(roche_misaligned_critical_requiv(t,1.,1.,spin)) for t in (float(q),1/float(q))]] for q in qs]
p.write_text(json.dumps(radii,separators=(',',':'))+'\n')
