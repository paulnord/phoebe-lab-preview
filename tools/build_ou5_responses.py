"""Extend Ou 5's immutable inclination samples with local native response grids.

Run in the Lab's native PHOEBE 2.5.4 environment. Only the three matched
WFC files change. The original inclination blocks stay byte-for-byte intact.
"""

import argparse
import hashlib
import json
import multiprocessing
import sys
from pathlib import Path

import numpy as np

SITE = Path(__file__).resolve().parents[1] / "site"
ROOT = SITE / "experiment/ou5"
ANGLES = [round(82.1 + k, 1) for k in range(-5, 6)]
ECC_ANGLES = [77.1, 79.1, 82.1, 85.1, 87.1]
ECC_STEP = .006
STEPS = dict(period=.01, mass_ratio=.05, radius_primary=.006, radius_secondary=.010,
             primary_mass=.08, primary_teff=4000, temperature_ratio=.008,
             hot_efficiency=.15, hot_loghefrac=.20)


def native(job):
    tag, changes = job
    import model
    data = json.loads((SITE / f"examples/ou5-int-wfc-{tag}.json").read_text())
    p = model.parameters({**data["starting_parameters"], **changes})
    model._check_native_passband(data, p)
    _, flux = model._ou5().native_flux(
        model._hot_primary_flux, p, "preview", np.arange(512) / 512 - .5, 600
    )
    return flux / np.median(flux)


def plan(index, band):
    preset = index["presets"][band]
    # Keep all existing cross-filter samples at their original indices.
    start = sum(len(s["angles"]) for s in index["presets"].values())
    jobs = []

    def block(angles, **controls):
        first = start + len(jobs)
        jobs.extend((band[-1], dict(inclination=angle, **controls)) for angle in angles)
        return first

    center = block(ANGLES)
    slots = {a: preset["offset"] + i for i, a in enumerate(preset["angles"])}
    for k in range(-50, 51, 2):
        angle = round(82.1 + k / 10, 1)
        if angle not in slots:
            slots[angle] = center + ANGLES.index(angle) if angle in ANGLES else block([angle])
    # The original 82.1 degree row used the 6,000-triangle saved solution.
    # Use the live mesh throughout the interpolation track, including its center.
    slots[82.1] = center + ANGLES.index(82.1)
    local = dict(angles=sorted(slots), rows=[slots[a] for a in sorted(slots)],
                 anchors=ANGLES, center=center, controls={})
    for key, step in STEPS.items():
        value = preset["fixed"][key]
        low, high = value - step, value + step
        if key == "hot_efficiency":
            high = min(1., high)
        local["controls"][key] = dict(low=low, high=high, minus=block(ANGLES, **{key: low}),
                                     plus=block(ANGLES, **{key: high}))
    local["eccentric"] = dict(angles=ECC_ANGLES, step=ECC_STEP,
                               center=[center + ANGLES.index(a) for a in ECC_ANGLES],
                               sin=block(ECC_ANGLES, eccentricity=ECC_STEP, omega=90),
                               cos=block(ECC_ANGLES, eccentricity=ECC_STEP, omega=0),
                               negative_sin=block(ECC_ANGLES, eccentricity=ECC_STEP, omega=270),
                               negative_cos=block(ECC_ANGLES, eccentricity=ECC_STEP, omega=180))
    return local, jobs


def package(index, band, evaluate):
    file = index["bands"][band]
    path = ROOT / file["name"]
    local, jobs = plan(index, band)
    original = path.read_bytes()[:local["center"] * 512 * 4]
    digest = hashlib.sha256(original).hexdigest()
    if digest != file.get("inclination_sha256", file["sha256"]):
        raise ValueError(f"{band} inclination grid changed")
    y = np.asarray(list(evaluate(jobs)))
    if y.shape != (len(jobs), 512) or not np.all(np.isfinite(y) & (y > 0)):
        raise ValueError(f"Invalid PHOEBE samples for {band}")
    stored = y.astype("<f4")
    raw = original + stored.tobytes()
    file.update(local=local, count=local["center"] + len(jobs), inclination_sha256=digest,
                sha256=hashlib.sha256(raw).hexdigest(),
                max_relative_storage_error=max(file["max_relative_storage_error"],
                                               float(np.max(abs(stored / y - 1)))))
    path.write_bytes(raw)
    (ROOT / "manifest.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")


def initialize():
    sys.path.insert(0, str(SITE / "engine"))
    from native_planck import install_low_temperature_planck
    install_low_temperature_planck()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    index = json.loads((ROOT / "manifest.json").read_text())
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=initialize) as pool:
        for band in index["presets"]:
            package(index, band, lambda jobs: pool.imap(native, jobs))
