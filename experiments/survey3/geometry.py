"""Orbital disc and heating terms for the band and direct Gaussian regressions."""
from functools import lru_cache
from common import *


@lru_cache(maxsize=1)
def brightness():
    with np.load(INPUTS/"brightness.npz", allow_pickle=False) as z:
        assert z["passbands"].tolist() == bands()
        return z["log_t"], z["log_i"]


def mean_anomaly(nu, e):
    a = 2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2))
    return a-e*np.sin(a)


def secondary_phase(p):
    e, w = p["eccentricity"], np.deg2rad(p["omega"])
    return ((mean_anomaly(1.5*np.pi-w,e)-mean_anomaly(.5*np.pi-w,e))/(2*np.pi))%1


def disc_area(d, r, s):
    """Overlap of two projected circles in units of pi a^2."""
    out = np.zeros_like(d)
    out[d<=abs(r-s)] = min(r,s)**2
    part = (abs(r-s)<d)&(d<r+s)
    z = d[part]
    first = np.clip((z*z+r*r-s*s)/(2*z*r),-1,1)
    second = np.clip((z*z+s*s-r*r)/(2*z*s),-1,1)
    triangle = np.sqrt(np.maximum(0,(-z+r+s)*(z+r-s)*(z-r+s)*(z+r+s)))
    out[part] = (r*r*np.arccos(first)+s*s*np.arccos(second)-.5*triangle)/np.pi
    return out


def blocked(d, r, s, temperature):
    # Equal-area annuli reproduce the Classic ordinary-model linear limb profile.
    n = 12
    u = np.clip(.64-.15*np.log(temperature/6000),.22,.80)
    intensity = 1-u+u*np.sqrt(1-(np.arange(n)+.5)/n)
    edges = r*np.sqrt((np.arange(n)+1)/n)
    steps = intensity-np.r_[intensity[1:],0]
    return sum(a*disc_area(d,edge,s) for edge,a in zip(edges,steps)) / (intensity.mean()*r*r)


def lobe(q):
    a = np.cbrt(q)
    return .49*a*a/(.6*a*a+np.log1p(a))


def describe(p):
    """Evaluate the full orbit from model controls alone, using the supplied constrained radii."""
    t1 = p["primary_teff"]
    t2 = t1*p["temperature_ratio"]
    r, s = p["radius_primary"],p["radius_secondary"]
    q, e = p["mass_ratio"],p["eccentricity"]
    w, inc = np.deg2rad([p["omega"],p["inclination"]])
    si, ci = np.sin(inc),np.cos(inc)
    mean = mean_anomaly(np.pi/2-w,e) + 2*np.pi*GRID
    a = mean.copy()
    for _ in range(8):
        a -= (a-e*np.sin(a)-mean)/(1-e*np.cos(a))
    x, y = np.cos(a)-e, np.sqrt(1-e*e)*np.sin(a)
    across = x*np.sin(w)+y*np.cos(w)
    along = x*np.cos(w)-y*np.sin(w)
    distance = 1-e*np.cos(a)
    sky = np.hypot(along,across*ci)
    lost1 = np.where(across>=0,blocked(sky,r,s,t1),0)
    lost2 = np.where(across<0,blocked(sky,s,r,t2),0)
    # Uniform day/night hemispheres supply a deterministic continuum prior.
    lit2 = (1-si*across/distance)*.5
    lit1 = 1-lit2
    reflect2 = p.get("hot_efficiency",.5) if p["irradiation"] else 0.
    reflect1 = .5 if p["irradiation"] else 0.
    day1 = .25*np.log(t1**4 + .5*reflect1*t2**4*(s/distance)**2)
    day2 = .25*np.log(t2**4 + .5*reflect2*t1**4*(r/distance)**2)
    tidal_phase = (across**2-along**2)/distance**2
    tide = 1.33*float(p["distortion"] or p["contact"] or p["semidetached"])*si**2/distance**3
    baseline = []
    log_t, grid_i = brightness()
    intensity = grid_i[int(family(p) in ("blackbody","tmap_sdO"))]
    for table in intensity:
        first, second = np.interp(np.log([t1,t2]), log_t, table)
        weight = np.exp(second-first)*(s/r)**2
        front = 1+lit1*np.expm1(np.interp(day1,log_t,table)-first)
        back = 1+lit2*np.expm1(np.interp(day2,log_t,table)-second)
        curve = front*(1-lost1)*(1-tide*q*r**3*tidal_phase)
        curve += weight*back*(1-lost2)*(1-tide/q*s**3*tidal_phase)
        baseline.append(curve/np.median(curve))
    axis = 4.20828*np.cbrt(p["primary_mass"]*(1+q)*p["period"]**2)
    logg = 4.438+np.log10(p["primary_mass"]/(axis*r)**2)
    impact = ci*(1-e*e)/((r+s)*(1+abs(e*np.sin(w))))
    contrast = np.diff(np.interp(np.log([t1,t2]),log_t,intensity[0]))[0]
    heat = np.log1p(reflect2*(t1/t2)**4*r*r)
    coords = [1.5*min(impact,2), .9*ci, 2.5*(r+s), .65*np.log(r/s),
              .55*contrast, .45*np.log(q), .7*r/lobe(1/q)/(1-e), .7*s/lobe(q)/(1-e),
              .5*np.log(t1/6300), .22*(logg-4), 1.6*e*np.cos(w), 1.6*e*np.sin(w),
              .4*float(p["distortion"]), .4*float(p["irradiation"]), .55*heat,
              .65*p["fillout_factor"] if p["contact"] else 0.,
              .15*p.get("hot_loghefrac",0.) if p.get("hot_atmosphere")=="tmap_sdO" else 0.]
    return np.array(coords),np.stack(baseline)


def reconstruct(coef, harmonics, cosine):
    n = len(GRID)
    spec = np.zeros((len(coef), n//2+1),dtype=complex)
    spec[:,:harmonics+1] = coef[:,:harmonics+1]
    if not cosine:
        imag_start = (coef.shape[1]+1)//2
        spec[:,1:harmonics+1] += 1j*coef[:,imag_start:imag_start+harmonics]
    return np.fft.irfft(spec,n=n)*n


MAX_ORDER = 96


def encode(curves):
    # Complete 512-point uniform-grid Fourier least squares, origin at first stored sample.
    spec = np.fft.rfft(curves,axis=-1)[:,:MAX_ORDER+1]/len(GRID)
    return np.column_stack((spec.real,spec[:,1:].imag))
