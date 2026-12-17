"""Check the shipped Ou 5 browser prediction against separate native settings.

Run with the same environment as build_ou5_responses.py and Node on PATH.
The check uses no measured brightnesses. The response files and trial settings
are fixed before the independent PHOEBE calculations.
"""

import argparse
import json
import multiprocessing
from pathlib import Path
import random
import subprocess

import numpy as np

from build_ou5_responses import ROOT, SITE, initialize, native


def settings(tag):
    p = json.loads((SITE / f"examples/ou5-int-wfc-{tag}.json").read_text())["starting_parameters"]
    rng = random.Random(20261217)
    # Small individual slider edits first, then simultaneous changes.
    small = dict(inclination=.07, primary_mass=-.01, mass_ratio=.001,
                 radius_primary=-.002, radius_secondary=.002, period=-.0001,
                 primary_teff=-500, temperature_ratio=.0001,
                 hot_efficiency=-.01, hot_loghefrac=.01)
    for key, amount in small.items():
        yield {key: p[key] + amount}
    yield dict(eccentricity=.001, omega=90)
    yield dict(inclination=81.95, eccentricity=.0015, omega=302)
    for _ in range(24):
        yield dict(inclination=rng.uniform(77.1, 87.1),
                   primary_mass=rng.uniform(.44, .56), mass_ratio=rng.uniform(.42, .50),
                   radius_primary=p["radius_primary"] + rng.uniform(-.004, .004),
                   radius_secondary=p["radius_secondary"] + rng.uniform(-.008, .008),
                   period=p["period"] + rng.uniform(-.005, .005),
                   primary_teff=rng.uniform(64500, 70000),
                   temperature_ratio=p["temperature_ratio"] + rng.uniform(-.005, .005),
                   hot_efficiency=p["hot_efficiency"] + rng.uniform(-.1, .03),
                   hot_loghefrac=rng.uniform(-1.1, -.85))


def predict(jobs):
    script = """
      import fs from 'node:fs';
      import {previewSample} from './assets/ou5-preview.mjs';
      const index=JSON.parse(fs.readFileSync('experiment/ou5/manifest.json'));
      const models=JSON.parse(fs.readFileSync(0)).map(([tag,change])=>{
        const band='INTWFC:'+tag;
        const file=index.bands[band];
        const bytes=fs.readFileSync('experiment/ou5/'+file.name);
        const values=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
        const d=JSON.parse(fs.readFileSync('examples/ou5-int-wfc-'+tag+'.json'));
        const p={omega:90,...d.starting_parameters,...change};
        return previewSample(index,values,band,p,band)?.model.slice(0,512)??null;
      });
      console.log(JSON.stringify(models));
    """
    result = subprocess.check_output(["node", "--input-type=module", "-e", script],
                                     input=json.dumps(jobs), cwd=SITE, text=True)
    return json.loads(result)


def score(jobs, curves, truth):
    for tag in "gri":
        rows = [i for i, (band, _) in enumerate(jobs) if band == tag]
        accepted = [i for i in rows if curves[i] is not None]
        model = np.asarray([curves[i] for i in accepted])
        actual = truth[accepted]
        assert np.all(np.isfinite(model) & (model > 0))
        model /= np.median(model, axis=1)[:, None]
        delta = model - actual
        rms = 100 * np.sqrt(np.mean(delta**2, axis=1))
        small = [j for j, i in enumerate(accepted) if i in rows[:12]]
        print(tag, len(accepted), "/", len(rows), "median small, median all, p95, largest point, "
              "median mid-eclipse error (% of median native flux)",
              np.round([np.median(rms[small]), np.median(rms), np.percentile(rms, 95),
                        100 * np.max(abs(delta)), 100 * np.median(abs(delta[:, 256]))], 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--save", type=Path, help="Optional output NPZ of normalized validation curves")
    args = parser.parse_args()
    jobs = [(b, change) for b in "gri" for change in settings(b)]
    predictions = predict(jobs)
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=initialize) as pool:
        truth = np.array(list(pool.imap(native, jobs)))
    if args.save:
        np.savez_compressed(args.save, jobs=json.dumps(jobs), truth=truth, preview=predictions,
                            manifest=(ROOT / "manifest.json").read_text())
    score(jobs, predictions, truth)
