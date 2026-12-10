"""Native 2.5.4 integration with real FITS fixtures, without depending on live network.

Pass --compact-v, --compact-bol and --full-dir for the official fixtures.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile
import urllib.parse
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("launcher", ROOT / "notebooks/phoebe_lab_colab.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compact-v", type=Path, required=True)
    parser.add_argument("--compact-bol", type=Path, required=True)
    parser.add_argument("--full-dir", type=Path, required=True)
    args = parser.parse_args()
    model_file = ROOT / "site" / "examples" / "observed-m31.json"
    hot_data = json.loads(model_file.read_text())
    ordinary_data = json.loads((ROOT / "site" / "example.json").read_text())
    files = {"Johnson:V":args.compact_v, "Bolometric:900-40000":args.compact_bol}
    calls = []
    fail = True
    def opener(url, **_):
        nonlocal fail
        _, kind, band, content = urllib.parse.urlparse(url).path.split("/")
        calls.append((band, content))
        if content == "all" and fail:
            fail = False
            raise OSError("simulated first hot download failure")
        return (args.full_dir / launcher._TABLE_FILES[band] if content == "all" else files[band]).open("rb")
    launcher.os.environ["PHOEBE_ENABLE_ONLINE_PASSBANDS"]="FALSE"
    from phoebe.atmospheres import passbands
    with tempfile.TemporaryDirectory() as tmp:
        launcher._lazy_tables = launcher.LazyAtmosphereTables(passbands, tmp, opener=opener)
        kernel = launcher.NativeKernel(ROOT / "site", lazy_hot_passbands=True)
        def request(params, data):
            updates = list(kernel.stream("job", "compute", {
                "parameters":params, "dataset":data, "plot_phases":129, "quality":"preview"}))
            return updates, np.array(updates[-1]["result"]["model"])
        try:
            assert len(calls) == 2 and all(c[1] == "ck2004,blackbody" for c in calls)
            assert kernel.passband_metadata()["passbands"] == {}
            assert len(kernel.passband_metadata()["blackbody_table_sha256"]) == 2
            ordinary = {"distortion":True, "irradiation":True}
            _, cold = request(ordinary, ordinary_data)
            hot = dict(hot_data["starting_parameters"])
            _, blackbody = request(dict(hot, hot_atmosphere="blackbody"), hot_data)
            assert len(calls) == 2 and np.isfinite(blackbody).all()
            try:
                request(hot, hot_data)
            except RuntimeError as err:
                assert "Could not load the TMAP atmosphere tables" in str(err)
            else:
                raise AssertionError("Simulated TMAP download was not surfaced")
            assert kernel.passband_metadata()["passbands"] == {}
            _, cold_after_failure = request(ordinary, ordinary_data)
            np.testing.assert_array_equal(cold, cold_after_failure)
            updates, tmap = request(hot, hot_data)
            assert updates[0]["stage"].startswith("Downloading TMAP")
            assert "tmap" in kernel.tables.registries and len(calls) == 5
            assert np.isfinite(tmap).all() and not np.array_equal(tmap, blackbody)
            assert len(updates[1]["passbands"]) == 2
            assert not any("tmap" in key for key in passbands._pbtable["Johnson:V"]["content"])
            _, tmap_again = request(hot, hot_data)
            np.testing.assert_array_equal(tmap, tmap_again)
            assert len(calls) == 5, "cached model should not redownload tables"
            _, compact_compare = request(dict(ordinary, inclination=83), ordinary_data)
            kernel.tables.activate("tmap")
            try:
                kernel.model._last_complete = None
                _, full_compare = request(dict(ordinary, inclination=83), ordinary_data)
                np.testing.assert_array_equal(compact_compare, full_compare)
                _, full_bb = request(dict(hot, hot_atmosphere="blackbody"), hot_data)
                np.testing.assert_array_equal(blackbody, full_bb)
            finally:
                kernel.tables.activate("ordinary")
        finally:
            kernel.close()
    print("Real PHOEBE 2.5.4: lazy download, failure isolation, reuse, and bit-identical ordinary/blackbody curves passed.")


if __name__ == "__main__":
    main()
