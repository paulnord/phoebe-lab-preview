"""Joint-fit and instrument tests through the public native-engine entry point."""
import json
import unittest
from unittest.mock import patch

import numpy as np
from test_model import model


class JointFitTests(unittest.TestCase):
    def fake_flux(self, p, quality, *, phases, **kwargs):
        # Different band dependence lets absolute temperature and temperature
        # ratio be identified using the same coherent orbital geometry.
        f = (p["primary_teff"] - 6000.) / 5000.
        contrast = .18 + (.035 if p.get("model_passband") == "Johnson:B" else -.02) * f
        flux = (1. - contrast * np.exp(-(np.asarray(phases) / .062) ** 2)
                - .12 * p["temperature_ratio"] * np.exp(-((abs(phases) - .5) / .085) ** 2))
        return np.asarray(phases), flux

    def fake_rv(self, bundle, p, at):
        sine = 95. * np.sin(np.asarray(at) * 2 * np.pi)
        return np.asarray(at), {"primary": -sine, "secondary": sine / p["mass_ratio"]}

    def light(self, p, band, offset):
        grid = np.linspace(-.5, .5, 513)
        # Retain deliberately nonchronological observations and varying widths.
        t = p["epoch"] + p["period"] * ((np.arange(105) * 13 % 105) / 105 + offset)
        phase = ((t - p["epoch"]) / p["period"] + .5) % 1. - .5
        data = {"x": t.tolist(), "x_kind": "time", "sigma": [.001] * len(t),
                "observed_passband": band, "label": band, "third_light_fraction": .14,
                "exposure_seconds": (140. + (np.arange(len(t)) % 3) * 360.).tolist()}
        tcolor = dict(p, model_passband=band)
        flux = model._diluted_flux(self.fake_flux(tcolor, "preview", phases=grid)[1], data)
        data["y"] = model._cadence_average(grid, flux, phase, data, p,
                                           exposure_seconds=np.array(data["exposure_seconds"])).tolist()
        return data

    def velocity(self, p, star):
        x = p["epoch"] + p["period"] * np.arange(.02, .97, .053)
        ph = (x - p["epoch"]) / p["period"]
        return {"x": x.tolist(), "x_kind": "time", "component": star, "sigma": [.3] * len(x),
                "y": (self.fake_rv(None, p, ph)[1][star] + 23.19).tolist()}

    def test_joint_fit_with_epoch_primary_temperature_dilution_and_both_rvs(self):
        p = dict(model.DEFAULTS, epoch=2459002.133, primary_teff=6775., mass_ratio=.85, temperature_ratio=.78)
        lc = [self.light(p, "Johnson:V", 0.), self.light(p, "Johnson:B", .001)]
        rv = [self.velocity(p, star) for star in ("primary", "secondary")]
        initial = dict(p, epoch=p["epoch"] - .017, primary_teff=6250., mass_ratio=.78, temperature_ratio=.87)
        with patch.object(model, "_physical_flux", side_effect=self.fake_flux), \
             patch.object(model, "_native_rv_bundle", return_value=None), \
             patch.object(model, "_native_orbital_velocities", side_effect=self.fake_rv), \
             patch.object(model, "_ensure_matched_band", return_value="table-digest"):
            payload = dict(operation="fit", parameters=initial, datasets=lc, rv_datasets=rv,
                           fit=["epoch", "primary_teff", "temperature_ratio", "mass_ratio"], fit_phases=513,
                           primary_teff_bounds=[6000., 7500.])
            out = json.loads(model.dispatch_json(json.dumps(payload)))
        self.assertTrue(out["fit"]["joint"])
        self.assertTrue(out["fit"]["converged"])
        self.assertEqual([d["passband"] for d in out["photometry"]], ["Johnson:V", "Johnson:B"])
        self.assertTrue(all(d["instantaneous_display"] for d in out["photometry"]))
        self.assertEqual([d["component"] for d in out["radial_velocity"]], ["primary", "secondary"])
        self.assertEqual(out["fit"]["observations"], 246)
        self.assertEqual(out["fit"]["dof"], 239)
        self.assertLess(out["fit"]["reduced_chi2"], 1.e-6)
        self.assertAlmostEqual(out["fit"]["systemic_velocity_kms"], 23.19, places=5)
        self.assertAlmostEqual(out["parameters"]["primary_teff"], p["primary_teff"], places=2)
        self.assertAlmostEqual(out["parameters"]["epoch"], p["epoch"], places=6)
        self.assertAlmostEqual(out["parameters"]["mass_ratio"], p["mass_ratio"], places=6)
        self.assertEqual(out["fit"]["uncertainty"]["rank"], 4)
        self.assertEqual(out["fit"]["uncertainty"]["status"], "available")
        self.assertEqual(out["comparison"], out["photometry"][0]["comparison"])
        self.assertEqual(len(out["model"]), 513)

    def test_final_fit_reuses_raw_flux_for_same_passband_only(self):
        p = dict(model.DEFAULTS, epoch=2459000., primary_teff=6750., _mesh_target=1500)
        grid = np.linspace(-.5, .5, 513)
        first = dict(self.light(p, "TESS:T", 0.), label="TESS first")
        second = dict(self.light(p, "TESS:T", 0.), label="TESS second",
                      exposure_seconds=[7200.] * len(first["x"]), third_light_fraction=.27)
        other = dict(self.light(p, "Johnson:B", .004), label="Different passband")
        data = [first, other, second]
        states = [(d, {"model_passband": d["observed_passband"]}, d["sigma"]) for d in data]
        dof = sum(len(d["x"]) for d in data) - 3

        def native_flux(bundles, trial, quality, phases):
            self.assertEqual(quality, "refined")
            self.assertEqual(trial["_mesh_target"], 1500)
            np.testing.assert_array_equal(phases, grid)
            return self.fake_flux(trial, quality, phases=phases)[1]

        started = 0.
        with patch.object(model, "_ensure_matched_band", return_value="table-digest"), \
             patch.object(model, "_joint_flux", side_effect=native_flux) as compute:
            result = model._finish_joint_fit(p, {}, (states, [], {}, None, "refined", True, dof), started)
            self.assertEqual([call.args[1]["model_passband"] for call in compute.call_args_list],
                             ["TESS:T", "Johnson:B"])
            reference = []
            for d in data:
                trial = dict(p, model_passband=d["observed_passband"])
                model._check_native_passband(d, trial)
                uncached_grid, raw_flux = self.fake_flux(trial, "refined", phases=grid)
                reference.append(model._curve_result(trial, "refined", uncached_grid, raw_flux, d, started))

        self.assertEqual([entry["label"] for entry in result["photometry"]],
                         ["TESS first", "Different passband", "TESS second"])
        cost = 0.
        for actual, uncached in zip(result["photometry"], reference):
            uncached["comparison"]["reduced_chi2"] = None
            self.assertEqual(actual["comparison"], uncached["comparison"])
            self.assertEqual(actual["model"], uncached["model"])
            residual = np.asarray(uncached["comparison"]["residual"]) / uncached["comparison"]["sigma"]
            cost += float(np.dot(residual, residual))
        self.assertEqual(result["fit"]["reduced_chi2"], cost / dof)
        self.assertNotEqual(result["photometry"][0]["comparison"]["model_at_data"],
                            result["photometry"][2]["comparison"]["model_at_data"])

    def test_individual_exposures_are_bound_to_same_row_across_folding(self):
        grid = np.linspace(-.5, .5, 513)
        phases = np.array([.03, -.011, .22, .34, -.44, .00, .48, -.045])
        widths = np.array([55., 220., 110., 0., 1500., 9100., 30., 380.])
        p = model.DEFAULTS
        flux = 1. - .5 * np.exp(-(grid / .05) ** 2)
        data = dict(x=p["period"] * (1. + phases), y=np.ones(len(phases)), x_kind="time", exposure_seconds=widths)
        comp = model._comparison(grid, flux, data, p)
        expected = np.array([model._cadence_average(grid, flux, at, {"integration_seconds": sec}, p)
                             for at, sec in zip(phases, widths)])
        expected *= np.sum(expected) / np.sum(expected ** 2)
        np.testing.assert_allclose(comp["model_at_data"], expected[np.argsort(phases)], atol=1.e-12)
        mean = model._diluted_flux(flux, {"third_light_fraction": .25})
        self.assertAlmostEqual((np.median(mean) - np.min(mean))/np.median(mean),
                               .75 * (np.median(flux) - np.min(flux))/np.median(flux))
        with self.assertRaisesRegex(ValueError, "one finite"):
            model._comparison(grid, flux, dict(data, exposure_seconds=[12.]), p)

    def test_native_dynamical_velocities_at_short_period(self):
        p = model.parameters(dict(primary_mass=.4, period=.1, eccentricity=.5, mass_ratio=.15,
                                  radius_primary=.035, radius_secondary=.035))
        requested = np.array([-.23, .04, .30])
        actual, velocities = model._native_orbital_velocities(model._native_rv_bundle(), p, requested)
        np.testing.assert_array_equal(actual, requested)
        np.testing.assert_allclose(velocities["primary"] + p["mass_ratio"] * velocities["secondary"], 0., atol=1.e-9)
        self.assertGreater(np.ptp(velocities["secondary"]), 200.)

    def test_uncertainty_and_input_guards(self):
        p = model.DEFAULTS
        good = dict(x=list(np.linspace(-.45, .45, 15)), y=[1.] * 15, observed_passband="Johnson:V")
        with self.assertRaisesRegex(ValueError, "timestamped"):
            model.fit(dict(dataset=good, parameters=p, fit=["epoch"]))
        with self.assertRaisesRegex(ValueError, "radial velocities"):
            model.fit(dict(dataset=good, parameters=p, fit=["primary_mass"]))
        velocities = dict(x=[-.18, 0., .21], y=[1., 2., 3.], sigma=[.1, .1, .1], component="primary")
        with self.assertRaisesRegex(ValueError, "uncertainties for every"):
            model.fit(dict(datasets=[good], rv_datasets=[velocities], parameters=p, fit=["mass_ratio"]))
        result = type("Result", (), {"success": True})()
        jac = np.array([[1., 2.], [1., 2.], [2., 4.], [3., 6.]])
        diagnostic = model._fit_uncertainty(result, jac, np.eye(2), np.zeros(2),
                                            np.full(2, -1.), np.full(2, 1.), ["a", "b"],
                                            known_noise=True, cost=1., dof=2)
        self.assertEqual(diagnostic["status"], "unavailable")
        self.assertEqual(diagnostic["rank"], 1)

if __name__ == "__main__":
    unittest.main()

