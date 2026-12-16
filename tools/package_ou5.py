"""Package the checked WFC-only Ou 5 curves from an unpacked three-band Cabbage run."""

import csv, hashlib, json, shutil, sys
from pathlib import Path
import numpy as np

site = Path(__file__).resolve().parents[1] / "site"
source = Path(sys.argv[1])
assets = site / "engine" / "ou5"
assets.mkdir(exist_ok=True)
examples = site / "examples"
manifest = json.loads((source / "inputs/manifest.json").read_text())
atlas_path = examples / "hot-atlas.json"
atlas = json.loads(atlas_path.read_text())
entries = [
    item for item in atlas["examples"] if not item["path"].startswith("examples/ou5-int-wfc-")
]
first = next(j for j, item in enumerate(entries) if item["id"] == "ou5")
records = {}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


for j, band in enumerate("gri"):
    data = manifest["passbands"][band]
    pb = "INTWFC:" + band
    cat = examples / data["source"]
    assert digest(cat) == data["sha256"]
    mixed = json.loads(cat.read_text())
    run = source / "results" / band
    settings = json.loads((run / "native_settings.json").read_text())
    summary = json.loads((run / f"{band}_summary.json").read_text())
    assert settings["band"] == pb and settings["phoebe"] == "2.5.4"
    table = assets / f"int_wfc_{band}.fits"
    shutil.copyfile(source / "passbands" / table.name, table)
    assert digest(table) == settings["table_sha256"] == summary["table_sha256"]
    with (run / f"{band}_wfc_only.csv").open() as f:
        rows = list(csv.DictReader(f))
    idx = [int(r["source_index_zero_based"]) for r in rows]
    n = len(idx)
    assert n == (64, 67, 93)[j] and all(r["instrument_from_log"] == "INT/WFC" for r in rows)
    for i, r in zip(idx, rows):
        assert mixed["row_source"][i] == band + "-wfc"
        for k, key in [("x", "HJD"), ("y", "observed_mag"), ("sigma", "sigma_mag")]:
            assert mixed[k][i] == float(r[key])
    params = dict(data["lab_starting_parameters"], model_passband=pb, companion_atmosphere="ck2004")
    # Use the exact equivalent radii and separation of the verified binary.
    for star in ("primary", "secondary"):
        params["radius_" + star] = settings[star]["requiv"] / settings["a_Rsun"]
    obs = {
        k: mixed[k]
        for k in (
            "atlas_id",
            "band_key",
            "x_kind",
            "y_kind",
            "time_system",
            "period",
            "epoch",
            "synthetic",
        )
    }
    for key in ["x", "y", "sigma", "phase", "row_source"]:
        obs[key] = [mixed[key][i] for i in idx]
    efficiency = params["hot_efficiency"]
    obs.update(
        name=f"Ou 5 · INT/WFC {band}",
        band=f"INT/WFC {band}",
        observed_passband=pb,
        native_passband=pb,
        description=f"Ou 5 · WFC {band} · {n-2} targeted and 2 probable survey exposures. TMAP sdO + CK2004. Heating {efficiency:.2f}.",
        comments="Jones et al. (2022). WFC only. Per-exposure flux averages and one magnitude offset outside eclipse. The helium abundance is a trial setting. The heating coefficient approximates irradiation in this band.",
        source_indices=idx,
        ing_runs=[int(r["ing_run"]) for r in rows],
        exposure_seconds=[float(r["exposure_s"]) for r in rows],
        starting_parameters=params,
        provenance={
            **data["provenance"],
            "instrument": "INT/WFC",
            "source_table": band + "-wfc",
            "response": data["int_wfc_response"]["source"],
            "passband_sha256": digest(table),
            "exposure_audit_sha256": summary["exposure_audit_sha256"],
            "notes": "Original magnitudes and HJD. ING logs identify WFC exposures. Source rows 0 and 1 are probable survey images. ACAM, HiPERCAM and IAC80 excluded.",
        },
    )
    filename = f"ou5-int-wfc-{band}.json"
    (examples / filename).write_text(
        json.dumps(obs, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    )
    ref = assets / (band + ".npz")
    native = np.load(run / "native_fluxes.npz", allow_pickle=False)
    with (run / f"{band}_residuals.csv").open() as f:
        use = np.array([r["instrument_from_log"] == "INT/WFC" for r in csv.DictReader(f)])
    np.testing.assert_array_equal(
        np.array(obs["x"]),
        np.loadtxt(source / f"inputs/{band}-wfc.csv", skiprows=1, delimiter=",", usecols=1)[use],
    )
    np.savez_compressed(
        ref,
        phase=native["curve_phase"],
        flux=native["curve_flux"],
        integrated=native["exposure_flux"][use],
    )
    records[pb] = dict(
        table_sha256=digest(table),
        reference_sha256=digest(ref),
        example_sha256=digest(examples / filename),
        bolometric_sha256=settings["bolometric_sha256"],
        ntriangles=settings["target_triangles_per_star"],
        weighted_rms_mag=summary["integrated_stats"]["WFC_likely"]["weighted_rms_mag"],
        depth_mag=summary["primary_and_heating"]["depth_vs_phase_025_mag"],
        params=params,
    )
    entries.insert(
        first + j,
        dict(
            id="ou5",
            path="examples/" + filename,
            label=f"Ou 5 · INT/WFC {band} ({n})",
            detail=f"Live PHOEBE · TMAP + CK2004 · {n} WFC points",
        ),
    )
atlas["examples"] = entries
atlas_path.write_text(json.dumps(atlas, ensure_ascii=False, indent=2) + "\n")
(assets / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")
