"""Build the browser inference kernel with Clang 21, wasm-ld and the wasm32-wasi libraries."""
import argparse
from importlib.metadata import version
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sysroot', type=Path, default=Path('/usr'), help='WASI packages installed or extracted under this usr directory')
    parser.add_argument('--cxx', default='clang++-21')
    args = parser.parse_args()
    if version('phoebe') != '2.5.4':
        raise RuntimeError('Use the PHOEBE 2.5.4 headers')
    from importlib.util import find_spec
    source = Path(find_spec('phoebe').origin).parent / 'lib'
    sysroot = args.sysroot.resolve()
    llvm = sysroot / 'lib/llvm-21'
    output = ROOT / 'site/experiment/four-preview/kernel.wasm'
    exports = ['__wasm_call_ctors','malloc','linear','neighbors','upsample','critical_radius','contact_shape']
    with tempfile.TemporaryDirectory() as tmp:
        headers = Path(tmp)
        for name in ('gen_roche.h','gen_roche_lagrange_L1.h','gen_roche_lagrange_L2.h','gen_roche_lagrange_L3.h',
                     'utils.h','sincos.h','bodies.h','contact.h'):
            text = (source / name).read_text()
            # Only host diagnostics and the two integration accumulator types differ from the native headers.
            text = text.replace('std::cerr','preview_diagnostic').replace('std::cout','preview_diagnostic')
            if name == 'gen_roche.h':
                if text.count('using real = long double;') != 2:
                    raise ValueError('Unrecognized PHOEBE Roche integration source')
                text = text.replace('using real = long double;', 'using real = double;')
            (headers / name).write_text(text)
        subprocess.run([args.cxx, '--target=wasm32-wasi', f'--sysroot={sysroot}', f'-fuse-ld={llvm}/bin/wasm-ld',
            '-nostdinc++','-isystem',str(llvm/'include/wasm32-wasi/c++/v1'),'-nostdlib','-O3','-std=c++17',
            '-fno-exceptions','-fno-rtti','-msimd128','-ffp-contract=off',f'-I{headers}',str(HERE/'kernel.cpp'),
            '-Wl,--no-entry,--strip-all,--export-memory',*[f'-Wl,--export={name}' for name in exports],
            f'-L{sysroot}/lib/wasm32-wasi','-lc','-lm',str(llvm/'lib/clang/21/lib/wasi/libclang_rt.builtins-wasm32.a'),
            '-o',str(output)],check=True)


if __name__ == '__main__':
    main()
