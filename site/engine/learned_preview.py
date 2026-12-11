"""Four experimental Johnson V forward previews. Inference requires only NumPy and the Lab's PHOEBE settings."""
from functools import lru_cache
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import threading

import numpy as np


def physical_record(bundle, p):
    """Read the resolved v0.2.0 model before any flux calculation."""
    def value(name, context, component=None):
        filters = {"context": context, "check_visible": False}
        if component is not None:
            filters["component"] = component
        if context == "dataset":
            filters["dataset"] = "observed_lc"
        return bundle.get_value(name, **filters)

    def star(name, component):
        return value(name, "component", component)

    def compute(name, component=None):
        return value(name, "compute", component)

    def lc(name, component=None):
        return value(name, "dataset", component)

    contact = p["contact"]
    donor = p["donor"] if p["semidetached"] else None
    envelope = "contact_envelope"
    geometry = "contact" if contact else "semi-detached" if donor else "detached"
    sma = star("sma", "binary")
    radii = {s: star("requiv", s) for s in ("primary", "secondary")}
    irradiation = compute("irrad_method")
    if bundle.features:
        raise ValueError("These checkpoints require spotless systems.")
    if not contact:
        for s, radius in radii.items():
            if s != donor and radius > star("requiv_max", s):
                raise ValueError(f"The {s} overflows its Roche lobe.")
    constraint = {
        "kind": ("common_envelope_fillout" if contact else
                 "lobe_filling_donor_plus_free_radius" if donor else "two_fractional_radii"),
        "fillout_factor": star("fillout_factor", envelope) if contact else None,
        "free_lobe_fraction": None,
    }
    inputs = dict(geometry=geometry, donor=donor, radius_constraint=constraint,
                  period_d=star("period", "binary"), inclination_deg=star("incl", "binary"),
                  eccentricity=star("ecc", "binary"), omega_deg=star("per0", "binary"),
                  ascending_node_deg=star("long_an", "binary"), t0_supconj_d=star("t0_supconj", "binary"),
                  mass_primary_Msun=star("mass", "primary"), q_M2_over_M1=star("q", "binary"),
                  temperature_ratio_T2_T1=p["temperature_ratio"],
                  envelope_abundance_dex=star("abun", envelope) if contact else None,
                  irradiation_method=irradiation, irradiation_enabled=irradiation != "none",
                  third_light_mode=lc("l3_mode"), third_light_W_m2=lc("l3"), spots=[])
    derived = dict(mass_secondary_Msun=star("mass", "secondary"), semi_major_axis_Rsun=sma,
                   common_envelope_potential=star("pot", envelope) if contact else None)
    for s, radius in radii.items():
        key = s + "_requiv_over_a"
        derived[s + "_requiv_Rsun"] = radius
        derived[key] = radius / sma
        constraint[key] = None if contact or s == donor else p["radius_" + s]
        atm = compute("atm", s)
        ld = lc("ld_mode", s)
        inputs[s] = dict(
            atmosphere=atm, teff_K=star("teff", s),
            abundance_dex=star("abun", envelope if contact else s) if atm == "ck2004" else None,
            log10_He_H_by_number=star("loghefrac", s) if atm == "tmap_sdO" else None,
            surface="roche" if contact or donor else compute("distortion_method", s),
            spin_orbit_frequency_ratio=star("syncpar", s), spin_pitch_deg=star("pitch", s),
            spin_yaw_deg=star("yaw", s), gravity_darkening_bol=star("gravb_bol", s),
            irradiation_reflection_fraction_bol=star("irrad_frac_refl_bol", s),
            limb_darkening=dict(mode=ld, law=lc("ld_func", s) if ld != "interp" else None,
                coefficients=list(lc("ld_coeffs", s)) if ld == "manual" else None,
                passband_coefficient_source=lc("ld_coeffs_source", s) if ld == "lookup" else None,
                bolometric_mode=star("ld_mode_bol", s), bolometric_law=star("ld_func_bol", s),
                bolometric_coefficient_source=star("ld_coeffs_source_bol", s)))
    surface = envelope if contact else "primary"
    mesh = compute("ntriangles", surface)
    if not contact and (compute("ntriangles", "secondary") != mesh or
                        compute("mesh_method", "secondary") != compute("mesh_method", surface)):
        raise ValueError("The two stellar meshes require different encoder settings.")
    extrapolation = compute("extrapolation_max_frac", "primary")
    if extrapolation != compute("extrapolation_max_frac", "secondary"):
        raise ValueError("The two atmosphere extrapolation limits differ.")
    observation = dict(passband=lc("passband"), exposure_integration=compute("fti_method"),
        phase_zero=lc("phases_t0", "binary"), phase_period=lc("phases_period", "binary"),
        intensity_weighting=lc("intens_weighting"), pblum_mode=lc("pblum_mode"),
        mesh_method=compute("mesh_method", surface), horizon_method=compute("horizon_method"),
        eclipse_method=compute("eclipse_method"), dynamics=compute("dynamics_method"),
        exposure_s=lc("exptime"), exposure_oversample_configured=compute("fti_oversample"),
        primary_pblum_W=lc("pblum", "primary"), distance_m=value("distance", "system"),
        Av_mag=value("Av", "system"), Rv=value("Rv", "system"),
        atmosphere_extrapolation_max_fraction=extrapolation, ltte=bool(compute("ltte")),
        triangles_per_star=None if contact else mesh, triangles_common_envelope=mesh if contact else None)
    return dict(inputs=inputs, derived=derived, observation=observation, unknown=[])


