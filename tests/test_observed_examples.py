import csv
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"site"/"examples"


def rows(name):
    with (EXAMPLES/name).open(newline="") as handle:
        return list(csv.reader(handle))


def test_filter_comparison_covers_the_native_filters_on_one_phase_grid():
    data = json.loads((EXAMPLES / "filter-comparison.json").read_text())
    manifest = json.loads((ROOT / "site/experiment/classic-multiband/manifest.json").read_text())
    extra = {"Cousins:R", "SDSS:u", "SDSS:i", "SDSS:z", "2MASS:J", "2MASS:H", "2MASS:Ks","INTWFC:i"}
    assert len(manifest["bands"]) == 21 and extra == set(manifest["bands"][13:])
    assert set(data["curves"]) == set(manifest["bands"])
    assert len({curve["table_sha256"] for curve in data["curves"].values()}) == 21
    assert set(manifest["validated"]) == extra
    models = ROOT / "site/experiment/classic-multiband"
    for filename, digest in manifest["sha256"].items():
        assert hashlib.sha256((models/filename).read_bytes()).hexdigest() == digest
    for band, families in manifest["validated"].items():
        assert set(families) == {"detached", "contact", "semi_primary", "semi_secondary", "blackbody", "tmap_sdO"}
        for family, methods in families.items():
            assert set(methods) <= {"direct", "corrected"}
            path = family + "--" + band.replace(":", "_") + ".npz"
            assert (path in manifest["sha256"]) == bool(methods)
            if methods:
                import numpy as np
                with np.load(models/path) as w:
                    assert int(w["band_index"]) == manifest["bands"].index(band)
                    assert w["passband"] == band and w["family"] == family
                    for method in ("direct", "corrected"):
                        assert (method+"_weights" in w) == (method in methods)
    for band in ("2MASS:J", "2MASS:H", "2MASS:Ks", "INTWFC:i"):
        table = ROOT / "site/engine/extended" / (band.lower().replace(":", "_") + ".fits")
        rec = data["curves"][band]
        assert hashlib.sha256(table.read_bytes()).hexdigest() == rec["table_sha256"]
        assert rec["flux"] != data["curves"]["Johnson:J"]["flux"]
    sloan = [data["curves"]["SDSS:" + b] for b in "ugriz"]
    for blue, red in zip(sloan, sloan[1:]):
        assert blue["wavelength_nm"] < red["wavelength_nm"]
        assert blue["flux"][0] > red["flux"][0]
    assert data["phase"] == [i / 256 - .5 for i in range(256)]
    assert data["phoebe"] == "2.5.4" and data["ntriangles"] == 1500
    assert data["truth"]["eccentricity"] == 0
    for curve in data["curves"].values():
        flux = curve["flux"]
        assert len(flux) == len(data["phase"]) and all(0 < f < 1.01 for f in flux)
        assert flux[128] < flux[0] < .999
        assert len(curve["table_sha256"]) == 64
    assert data["curves"]["Johnson:U"]["flux"][0] > data["curves"]["Johnson:J"]["flux"][0]


def test_sz_her_additional_filters_preserve_their_own_catalog_rows():
    for band, count, digest in [
        ("johnson-b", 435, "28adaa14348e9cb0d6cf4a6b3f69722b51c5336e04f6033c8a2a6d8e9ecac692"),
        ("cousins-i", 417, "c9cfc68e6a7f78c8b64b08fc429758b4e03cad9ecfa11af2d4ca8a1f7892fcef"),
    ]:
        name = f"observed-sz-her-{band}.csv"
        assert hashlib.sha256((EXAMPLES / name).read_bytes()).hexdigest() == digest
        assert len(rows(name)) == count + 1


def test_published_observation_csvs_are_app_compatible_and_unmodified():
    contact=rows("observed-gsc3822-1056-johnson-v.csv")
    in_range_contact=rows("observed-v1128-tau-johnson-v.csv")
    semi=rows("observed-sz-her-johnson-v.csv")
    assert contact[0]==["hjd","johnson_v_magnitude"] and len(contact)==272
    assert in_range_contact[0]==["hjd","differential_johnson_v_magnitude"] and len(in_range_contact)==691
    assert semi[0]==["hjd","differential_johnson_v_magnitude"] and len(semi)==438
    for table in (contact,in_range_contact,semi):
        values=[[float(cell) for cell in row] for row in table[1:]]
        assert all(len(row)==2 and all(math.isfinite(value) for value in row) for row in values)
        assert all(row[0]>2 for row in values)  # the UI's automatic time-axis test
        assert "mag" in table[0][1]             # the UI's automatic magnitude test
    assert contact[1]==["2450495.49280","12.371"]
    assert contact[-1]==["2450500.78560","12.440"]
    assert in_range_contact[1]==["2454842.3500","0.313"]
    assert in_range_contact[-1]==["2454842.3493","0.306"]
    assert semi[1]==["2454525.24769","0.183"]
    assert semi[-1]==["2454604.28266","0.060"]


def test_published_ephemerides_cover_both_orbits_without_phase_columns():
    for name,epoch,period in [
        ("observed-gsc3822-1056-johnson-v.csv",2450495.5212,0.30989069),
        ("observed-v1128-tau-johnson-v.csv",2454842.3470,0.305371),
        ("observed-sz-her-johnson-v.csv",2454588.167997,0.8180837),
    ]:
        table=rows(name)
        phases=[((float(row[0])-epoch)/period)%1 for row in table[1:]]
        bins={int(phase*20)%20 for phase in phases}
        assert len(bins)>=18
        assert len({row[0] for row in table[1:]})==len(table)-1
    note=(EXAMPLES/"OBSERVATIONS.md").read_text()
    assert "publishes neither" in note
    assert "No phase column is stored" in note
    assert "No radial-velocity file is bundled" in note
    assert "HJD 2454842.3470" in note
    assert "HJD 2454842.4996855" in note
    assert "does not revise the published timing or invert q" in note
    assert "PHOEBE epoch conventions" in note

