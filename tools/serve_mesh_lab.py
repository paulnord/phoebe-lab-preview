"""Run this checkout on loopback with the native Lab bridge and local PHOEBE tables."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
sys.path.insert(0, str(ROOT / 'notebooks'))


def start():
    for key in ('CUDA_VISIBLE_DEVICES', 'HIP_VISIBLE_DEVICES', 'ROCR_VISIBLE_DEVICES'):
        os.environ[key] = ''
    for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
        os.environ[key] = '1'
    os.environ.update(PHOEBE_ENABLE_PLOTTING='FALSE', PHOEBE_ENABLE_MPI='FALSE',
                      PHOEBE_ENABLE_ONLINE_PASSBANDS='FALSE', PHOEBE_MULTIPROC_NPROCS='0')
    import phoebe_lab_colab as bridge
    kernel = bridge.NativeKernel(SITE)
    engine = kernel.model.phoebe
    if engine.__version__ != '2.5.4':
        raise RuntimeError('This development checkout requires native PHOEBE 2.5.4.')
    installed = engine.list_installed_passbands(full_dict=True)
    metadata = {}
    for name in ('Bolometric:900-40000', 'Johnson:V'):
        entry = installed[name]
        with open(entry['fname'], 'rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        metadata[name] = {'timestamp': str(entry['timestamp']), 'sha256': digest}
    os.environ['PHOEBE_HOT_PASSBAND_METADATA'] = json.dumps(metadata)
    expected = json.loads((SITE / 'experiment/hot-wide/validation.json').read_text())['table_sha256']
    joint = all(metadata[k]['sha256'] == v for k, v in expected.items())
    if not joint:
        print('Startup passband hashes differ from the hot-star tables. Check PHOEBE_PBDIR before using hot models.', file=sys.stderr)
    return bridge.start_lab(SITE, kernel=kernel, joint_hot=joint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--open', action='store_true', help='Open the local URL in the default browser')
    args = parser.parse_args()
    server = start()
    url = f'http://127.0.0.1:{server.server_port}/'
    print(url, flush=True)
    try:
        if args.open:
            webbrowser.open(url)
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        import phoebe_lab_colab
        phoebe_lab_colab.stop_lab()


if __name__ == '__main__':
    main()
