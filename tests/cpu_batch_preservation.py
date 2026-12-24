"""Focus control/observer recipe for exact callback-batching preservation; no vendor calls."""
import argparse
from pathlib import Path
import platform
import subprocess
from dsp_lab.cpp import compare_git_revision, get_include
from dsp_lab.provenance import write_json

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = 'f3a245b90fb8cdc9d8404067dffed02d28a3ab65'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', default=REFERENCE)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--compiler', default='c++')
    parser.add_argument('--optimization', choices=('O2', 'O3'), default='O3')
    parser.add_argument('--full', action='store_true', help='All sixteen rate/block combinations')
    args = parser.parse_args()
    flags = ['-std=c++17', '-'+args.optimization, '-fno-fast-math', '-ffp-contract=off']
    if 'clang' in subprocess.check_output([args.compiler, '--version'], text=True).lower():
        flags += ['-fdenormal-fp-math=ieee']
    if platform.system() == 'Darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags += ['-isystem', sdk+'/usr/include/c++/v1']
    rates = (44100, 48000, 96000, 192000)
    blocks = (1, 37, 128, 511)
    cases = [(r, b) for r in rates for b in blocks] if args.full else list(zip(rates, blocks))
    results = []
    for rate, block in cases:
        result = compare_git_revision(
            ROOT/'tests/cpu_batch_preservation_probe.cpp', ROOT, args.reference,
            source_paths=['include'], include_subdirs=['include'], extra_includes=[get_include()],
            compiler=args.compiler, flags=flags, arguments=[str(rate), str(block)], timeout=180)
        result.update(rate=rate, block=block)
        results.append(result)
        print(rate, block, 'PASS' if result['equal'] else 'FAIL', flush=True)
    exact = all(r['equal'] for r in results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, {'reference': args.reference, 'all_exact': exact,
                            'output_policy': 'Common physical gain range [-30,+12] dB; current-only endpoints/clamps tested separately',
                            'offset': 0, 'gain_delay_fit': False, 'comparisons': results})
    return 0 if exact else 1


if __name__ == '__main__':
    raise SystemExit(main())
