"""Tabulate Planck surface brightness through the actual energy-weighted passbands."""
import argparse
from common import *


def build(tables):
    from astropy.io import fits
    names = bands()
    extra = read(BATCH/"provenance/table-manifest.json")
    v_hash = {"ordinary":"bd8fd19ad8cf1ec4d3f0125e4b35941af2b4f077f88e810c4824dffcf35d3cc4",
              "hot":"90df54d131cd770628a6d06d7ec9c2c9206bd2b41449820f0d713610bdf0f469"}
    t = np.linspace(np.log(1000.),np.log(300000.),601)
    lookup = np.empty((2,len(names),len(t)))
    for j, regime in enumerate(("ordinary","hot")):
        for i, band in enumerate(names):
            fn = "johnson_v.fits" if i == 0 else extra[band]["file"]
            path = tables / ("pb-"+regime) / fn
            assert digest(path) == (v_hash[regime] if i == 0 else extra[band]["sha256"])
            curve = fits.getdata(path,"PTFTABLE")
            wl, throughput = curve["wl"],curve["fl"]
            brightness = wl**-5 / np.expm1(0.01438776877 / (np.exp(t)[:,None] * wl))
            lookup[j,i] = np.log(np.trapezoid(brightness * throughput,wl,axis=1))
    np.savez_compressed(INPUTS/"brightness.npz",log_t=t,log_i=lookup,passbands=names)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("tables",type=Path)
    build(parser.parse_args().tables)
