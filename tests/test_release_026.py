"""Check the versioned launcher against the release tree it downloads."""
import hashlib
import json
from pathlib import Path
import re

import nbformat

ROOT = Path(__file__).resolve().parents[1]


def test_release_notebook_and_grazing_assets():
    notebook = nbformat.read(ROOT / 'notebooks/PHOEBE-Lab-v0.2.6.ipynb', as_version=4)
    nbformat.validate(notebook)
    intro, setup, loader, launch = notebook.cells
    assert 'v0.2.6' in intro.source and 'v0.2.6' in loader.source
    assert 'joint_hot_preview = True' in launch.source
    for cell in (setup, loader, launch):
        assert not cell.outputs and cell.execution_count is None
        compile(cell.source, '<colab>', 'exec')
    revision = re.search(r'source_revision = "([0-9a-f]{40})"', loader.source).group(1)
    assert revision in intro.source
    assert 'Ou 5' in intro.source and '11 more light curves' in intro.source
    wfc = ROOT / 'site/experiment/ou5'
    samples = (wfc / 'manifest.json').read_bytes()
    assert hashlib.sha256(samples).hexdigest() in loader.source
    for name, record in json.loads(samples)['bands'].items():
        raw = (wfc / record['name']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == record['sha256']
        assert bool(record.get('local')) == name.startswith('INTWFC:')
    folder = ROOT / 'site/experiment/classic-multiband'
    raw = (folder / 'manifest.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest() in loader.source
    manifest = json.loads(raw)
    mapping = (folder / 'grazing-models.mjs').read_text().split('export const grazingModels = ')[1]
    grazing = json.loads(mapping.rstrip().removesuffix(';'))
    assert list(grazing) == manifest['bands'] and len(grazing) == 21
    for name, digest in manifest['sha256'].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest, name
    for band, entry in grazing.items():
        assert entry['file'] == 'grazing-' + band.replace(':', '_') + '.npz'
        assert manifest['sha256'][entry['file']] == entry['sha256']
