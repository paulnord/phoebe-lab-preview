"""Independent Python replay of the passband-specific Direct heating fits."""

import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from geometry import mean_anomaly, blocked, brightness, lobe, GRID

ASSETS = Path(__file__).resolve().parents[1] / "site/experiment/classic-multiband"


def features(p):
    # Compute the projected illumination and visibility with the pinned disc prior.
    r, s = p["radius_primary"], p["radius_secondary"]
    q = p["mass_ratio"]
    e = p["eccentricity"]
    i, w = np.deg2rad([p["inclination"], p["omega"]])
    t = p["primary_teff"]
    u = t * p["temperature_ratio"]
    ef = p["hot_efficiency"]
    mean = mean_anomaly(np.pi / 2 - w, e) + 2 * np.pi * GRID
    a = mean.copy()
    for _ in range(8):
        a -= (a - e * np.sin(a) - mean) / (1 - e * np.cos(a))
    xx = np.cos(a) - e
    yy = np.sqrt(1 - e * e) * np.sin(a)
    across = xx * np.sin(w) + yy * np.cos(w)
    along = xx * np.cos(w) - yy * np.sin(w)
    d = 1 - e * np.cos(a)
    sky = np.hypot(along, across * np.cos(i))
    l1 = np.where(across >= 0, blocked(sky, r, s, t), 0)
    l2 = np.where(across < 0, blocked(sky, s, r, u), 0)
    z = np.sin(i) * across / d
    dd = 1 / d - 1
    lt, L = brightness()
    lday = 0.25 * np.log(u**4 + 0.5 * ef * t**4 * r * r)
    ci = np.cos(i)
    inp = []
    shape = []
    for table in L[1]:
        first, sec, day = np.interp([np.log(t), np.log(u), lday], lt, table)
        weight = np.exp(sec - first) * (s / r) ** 2
        heat = weight * np.expm1(day - sec)
        amp = heat / (1 + weight + 0.5 * heat)
        # Strong heating saturates, and a projected disc overlap isolates ingress and egress.
        f = [
            0.42 * np.log(t / 70000),
            0.6 * np.log(u / 6000),
            0.55 * np.log(r / 0.13),
            0.7 * np.log(s / 0.2),
            0.45 * np.log(ef / 0.65),
            0.8 * (s / lobe(q) - 0.62),
            0.22 * float(p["distortion"]),
            0.52 * np.log1p(heat),
            0.4 * np.log1p(weight * 10),
            (
                0.14 * (p.get("hot_loghefrac", -1) + 1)
                if p["hot_atmosphere"] == "tmap_sdO"
                else 0
            ),
            0.65 * ci,
            1.0 * e * np.sin(w),
            1.0 * e * np.cos(w),
        ]
        h = np.array(
            [
                amp * z,
                amp * z * z,
                amp * z**3,
                amp * z**4,
                amp * dd,
                amp * dd * z,
                amp * dd * z * z,
                amp * dd * dd,
                0.35 * l1,
                0.35 * l1 * l1,
                0.40 * l2,
                0.40 * l2 * l2,
            ]
        )
        shape.append(h)
        inp.append(f)
    return np.array(inp), np.array(shape)


def blend(p):
    if not p["irradiation"]:
        return 0.0
    # Leave the dense circular M 3-1 corridor unchanged. Fade in outside its physical limits.
    t = p["primary_teff"]
    return float(
        min(
            1.0,
            max(
                0.0,
                p["eccentricity"] / 0.08,
                (t - 86000) / 12000,
                (44000 - t) / 5000,
                (p["mass_ratio"] - 0.65) / 0.18,
                (p["period"] - 0.28) / 0.09,
                (44 - p["inclination"]) / 10,
                (0.45 - p["hot_efficiency"]) / 0.1,
                float(not p["distortion"]),
            ),
        )
    )


def basis(d):
    d["mix"] = np.array([blend(p) for p in d["p"]])
    d["f"], d["h"] = [np.stack(v) for v in zip(*(features(p) for p in d["p"]))]


def apply(d, b, spec, orig):
    f = d["f"][:, b]
    phi = np.column_stack(
        (
            np.ones(len(f)),
            f,
            np.exp(-float(spec["gamma"][0]) * cdist(f, spec["centers"], "sqeuclidean")),
        )
    )
    resid = np.einsum("ij,ijk->ik", phi @ spec["weights"], d["h"][:, b])
    y = d["prior"][:, b] * np.exp(resid)
    y /= np.median(y, axis=1, keepdims=True)
    alpha = d["mix"][:, None]
    alpha = np.where(
        (orig.min(axis=1, keepdims=True) <= 0) & (d["x"][:, 13:14] > 0), 1.0, alpha
    )
    combined = (1 - alpha) * orig + alpha * y
    norm = combined / np.median(combined, axis=1, keepdims=True)
    return np.where(alpha == 0, orig, norm)


def refine(d, b, spec, orig):
    amp = d["h"][:, b, 0].max(axis=1)
    mix = d["mix"] * np.clip((amp - float(spec["gate"])) / 0.10, 0.0, 1.0)
    return apply(dict(d, mix=mix), b, spec, orig)


def heated_prediction(group, band, rows, x, prior, original, index):
    model_path = ASSETS / (group + "--" + band.replace(":", "_") + "-heating.json")
    if not model_path.is_file():
        return original
    obj = json.loads(model_path.read_bytes())
    assert obj["family"] == group and obj["band"] == band
    spec = {k: np.array(obj[k]) for k in ("centers", "gamma", "weights", "gate")}
    data = dict(x=x, p=rows, prior=prior)
    basis(data)
    return refine(data, index, spec, original)
