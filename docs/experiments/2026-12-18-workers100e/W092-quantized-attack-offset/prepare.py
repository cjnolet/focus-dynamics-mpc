from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import difflib
import shutil
import subprocess

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
from common import SOURCE, dump, read, sha

COMPILER = ['clang++', '-std=c++17', '-stdlib=libc++', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1']

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    for name in ['prepare.py', 'run.py', 'finalize.py']:
        ast.parse((R/name).read_text())
    source = (SOURCE/'include/focus/dynamics.hpp').read_text()
    rounded = (ROOT/'W089-rounded-attack-e056/candidate/include/focus/dynamics.hpp').read_text()
    old = '            attackCoeff[b]=attackTable[b][attackIndex];'
    assert rounded.count(old) == 1
    shutil.copy2(SOURCE/'tools/core_stream.cpp', R/'core_stream.cpp')
    (R/'core_host.cpp').write_text('#include <focus/dynamics.hpp>\n#pragma GCC visibility push(default)\n#include "core_stream.cpp"\n#pragma GCC visibility pop\n')
    builds = []
    arms = [('E056', -1.)] + [(f'D{i:02d}', i/8.) for i in range(17)]
    for name, delta in arms:
        assert shutil.disk_usage(R).free >= 4*1024**3
        folder = R/'trials'/name
        shutil.copytree(SOURCE/'include', folder/'include')
        changed = source if delta < 0 else rounded
        if delta > 0:
            expression = f'            attackCoeff[b]=float(1.-std::exp(-1./(double(sr)*(double(attackIndex+1)+{delta!r})*.001*double(timeFactor[b]))));'
            changed = rounded.replace(old, expression)
        (folder/'include/focus/dynamics.hpp').write_text(changed)
        patch = ''.join(difflib.unified_diff(source.splitlines(True), changed.splitlines(True),
                      fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
        (folder/'candidate.patch').write_text(patch)
        command = COMPILER + ['-O3', '-fvisibility=hidden', '-fvisibility-inlines-hidden', '-dynamiclib',
                             '-I'+str(folder/'include'), str(R/'core_host.cpp'), '-o', str(folder/'libcore.dylib')]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        (folder/'compile.stdout').write_text(result.stdout)
        (folder/'compile.stderr').write_text(result.stderr)
        assert result.returncode == 0, result.stderr
        nm = subprocess.check_output(['nm', '-gU', str(folder/'libcore.dylib')], text=True)
        (folder/'nm.txt').write_text(nm)
        assert {line.split()[-1] for line in nm.splitlines() if line.strip()} == {
            '_focus_core_new', '_focus_core_free', '_focus_core_latency', '_focus_core_reset', '_focus_core_process'}
        engineering = COMPILER + ['-O3', '-DW092_DELTA='+repr(delta), '-I'+str(folder/'include'),
                                  str(R/'engineering.cpp'), '-o', str(folder/'engineering')]
        result = subprocess.run(engineering, capture_output=True, text=True, timeout=120)
        (folder/'engineering-compile.stdout').write_text(result.stdout)
        (folder/'engineering-compile.stderr').write_text(result.stderr)
        assert result.returncode == 0, result.stderr
        differences = [str(p.relative_to(folder)) for p in sorted((folder/'include').rglob('*'))
                       if p.is_file() and sha(p) != sha(SOURCE/p.relative_to(folder))]
        assert differences == ([] if delta < 0 else ['include/focus/dynamics.hpp'])
        builds.append(dict(name=name, delta_ms=delta, library=str(folder/'libcore.dylib'),
                           library_sha256=sha(folder/'libcore.dylib'), source_differences=differences,
                           command=command, engineering_command=engineering, hidden_Cpp_exact_five_CABI=True))
    dump(R/'BUILD.json', dict(complete=True, builds=builds, scientific_outputs_started=False))
    primary = read(ROOT/'W089-rounded-attack-e056/PLAN-FREEZE.json')['primary26']
    fast = [f'live-active-bus-hard-fast-r{rate}' for rate in ['44100', '48000', '96000']]
    train = list(dict.fromkeys(primary + baseline['default_panel'] + fast))
    assert len(train) == 46 and len(primary) == 26 and len(fast) == 3
    intersections = {name: [n for n in ns if n in train] for name, ns in baseline['groups'].items()}
    intersections = {name: ns for name, ns in intersections.items() if ns}
    reviewed = [ROOT/'CHARTER.md', ROOT/'DISPATCH-NOTES.md', ROOT/'common.py', ROOT/'SCORER.py', ROOT/'BASELINE.json',
                ROOT/'W088-speed-precision-discriminator/REPORT.md', ROOT/'W089-rounded-attack-e056/REPORT.md',
                ROOT/'W089-rounded-attack-e056/RESULT.json', ROOT/'W089-rounded-attack-e056/PLAN-FREEZE.json',
                ROOT/'W090-rounded-speed-e056/REPORT.md', ROOT/'W015-attack-scale-calibration/REPORT.md',
                ROOT.parent/'parallel20d/CHARTER.md', ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md',
                Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    pins = {str(p): sha(p) for p in reviewed}
    pins.update(baseline['source_pins'])
    for name in ['prepare.py', 'run.py', 'finalize.py', 'engineering.cpp', 'core_host.cpp', 'core_stream.cpp', 'BUILD.json']:
        pins[str(R/name)] = sha(R/name)
    for p in sorted((R/'trials').rglob('*')):
        if p.is_file():
            pins[str(p)] = sha(p)
    for c in baseline['cases']:
        for k in ['input', 'reference', 'baseline_output']:
            pins[c[k]] = c[k+'_sha256']
    for name in train:
        p = ROOT/'W089-rounded-attack-e056/run/cases'/(name+'.json')
        if p.exists():
            pins[str(p)] = sha(p)
    dump(R/'PLAN-FREEZE.json', dict(complete=True, worker='W092', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), source_epoch=baseline['main_commit'],
        hypothesis='Joint nearest-public Speed quantization plus one fixed internal attack base offset corrects the inaccurate low-Speed anchor without global multiplicative slowing.',
        novelty='W088 identifies 1-4ms plateaus; W089 quantization alone worsens means; W015 global multiplication 2.29 helps fast but regresses other Speeds. This additive internal envelope time law is distinct; no audio lag or alignment is fitted.',
        model=dict(public_quantization='EXACT W089 n=double(float(log(double(value))/log(400.))); s=exp(n*log(400.)); q=clamp(floor(s+.5),1,400)',
                   tau_attack_seconds='(q + delta_ms)*.001*timeFactor[b]',
                   coefficient='delta0: EXACT W089 attackTable[b][q-1] path. delta>0: float(1-exp(-1/(double(sr)*(double(q)+delta_ms)*.001*double(timeFactor[b])))) once per changed physical Speed.',
                   release='UNCHANGED original binary32 physical Speed linear releaseTable interpolation',
                   controls='UNCHANGED p.speed, public readback, desiredSpeed cache, tables, all other headers/state; zero audio FIFO/allocation/intentional signal delay'),
        grid_ms=[i/8. for i in range(17)], order=[a[0] for a in arms], trials=builds,
        primary_speed26=primary, primary_fast3=fast, default19=baseline['default_panel'], train46=train,
        root_group_intersections=intersections,
        prospective_targets='Speed26 AND fast3 each >=1% lower meanABS and meanRR versus E056, with nonincreasing meanpeak (+1e-8).',
        hard_gates='ALL46 every strict record preserved, material delta <=max(.001,.05baseline)+1e-10RR/1e-8peak, both clipping counts nonincrease, finite/API0; nonincreasing meanABS/RR/peak for train46, default19 and EVERY nonempty root-group intersection (ABS/RR1e-10,peak1e-8). Primary targets mandatory.',
        objective='Among feasible trials minimize .5*(Speed26meanABS/E056Speed26meanABS + fast3meanABS/E056fast3meanABS). Equal normalized GROUP weight (not equal case weight). Exact objective ties choose earliest grid index.',
        selection='17 fixed evaluations, no optimization/fallback. Freeze chosen exact library/header/patch before remaining202 conditional FULL248. If none feasible: reject/no fallback/no reserved evaluation.',
        validation='Selected candidate only: complete FULL248 with immutable common SCORER and original all nested groups/gates. No reserved result used in selection. Root owns independent/fresh/native/ARM/state/UI acceptance.',
        controls='Own hidden E056 must reproduce46 cached outputs uint32+scalars exactly. Own delta0 source is byte-exact W089 and must reproduce saved44 raw hashes+scalars; remaining2 direct old-W089 render exact; every actual-integer control delta0 output equals E056.',
        engineering='Each arm: coefficient/domain/cache/reset, fixed-vs-irregular blocks, neutral/bypass equality, input-relative first signal/API0; recurrence closed form against binary32 coefficient with 32eps*(n+1) absolute bound; 80digit Decimal sparse formula on q/delta/factor for offsets (E056 interpolation checked in C++).',
        analytical_domain='sr>=8000, q>=1, delta>=0, timeFactor>=1 => tau>0 finite,0<c<1. Original release convex interpolation remains in(0,1). E+=(x-E)c is a convex stable one-stage envelope. Offset is an ODE time constant; causal analysis/filter phase is never treated as host delay.',
        protocol='Fresh core perstream, original raw128 shortened only at original bounds. No per-case gain/time/phase fit, alignment, extra reset/priming, resampling or clipped omission. <=2jobs;4GiBfree guard. No Waves/Git/device/subagents.',
        storage='One case/arm in memory; scalar JSON only; discard ALL candidate audio immediately after scoring. No dense vectors saved.',
        integration_warning='Future minimal accepted patch MUST preserve main5315 QuickMatch and387wrapper; never transplant epoch header. No production changes in W092.', pins=pins))
    print('PLAN_FROZEN', sha(R/'PLAN-FREEZE.json'), 'train', len(train), 'offsets', 17, flush=True)

if __name__ == '__main__':
    main()