# The training encoder and its ordered schema are frozen together.
def encode(row, columns):
    i = row['inputs']
    g = i['geometry']
    radius = i['radius_constraint']['kind']
    free_lobe = radius=='lobe_filling_donor_plus_free_lobe_fraction'
    active = {'contact':g=='contact','semi':g=='semi-detached','free_lobe':free_lobe,'separate_surfaces':g!='contact'}
    for star in ('primary','secondary'):
        active['free_radius_'+star] = g=='detached' or (g=='semi-detached' and not free_lobe and i['donor']!=star)
        active[star+'_ck'] = i[star]['atmosphere']=='ck2004'
        active[star+'_tmap'] = i[star]['atmosphere']=='tmap_sdO'
        active[star+'_manual'] = i[star]['limb_darkening']['mode']=='manual'
        if i[star]['limb_darkening']['passband_coefficient_source'] is not None:
            raise ValueError('Unsupported active passband lookup source')
    secondary = i['secondary']
    if (secondary['log10_He_H_by_number'] is not None or secondary['limb_darkening']['law'] is not None
            or secondary['limb_darkening']['coefficients'] is not None or i['spots']!=[]):
        raise ValueError('Unexpected secondary atmosphere, limb darkening or spot settings')
    if row['unknown'] or row['observation']['phase_zero']!='t0_supconj':
        raise ValueError('Unresolved evidence or phase convention')
    values = []
    for col in columns:
        value = row
        for key in col['source'].split('.'):
            value=value[key]
        op=col['transform']
        applies = active[col['when']] if 'when' in col else True
        if applies == (value is None):
            raise ValueError('Missing active value or unexpected inactive value: '+col['source'])
        if op=='active': x=int(applies)
        elif not applies: x=0.0
        elif op=='indicator':
            if value not in col['levels']: raise ValueError('Unexpected category at '+col['source'])
            x=int(value==col['level'])
        elif op=='bool':
            if type(value) is not bool: raise ValueError(col['source'])
            x=int(value)
        elif op=='length': x=len(value)
        elif op=='first':
            if len(value)!=1: raise ValueError('Expected manual linear limb darkening')
            x=value[0]
        elif op=='log': x=math.log(value)
        elif op=='cos_deg': x=math.cos(math.radians(value))
        elif op=='ecos': x=i['eccentricity']*math.cos(math.radians(value))
        elif op=='esin': x=i['eccentricity']*math.sin(math.radians(value))
        else: x=value
        if not isinstance(x,(float,int)) or not math.isfinite(x): raise ValueError(col['source'])
        values.append(x)
    return values


