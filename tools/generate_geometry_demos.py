"""Generate the simulated contact and semi-detached Geometry demos with PHOEBE 2.5.4."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import os

os.environ.update(PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE", PHOEBE_ENABLE_MPI="FALSE")
import numpy as np
import phoebe

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("demo-semi-primary", "Semi-detached · primary fills", "The primary fills its Roche lobe; the secondary stays inside its own.",
     {"semidetached": True, "donor": "primary"}),
    ("demo-semi-secondary", "Semi-detached · secondary fills", "The secondary fills its Roche lobe; the primary stays inside its own.",
     {"semidetached": True, "donor": "secondary"}),
    ("demo-contact", "Contact · shared envelope", "Both stars share one envelope. Change fill-out to change the size of the common envelope.",
     {"contact": True}),
    ("demo-contact-unequal", "Contact · unequal masses", "Compare with Shared envelope: the inclination and fill-out are the same, but the secondary is half the primary's mass.",
     {"contact": True, "mass_ratio": .5}),
)


def generate(johnson_v, bolometric, case=None):
    if phoebe.__version__ != "2.5.4":
        raise RuntimeError("Use PHOEBE 2.5.4 to reproduce these datasets.")
    bands = {"Johnson:V": johnson_v, "Bolometric:900-40000": bolometric}
    for file in bands.values():
        phoebe.install_passband(str(file))
    hashes = {}
    for band, file in bands.items():
        with file.open("rb") as stream:
            hashes[band] = hashlib.file_digest(stream, "sha256").hexdigest()
    spec = importlib.util.spec_from_file_location("demo_engine", ROOT / "site/engine/model.py")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    phases = np.linspace(-.5, .5, 129)
    sigma = .002
    for seed, (slug, name, explanation, geometry) in enumerate(CASES, 9331):
        if case is not None and case != slug:
            continue
        # Match the tested Roche geometry parameters. The true inclination differs
        # slightly from the starting model so an inclination fit has work to do.
        start = engine.parameters({**engine.DEFAULTS, **geometry, "radius_primary": .22,
                                   "radius_secondary": .19, "temperature_ratio": .9})
        truth = {**start, "inclination": 87.5}
        grid, flux = engine._raw_model(truth, "refined", phases=phases, ntriangles=1500)
        modeled_grid, modeled_flux = engine._raw_model(start, "preview", phases=phases)
        mesh = engine.surface_mesh({"parameters": start, "triangles": 500})
        assert mesh["geometry"] == ("contact" if start["contact"] else "semi")
        assert start["contact"] or mesh["donor"] == start["donor"]
        assert np.array_equal(grid, phases) and np.array_equal(modeled_grid, phases)
        assert np.isfinite(modeled_flux).all() and np.ptp(modeled_flux) > .05
        observed = flux + np.random.default_rng(seed).normal(0, sigma, len(grid))
        assert np.isfinite(observed).all() and (observed > 0).all()
        data = dict(name=name, synthetic=True, x_kind="phase", y_kind="flux",
                    description="Simulated Johnson V photometry. " + explanation,
                    comments="Generated at 87.5° inclination; the model starts at 84.5°. "
                             "Try fitting inclination or use View stars & orbit to inspect the shape.",
                    x=grid.tolist(), y=observed.round(9).tolist(), sigma=[sigma]*len(grid),
                    starting_parameters=start, native_passband="Johnson:V",
                    provenance=dict(phoebe=phoebe.__version__, truth=truth, table_sha256=hashes,
                                    seed=seed, ntriangles=1500))
        (ROOT / "site/examples" / (slug + ".json")).write_text(
            json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
        print(f"{slug}: {len(grid)} native samples, sky mesh={mesh['geometry']}, "
              f"simulated depth={np.ptp(flux):.4f}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("johnson_v", type=Path)
    parser.add_argument("bolometric", type=Path)
    parser.add_argument("--case", choices=[row[0] for row in CASES])
    args = parser.parse_args()
    generate(args.johnson_v, args.bolometric, args.case)
