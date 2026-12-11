"""Check Lab settings and phase conventions against the independent GPU development outputs."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site/engine'))
from learned_preview import FourPreviews, encode, physical_record

REFERENCE = json.loads((ROOT / 'tests/four-preview-reference.json').read_text())


@pytest.fixture(scope='module')
def previews():
    return FourPreviews(ROOT / 'site')


@pytest.mark.parametrize('region', sorted(REFERENCE['development']))
def test_settings_and_checkpoint_phases(previews, region):
    ref = REFERENCE['development'][region]
    p = previews.engine.parameters(ref['parameters'])
    p.pop('epoch')
    quality = ref['quality']
    expected_vector = np.asarray(ref['feature_vector'])
    settings = tuple(sorted(p.items()))
    columns = previews.schema['columns']
    native_mesh = ref['archived_triangles']
    idx = np.asarray(REFERENCE['indices_from_phase_zero'])
    if p.get('hot_atmosphere') == 'tmap_sdO':
        bands = previews.engine.phoebe.list_installed_passbands(full_dict=True)
        if 'tmap_sdO:Inorm' not in bands['Johnson:V']['content']:
            pytest.skip('This fixture requires the extended Johnson V table staged by the notebook.')
    with patch.object(previews.engine.phoebe.Bundle, 'run_compute', side_effect=AssertionError('Unnecessary native simulation')):
        x = previews.settings_vector(settings, quality)
        # The archived blackbody development example uses 1000 triangles. The workbench uses 1500 at Refined.
        if native_mesh == 1000:
            bundle, _ = previews.engine._hot_settings(p, quality, phases=[0.], ntriangles=native_mesh)
            archived_x = np.asarray(encode(physical_record(bundle, p), columns))
            different = np.flatnonzero(abs(x - archived_x) > 1e-8)
            assert [columns[j]['source'] for j in different] == ['observation.triangles_per_star']
        else:
            archived_x = x
        np.testing.assert_allclose(archived_x, expected_vector, rtol=0, atol=1e-9)
        for model, expected in ref['expected'].items():
            np.testing.assert_allclose(previews.forward(model, archived_x)[idx], expected, rtol=0, atol=2e-6)
            args = dict(parameters=ref['parameters'], quality=quality, passband='Johnson:V', model=model)
            out = previews.predict(args)
            assert out['model'] == model and out['phase_zero'] == 't0_supconj'
            np.testing.assert_array_equal(out['phases'], np.arange(512)/512-.5)
            np.testing.assert_allclose(np.roll(out['flux'], -256), previews.forward(model, x), rtol=0, atol=2e-6)


def test_rejects_incomplete_settings_and_wrong_passband(previews):
    case = REFERENCE['development']['detached-tmap_sdO']
    args = dict(model='dense', parameters=case['parameters'], quality='refined', passband='Johnson:V')
    for field, reason in [('hot_loghefrac', 'helium'), ('hot_efficiency', 'heating'), ('primary_mass', 'Incomplete')]:
        missing = {k: v for k, v in args['parameters'].items() if k != field}
        with pytest.raises(ValueError, match=reason):
            previews.predict({**args, 'parameters': missing})
    with pytest.raises(ValueError, match='Johnson V'):
        previews.predict({**args, 'passband': 'Gaia:G'})
