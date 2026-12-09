"""Generate independent, wider-radius Johnson V benchmarks for both donor orientations."""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site" / "engine"))
import model
from native_planck import capture_critical_volume_roundoff, install_low_temperature_planck


def sample(job):
    dest, p = job
    if dest.exists():
        return
    install_low_temperature_planck()
    try:
        with capture_critical_volume_roundoff():
            _, flux = model._raw_model(model.parameters(p), "refined", phases=np.linspace(-.5, .5, 257))
        result = dict(flux=np.round(flux, 7).tolist())
    except ValueError as error:
        result = dict(error=str(error))
    dest.write_text(json.dumps(dict(p=p, **result), allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    jobs = []
    for donor in ("primary", "secondary"):
        for cohort, seed in (("development", 12973), ("holdout", 30127)):
            design = qmc.LatinHypercube(8, seed=seed + (donor == "primary")).random(32)
            for i, (inc, qm, tr, teff, mass, period, r, irr) in enumerate(design):
                q = .18 + 1.22 * qm if donor == "secondary" else .55 + .95 * qm
                key, low = ("radius_primary", .32) if donor == "secondary" else ("radius_secondary", .29)
                high = min(.5, .985 * model.free_lobe_radius(q, donor))
                params = dict(model.DEFAULTS, semidetached=True, donor=donor, mass_ratio=q,
                              temperature_ratio=.60 + tr * .40, primary_teff=5500 + teff * 3000,
                              primary_mass=.9 + mass * .7, period=.6 + period * 1.8,
                              inclination=68 + inc * 22, irradiation=bool(irr > .5))
                params[key] = low + (high - low) * r
                jobs.append((args.cache / f"{donor}-{cohort}-{i:02d}.json", params))
    with ProcessPoolExecutor(args.workers) as workers:
        list(workers.map(sample, jobs))


if __name__ == "__main__":
    main()
