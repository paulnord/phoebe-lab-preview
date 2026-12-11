"""Freeze the six Lab configurations before flux computation, for in-browser inference."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'site/engine'))
from learned_preview import FourPreviews


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    lab = FourPreviews(ROOT / 'site')
    engine = lab.engine
    columns = lab.schema['feature_names']
    baseline = engine.DEFAULTS
    templates = {}
    for mode, extra in {
        'detached': {}, 'contact': {'contact': True},
        'semi-primary': {'semidetached': True, 'donor': 'primary'},
        'semi-secondary': {'semidetached': True, 'donor': 'secondary'},
        'blackbody': {'hot_atmosphere': 'blackbody'}, 'tmap_sdO': {'hot_atmosphere': 'tmap_sdO'},
    }.items():
        p = {**baseline, **extra}
        if 'hot_atmosphere' in p:
            p.update(primary_teff=85000., temperature_ratio=.08, hot_efficiency=.8, hot_loghefrac=-.97)
        p = engine.parameters(p)
        p.pop('epoch')
        templates[mode] = {q: lab.settings_vector(tuple(sorted(p.items())), q).tolist() for q in ('preview','refined')}
    # The scale includes PHOEBE's gravitational constant, solar mass/radius units and days-to-seconds conversion.
    d = baseline
    axis = templates['detached']['preview'][columns.index('derived.semi_major_axis_Rsun')]
    settings = dict(feature_names=columns, features_sha256=lab.spec['features_sha256'], scaling_sha256=lab.spec['scaling_sha256'],
        axis_unit_Rsun=axis/(d['primary_mass']*(1+d['mass_ratio'])*d['period']**2)**(1/3),
        templates=templates, mean=lab.scale['mean'].tolist(), std=lab.scale['std'].tolist(),
        limits=engine.LIMITS, semi_limits=engine.SEMI_LIMITS, hot_limits={**engine.LIMITS,**engine.HOT_LIMITS},
        free_lobe_tolerance=engine.ROCHE_TOL)
    folder=lab.folder
    target=folder/'browser-settings.json'
    target.write_text(json.dumps(settings, separators=(',', ':'), allow_nan=False)+'\n')
    spec=lab.spec
    spec['browser']={'settings_sha256': digest(target), 'kernel_sha256': digest(folder/'kernel.wasm')}
    (folder/'manifest.json').write_text(json.dumps(spec,indent=2)+'\n')


if __name__ == '__main__':
    main()
