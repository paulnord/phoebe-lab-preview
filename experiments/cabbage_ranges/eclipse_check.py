"""Compare sparse and locally sampled previews against native PHOEBE."""
import concurrent.futures as cf
import json
import subprocess
import numpy as np
from simulate import install, native


def check(case):
    p, windows = case['p'], case['windows']
    coarse = np.array(case['phases'])
    local = np.unique(np.r_[coarse, *[
        (np.linspace(w['lo'] - .003, w['hi'] + .003, 113) + .5) % 1 - .5
        for w in windows
    ]])
    native_phases, flux = native.ENGINE._physical_flux(
        p, 'preview', phases=local, ntriangles=1500)
    # Densifying an eclipse must not change the flux normalization.
    flux = flux / np.median(np.interp(coarse, native_phases, flux))
    lookup = [(coarse, case['base']), (case['guide']['phases'], case['guide']['model'])]
    result = []
    for w in windows:
        center = w['peak']
        x = (native_phases - center + .5) % 1 - .5 + center
        j = (x >= w['lo'] - .002) & (x <= w['hi'] + .002)
        y = flux[j]
        floor = np.min(y)
        g = []
        for phi, values in lookup:
            predicted = np.interp(native_phases[j], phi, values)
            g.append([100 * np.max(np.abs(predicted - y)),
                      100 * abs(np.min(predicted) - floor)])
        result.append(dict(depth=100*(1-floor), sparse=g[0], guide=g[1]))
    return case['label'], p['distortion'], result


if __name__ == '__main__':
    cases = json.loads(subprocess.check_output(['node', __file__.replace('.py', '.mjs')]))
    with cf.ProcessPoolExecutor(max_workers=5, initializer=install) as pool:
        for row in pool.map(check, cases):
            print(json.dumps(row), flush=True)
