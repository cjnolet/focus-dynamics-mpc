from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, importlib.util, json, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, x):
    with Path(p).open('x') as f:
        f.write(json.dumps(x, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(ROOT / 'BASELINE.json')
    for path, expected in baseline['source_pins'].items():
        assert sha(path) == expected, path
    by = {c['name']: c for c in baseline['cases']}
    train = ['cold-repro01-soft-auto-r44100', 'cold-repro02-soft-manual-r48000',
             'heldout-active-05-threshold-speed-events-r44100', 'adjust-threshold-r48000']
    target = ['guard-auto-hard-r088200', 'new-reset08-strong-limiting-mix-output-r96000',
              'fresh-knee09-limiting-mixed-guard-r96000', 'guard-auto-soft-r192000',
              'live-active-bus-hard-fast-r44100', 'live-active-bus-hard-fast-r48000',
              'live-active-bus-hard-fast-r96000']
    panel = list(baseline['default_panel'])
    for name in target:
        if name not in panel:
            panel.append(name)
    assert len(train) == len(set(train)) == 4 and not set(train).intersection(panel)
    assert set(target).issubset(panel) and len(panel) == 21
    selection = []
    for name in train:
        c = by[name]
        x = np.load(c['input'], allow_pickle=False)
        first = np.flatnonzero(np.any(x != 0., axis=1))
        assert len(first) and first[0] == 0
        thresholds = [p['threshold'] for p in c['process_controls']]
        assert len(set(thresholds)) > 1
        selection.append(dict(name=name, rate=c['rate'], frames=c['frames'], input_onset=0,
                              thresholds=thresholds, bounds=c['bounds'],
                              input_sha256=sha(c['input']),
                              selected_using='Input/control metadata only; no reference output or loss used.'))
    prototype = R / 'prototype'
    prototype.mkdir()
    shutil.copytree(SOURCE / 'include', prototype / 'include')
    header = prototype / 'include/focus/dynamics.hpp'
    original = header.read_text()
    text = original
    needle = 'const double minimumGain=four*four;'
    assert text.count(needle) == 1
    header.write_text(text)
    cpp = R / 'prototype.cpp'
    cpp.write_text('#include "' + str(SOURCE / 'tools/core_stream.cpp') + '"\n')
    lib = R / 'libprototype.dylib'
    argv = ['clang++', '-std=c++17', '-O3', '-dynamiclib', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1',
            '-I' + str(prototype / 'include'), str(cpp), '-o', str(lib)]
    p = subprocess.run(argv, capture_output=True, text=True)
    (R / 'prototype-compile.stdout').write_text(p.stdout)
    (R / 'prototype-compile.stderr').write_text(p.stderr)
    assert p.returncode == 0
    (R / 'prototype.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),
        text.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    pins = {str(p): sha(p) for p in [Path(__file__).resolve(), ROOT / 'BASELINE.json',
             ROOT / 'common.py', ROOT / 'SCORER.py', cpp, lib, R / 'prototype.patch',
             R / 'run.py', R / 'engineering.cpp']}
    pins.update(baseline['source_pins'])
    for name in ['live_dynamics.cpp', 'live_controls_observed.cpp', 'live_stability.cpp']:
        p = SOURCE / 'tests' / name
        pins[str(p)] = sha(p)
    for c in baseline['cases']:
        for key in ['input', 'reference', 'baseline_output']:
            pins[c[key]] = sha(c[key])
    for p in (prototype / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    dump(R / 'INPUT-SELECTION.json', dict(complete=True, cases=selection,
        output_data_consulted_for_selection=False, source='BASELINE input/control fields only'))
    pins[str(R / 'INPUT-SELECTION.json')] = sha(R / 'INPUT-SELECTION.json')
    plan = dict(complete=True, worker='W006', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        hypothesis='One shared neutrality-floor exponent can improve fast/heavy waveform accuracy without changing other DSP laws or regressing protected cases.',
        baseline_commit=baseline['main_commit'],
        novelty='Prior threshold-dB and silence-clock studies retained floor power8. No prior global exponent calibration found in the published study reports.',
        model=dict(equation='minimumGain=A^p; A=unchanged20ms linear-amplitude Threshold smoother, reset1.',
                   parameter='One global double p in [1,16]. No per-case values.',
                   exact_baseline='At p==8 use existing sq=A*A;four=sq*sq;minimumGain=four*four arithmetic exactly.',
                   implementation='Compile one constant-exponent header/library per trial; retain every source/library. Copy the selected exact trial source/library as candidate, avoiding dynamic-to-constant compiler differences.',
                   scope='Only neutrality-floor expression changes. E056 shelf, detector, curve, gain, Mix, control clocks, wrappers and no-FIFO topology retained.'),
        training_cases=train, reserved_target_cases=target, reserved_panel=panel,
        training_objective='Arithmetic mean across four cases of full-array mean((candidate-reference)^2), double reduction, every original frame/channel retained.',
        optimizer=dict(method='Fixed golden-section minimization; unimodality is a heuristic, no global optimum claim.',
                       bounds=[1.,16.], evaluations=24,
                       order='p8 baseline, p1 endpoint, p16 endpoint; golden interior c,d then19 updates (<= chooses lower interval on ties).',
                       choose='Minimum observed loss including p8; retain p8 if best loss is not below baseline*(1-1e-12).',
                       identifiability='Report training loss range divided by baseline; <1e-5 is weak identification. No early adaptive budget change.'),
        candidate_freeze='After24training evaluations, freeze ONE selected constant header/library/patch and engineering executables before ANY reserved render. No after-failure fallback.',
        prospective_target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01,
                                reference='Seven reserved heavy/Hard-fast cases; peak mean nonincreasing.'),
        gates='Current baseline strict/material/clip/nested-mean rules. Complete fixed21 panel despite finite scientific failure; conditional248 only after engineering and target/regression pass.',
        engineering=dict(rates=[8000,44100,48000,88200,96000,192000],
                         tests='Threshold0 exact neutrality; reset/fresh identity; fixed/irregular block parity; finite legal-control stress; neutral input-relative onset/API0; original three Live C++ tests; normal+ASan/UBSan.',
                         static_proof='For A in[0,1],p in[1,16],0<=A^p<=1 and monotone inA; A=1 produces1 exactly. No new state, allocation or audio FIFO.',
                         veto='Any engineering failure bars248 extension; fixed21 diagnostic still completes through own common.py runner.'),
        protocol='Fresh core per stream, raw128 shortened only at frozen original bounds. No extra resets/priming/gain/time/phase fit/alignment/resampling/clipped-sample omissions.',
        storage='Casewise in-memory audio discarded after scoring; scalar traces/hashes only.',
        reference_calls=0, production_edits=0, device_actions=0, pins=pins)
    dump(R / 'PLAN-FREEZE.json', plan)
    print('W006_FROZEN', sha(R / 'PLAN-FREEZE.json'), len(panel), flush=True)

if __name__ == '__main__':
    for p in [Path(__file__).resolve(), R / 'run.py']:
        ast.parse(p.read_text())
    main()