def _array_file(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Model asset checksum failed for {path.name}.")
    with np.load(path, allow_pickle=False) as archive:
        return {k: archive[k] for k in archive.files}


class FourPreviews:
    def __init__(self, site):
        site = Path(site)
        self.folder = site / "experiment" / "four-preview"
        self.spec = json.loads((self.folder / "manifest.json").read_text())
        schema = (self.folder / "features.json").read_bytes()
        if self.spec["format"] != 1 or hashlib.sha256(schema).hexdigest() != self.spec["features_sha256"]:
            raise ValueError("Unsupported preview feature schema.")
        self.schema = json.loads(schema)
        self.scale = _array_file(self.folder / "scaling.npz", self.spec["scaling_sha256"])
        # Use the same configuration code as Classic with a separate set of mutable bundle caches.
        loader = importlib.util.spec_from_file_location("phoebe_preview_settings", site / "engine" / "model.py")
        self.engine = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(self.engine)
        if self.engine.phoebe.__version__ != "2.5.4":
            raise ValueError("The preview settings adapter requires PHOEBE 2.5.4.")
        self.lock = threading.Lock()
        self.weights = {}
        self.settings_vector = lru_cache(maxsize=128)(self._settings_vector)

    def _settings_vector(self, params, quality):
        p = dict(params)
        prepare = self.engine._hot_settings if p.get("hot_atmosphere") else self.engine._ordinary_settings
        bundle, _ = prepare(p, quality, phases=[0.])
        row = physical_record(bundle, p)
        return np.asarray(encode(row, self.schema["columns"]), dtype=np.float64)

    def forward(self, arch, encoded):
        """Evaluate the checkpoint on its 512 unique phases beginning at superior conjunction."""
        if arch not in self.spec["models"]:
            raise ValueError("Choose Dense, Wide, Deep or Circular.")
        if arch not in self.weights:
            spec = self.spec["models"][arch]
            self.weights[arch] = _array_file(self.folder / spec["file"], spec["sha256"])
        w = self.weights[arch]
        x = np.asarray(encoded, dtype=np.float64)
        if x.shape != self.scale["mean"].shape or not np.isfinite(x).all():
            raise ValueError("Invalid physical feature vector.")
        x = ((x - self.scale["mean"]) / self.scale["std"]).astype(np.float32)

        def linear(key, data):
            return data @ w[key + "w"] + w[key + "b"]

        def conv(key, data):
            return linear(key, np.concatenate((np.roll(data, 1, axis=0), data, np.roll(data, -1, axis=0)), axis=-1))

        if arch == "circular":
            for i in range(3):
                x = np.maximum(linear(f"e{i}", x), 0)
            y = linear("seed", x).reshape(32, 48)
            for i in range(5):
                if i:
                    mid = 0.5 * (y + np.roll(y, -1, axis=0))
                    y = np.stack((y, mid), axis=1).reshape(-1, y.shape[1])
                z = conv(f"c{i}", np.column_stack((y, w[f"phase{i}"]))) + linear(f"m{i}", x)
                y = linear(f"s{i}", y) + conv(f"r{i}", np.maximum(z, 0))
            return 1 + linear("out", y)[:, 0]

        y = np.maximum(linear("stem", x), 0)
        if arch == "dense":
            for i in range(2):
                y = np.maximum(linear(f"l{i}", y), 0)
        else:
            for i in range(8 if arch == "deep" else 2):
                y = y + linear(f"l{2*i+1}", np.maximum(linear(f"l{2*i}", y), 0))
        return 1 + linear("head", y) @ w["basis"]

    def predict(self, message):
        arch = message["model"]
        if arch not in self.spec["models"]:
            raise ValueError("Unknown forward preview.")
        if message.get("passband") != "Johnson:V":
            raise ValueError("These learned previews require a Johnson V model.")
        quality = message["quality"]
        if quality not in ("preview", "refined"):
            raise ValueError("Unrecognized mesh quality.")
        settings = message["parameters"]
        if not isinstance(settings, dict) or not self.engine.DEFAULTS.keys() <= settings.keys():
            raise ValueError("Incomplete Lab model settings.")
        if settings.get("hot_atmosphere") in ("blackbody", "tmap_sdO") and "hot_efficiency" not in settings:
            raise ValueError("Missing hot-primary heating efficiency.")
        if settings.get("hot_atmosphere") == "tmap_sdO" and "hot_loghefrac" not in settings:
            raise ValueError("Missing TMAP helium abundance.")
        with self.lock:
            p = self.engine.parameters(settings)
            # The native driver folds observations using the UI epoch. Its phase-zero model is independent of that epoch.
            p.pop("epoch")
            x = self.settings_vector(tuple(sorted(p.items())), quality)
            flux = self.forward(arch, x)
        if flux.shape != (512,) or not np.isfinite(flux).all() or np.any(flux <= 0):
            raise ValueError(f"{arch.capitalize()} predicted invalid normalized flux for these settings.")
        return dict(model=arch, epoch=self.spec["models"][arch]["epoch"], passband="Johnson:V",
                    phase_zero="t0_supconj", phases=(np.arange(512) / 512 - .5).tolist(),
                    flux=np.roll(flux, 256).tolist())
