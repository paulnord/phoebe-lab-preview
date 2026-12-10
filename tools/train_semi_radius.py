"""Generate and test Johnson V radius interpolants against native PHOEBE 2.5.4.

Run python tools/train_semi_radius.py CACHE_DIR [--workers N] in the PHOEBE
environment with the native Johnson V atmosphere table installed.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site" / "engine"))
import model
from native_planck import capture_critical_volume_roundoff, install_low_temperature_planck


def profile(i, t, q, period, teff=7750., heated=True, donor="secondary"):
    return dict(inclination=i, temperature_ratio=t, mass_ratio=q, period=period,
                primary_teff=teff, primary_mass=1.2, irradiation=heated, donor=donor)


PROFILES = {
    "SZ Her Lab example": profile(87.566, 4881 / 7262, .4715, .8180837, 6300., False),
    "Low mass ratio": profile(85., .75, .20, 1., 7000.),
    "Primary donor": profile(84.5, .84, 1.5, 1.8, 6300., False, "primary"),
}
PHASES = np.linspace(-.5, .5, 257)
RMS_LIMIT, PEAK_LIMIT = .005, .020   # Fraction of median-normalized flux.


def sample(job):
    dest, fixed, radius = job
    if not dest.exists():
        install_low_temperature_planck()
        key = "radius_primary" if fixed["donor"] == "secondary" else "radius_secondary"
        p = model.parameters({**fixed, "semidetached": True, key: radius})
        with capture_critical_volume_roundoff():
            _, flux = model._raw_model(p, "refined", phases=PHASES, ntriangles=1500)
        if len(flux) != len(PHASES) or not np.isfinite(flux).all():
            raise ValueError(f"Invalid native flux for {fixed} at {radius}")
        temporary = dest.with_suffix(".tmp")
        temporary.write_text(json.dumps(np.round(flux, 7).tolist(), allow_nan=False))
        temporary.replace(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--profiles", type=Path, help="JSON mapping of names to fixed physical parameters")
    parser.add_argument("--output", type=Path, default=ROOT / "site/experiment/semi-radius.json")
    args = parser.parse_args()
    profiles = json.loads(args.profiles.read_text()) if args.profiles else PROFILES
    args.cache.mkdir(parents=True, exist_ok=True)
    tables = model.phoebe.list_installed_passbands(full_dict=True)
    fingerprints = {band: hashlib.sha256(Path(tables[band]["fname"]).read_bytes()).hexdigest()
                    for band in ("Johnson:V", "Bolometric:900-40000")}
    calibration = dict(native=model.phoebe.__version__, tables=fingerprints,
                       profiles=profiles, phases=len(PHASES), triangles=1500)
    manifest = args.cache / "calibration.json"
    if manifest.exists() and json.loads(manifest.read_text()) != calibration:
        raise ValueError("Use a fresh cache directory for these profiles or atmosphere tables.")
    manifest.write_text(json.dumps(calibration, indent=2))
    output, jobs = [], []
    for name, fixed in profiles.items():
        lobe = model.free_lobe_radius(fixed["mass_ratio"], fixed["donor"])
        end = round(min(.50, .99 * lobe), 8)
        radii = [round(.24 + i * .01, 8) for i in range(27) if .24 + i * .01 < end - .004] + [end]
        checks = [round(a + (.39 if i % 2 == 0 else .62) * (b - a), 9)
                  for i, (a, b) in enumerate(zip(radii, radii[1:]))]
        files = [args.cache / f"{name}-{r:.9f}.json" for r in radii + checks]
        jobs.extend(zip(files, [fixed] * len(files), radii + checks))
        output.append((name, fixed, radii, checks, files))
    with ProcessPoolExecutor(args.workers) as workers:
        list(workers.map(sample, jobs))
    tracks = []
    for name, fixed, radii, checks, files in output:
        curves = np.array([json.loads(f.read_text()) for f in files])
        nodes = curves[:len(radii)]
        errors = []
        for i, (r, native) in enumerate(zip(checks, curves[len(radii):])):
            w = (r - radii[i]) / (radii[i + 1] - radii[i])
            delta = (1 - w) * nodes[i] + w * nodes[i + 1] - native
            errors.append([float(np.mean(delta ** 2) ** .5), float(np.max(np.abs(delta)))])
        tracks.append(dict(name=name, fixed=fixed, radii=radii, curves=nodes.tolist(),
                           checks=checks, errors=np.round(errors, 8).tolist()))
        print(name, len(checks), "max held-out RMS and peak", np.max(errors, axis=0), flush=True)
    spec = dict(passband="Johnson:V", phases=len(PHASES), native=model.phoebe.__version__, tables=fingerprints,
                triangles=1500, rmsLimit=RMS_LIMIT, peakLimit=PEAK_LIMIT, tracks=tracks)
    args.output.write_text(json.dumps(spec, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
