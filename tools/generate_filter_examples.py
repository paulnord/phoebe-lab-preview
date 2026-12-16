"""Regenerate the filter comparison using the Dev 0.2 native passband tables."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path

os.environ.update(PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE", PHOEBE_ENABLE_MPI="FALSE",
                  PHOEBE_MULTIPROC_NPROCS="0", PHOEBE_ENABLE_PLOTTING="FALSE")
import numpy as np
import phoebe
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "site/examples/filter-comparison.json"


def generate(rebuild=False):
    if phoebe.__version__ != "2.5.4":
        raise RuntimeError("Use PHOEBE 2.5.4 to regenerate the filter comparison.")
    spec = importlib.util.spec_from_file_location("engine", ROOT / "site/engine/model.py")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    # Every sample uses the same binary and phase grid, including both conjunctions.
    # Keep Kepler instantaneous too, so the only variable is the filter response.
    truth = engine.parameters({"inclination": 87.5, "temperature_ratio": .65})
    phases = np.linspace(-.5, .5, 256, endpoint=False)
    triangles = 1500
    curves = {}
    if OUTPUT.exists() and not rebuild:
        prior = json.loads(OUTPUT.read_bytes())
        assert prior["truth"] == truth and prior["phase"] == phases.tolist()
        assert prior["ntriangles"] == triangles and prior["phoebe"] == phoebe.__version__
        curves.update(prior["curves"])
    for band in engine.MODEL_BANDS:
        if band in curves:
            continue
        grid, flux = engine._raw_model(dict(truth, model_passband=band), "refined",
                                       phases=phases, ntriangles=triangles)
        assert np.array_equal(grid, phases) and np.all(np.isfinite(flux)) and min(flux) > 0
        table = Path(phoebe.list_installed_passbands(full_dict=True)[band]["fname"])
        header = fits.getheader(table)
        assert f'{header["PBSET"]}:{header["PBNAME"]}' == band
        with table.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        curves[band] = dict(wavelength_nm=round(header["EFFWL"] * 1e9),
                            table_sha256=sha, flux=flux.round(9).tolist())
        print(f"{band}  {curves[band]['wavelength_nm']} nm  "
              f"primary {1-flux[len(grid)//2]:.2%}  secondary {1-flux[0]:.2%}", flush=True)
    output = dict(phoebe=phoebe.__version__, ntriangles=triangles, truth=truth,
                  phase=phases.tolist(), curves=curves)
    OUTPUT.write_text(json.dumps(output, allow_nan=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Recalculate verified examples too.")
    generate(parser.parse_args().all)
