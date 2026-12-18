from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import SOURCE, read, sha, dump

assert shutil.disk_usage(R).free >= 4 * 1024**3
candidate = R / 'candidate'
candidate.mkdir()
shutil.copytree(SOURCE / 'include', candidate / 'include')
(candidate / 'tools').mkdir()
shutil.copy2(SOURCE / 'tools/core_stream.cpp', candidate / 'tools/core_stream.cpp')
p = candidate / 'include/focus/dynamics.hpp'
old = p.read_text()
old_smoothers = '''            // Live measured response starts on the event sample. These smoothers
            // update before audio and add no audio/control staging queue.
            gain+=(gainTarget-gain)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
'''
assert old.count(old_smoothers) == 1
new = old.replace(old_smoothers, '')
needle = '            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.\n'
insertion = '''            // W065 fixed geometric weighted-band Mix hypothesis. The original
            // gain/Mix clocks commute with the detector and update on this sample.
            gain+=(gainTarget-gain)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            const bool fullWet=blend==1.;
            const double master=(1.-blend)+blend*gain;
            const double weight=blend*gain/master;
            std::array<float,bands> effectiveBand{};
            for(std::size_t b=0;b<bands;++b)
                effectiveBand[b]=fullWet?bandGain[b]:float(std::pow(double(bandGain[b]),weight));
'''
assert new.count(needle) == 1
new = new.replace(needle, insertion + needle)
new = new.replace('sixthRoot(bandGain[r]/bandGain[edge])', 'sixthRoot(effectiveBand[r]/effectiveBand[edge])')
new = new.replace('wet[0]*=bandGain.back();wet[1]*=bandGain.back();',
                  'wet[0]*=effectiveBand.back();wet[1]*=effectiveBand.back();')
line = '            for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);'
assert new.count(line) == 1
new = new.replace(line, '''            for(std::size_t c=0;c<2;++c)output[c]=fullWet?
                std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99):
                std::clamp(master*wet[c],-.99,.99);''')
p.write_text(new)
(R / 'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
    fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))

sdk = 'SDKROOT'
flags = ['clang++', '-std=c++17', '-O3', '-isysroot', sdk, '-isystem', sdk + '/usr/include/c++/v1', '-I' + str(candidate / 'include')]
commands = [flags + ['-dynamiclib', str(candidate / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')],
            flags + [str(R / 'minimal.cpp'), '-o', str(R / 'minimal')]]
for i, argv in enumerate(commands):
    result = subprocess.run(argv, capture_output=True, text=True)
    (R / f'compile-{i}.stdout').write_text(result.stdout)
    (R / f'compile-{i}.stderr').write_text(result.stderr)
    assert result.returncode == 0, result.stderr

baseline = read(C / 'BASELINE.json')
targets = ['heldout-active-04-soft-high-shelf-r96000', 'heldout-active-06-priority-shape-events-r48000',
           'heldout-active-07-gain-mix-auto-events-r88200', 'adjust-mix-r48000', 'adjust-mix-r96000']
fast = [f'live-active-bus-hard-fast-r{rate}' for rate in [44100, 48000, 96000]]
panel = list(dict.fromkeys(baseline['default_panel'] + fast + targets))
assert len(panel) == 26 and len(set(targets)) == 5
cases = {c['name']: c for c in baseline['cases']}
assert set(panel) <= set(cases)
prior = [C / 'W060-mix-linearity/REPORT.md', C / 'W022-wet-state-homotopy/REPORT.md',
         C / 'W048-log-gain-ripple-smoothing/REPORT.md', C / 'W053-autogain-postblend/REPORT.md',
         C / 'W054-autogain-dry-routing/REPORT.md', C.parent / 'parallel20d/09-gain-placement/REPORT.md',
         C.parent / 'parallel20d/13-profile-geometry/REPORT.md']
dump(R / 'NOVELTY.json', dict(
    complete=True,
    equations='master=(1-b)+b*g; w=b*g/master; effectiveBand=float(pow(double(rawBand),w)); existing cascade and top gain; clip(master*wet). Exact b==1 rawBand and original output arithmetic.',
    distinction='W064 arithmetic interpolation uses 1+w*(rawBand-1); this uses geometric interpolation rawBand**w. W060 is an algebraic shared-wet discriminator. W048 is temporal log-gain smoothing, not Mix interpolation. Prior20d09 moves gain within the cascade but leaves band profile/Mix law unchanged. Prior20d13 changes Priority/Tilt profile, not Mix. W022 mixes two realizations; W053/54 relocate scalar master gains.',
    scope='No claim that text searches prove absence of all semantically equivalent prior code.',
    reviewed_reports={str(p): sha(p) for p in prior}))
pins = {str(p): sha(p) for p in [C / 'BASELINE.json', C / 'SCORER.py', C / 'common.py',
        C / 'libcurrent-main.dylib', R / 'prepare.py', R / 'minimal.cpp', R / 'minimal', R / 'run.py',
        R / 'candidate.patch', R / 'NOVELTY.json', R / 'libcandidate.dylib']}
pins.update({str(p): sha(p) for p in candidate.rglob('*') if p.is_file()})
for name in panel:
    c = cases[name]
    for key in ['input', 'reference', 'baseline_output']:
        assert sha(c[key]) == c[key + '_sha256']
        pins[c[key]] = c[key + '_sha256']
for p, h in baseline['source_pins'].items():
    assert sha(p) == h
    pins[p] = h
plan = dict(complete=True, worker='W065', experiment_count=1,
    hypothesis='A gain-normalized geometric interpolation of raw compression bands at partial Mix may resolve some nonlinear Mix/AutoGain shape behavior while preserving fullwet E056 exactly.',
    frozen_model=dict(gain_and_mix='Advance unchanged gain/blend one-poles before shelves on same event sample, independently of raw detector.',
      master='(1-b)+b*g, where g is existing smoothed combined manual+AutoGain amplitude; master is strictly positive for legal controls.',
      weight='b*g/master in [0,1]', effective_band='float(std::pow(double(rawBandGain),weight)) for b!=1; rawBandGain exactly for b==1',
      synthesis='Existing float adjacent-band ratio, SixthRoot and accepted E056 shelf cascade; multiply by effectiveBand.back().',
      output='b==1: exact original clamp(input+b*(g*wet-input),-.99,.99); otherwise clamp(master*wet,-.99,.99), no external dry sum.',
      raw_band_getters='Unchanged raw compression and reduction; effective bands are sample-local.',
      reset='All original reset values; b0 effective gains/master exactly1; no added state/FIFO/latency/queue/allocation.'),
    novelty='See NOVELTY.json; one fixed model, no training/sweep/fallback.',
    library=str(R / 'libcandidate.dylib'), out=str(R / 'score'), panel=panel, target_cases=targets,
    target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01),
    target_requirement='Five fixed whole-stream target means: >=1% ABS and RR reduction and nonincreasing peak; all unchanged per-record/clip/panel/nested-mean gates mandatory.',
    protocol='Unmodified immutable common.py/SCORER.py canonical raw128, fresh core/stream, original bounds/windows/aliases, no alignment/gain fit/priming/clipping exclusions. Baseline FP environment same as frozen common scorer; separate minimal scoped denormal mode is not claimed.',
    engineering='Before scientific outputs: six-rate finite/reset/domain/constant-band equations and unity; raw gain/getter invariance by independent output reconstruction; sample onset/API0; block partitions1/37/128; fullwet baseline uint32 equality including q2 and synthetic AG/manual/knees.',
    engineering_tolerance='Actual-process oracle exact for original identical arithmetic, geometric independent exp(log) within 2e-15 before float cast; static real-domain 1e-14; no new static identity stronger than wire law.',
    full248_condition='Run only after minimal engineering pass AND every fixed panel gate and target pass. No extended ARM/CPU/native audit after rejection.',
    limits='Research only; root main QuickMatch bank depends old routing. No automatic promotion/native copy. pow cost and MPC CPU uncertified; fresh/native387/state/UI/listening not covered.',
    diagnostic_full248=False, pins=pins)
for p in [R / 'prepare.py', R / 'run.py']:
    ast.parse(p.read_text())
json.dumps(dict(fixture=True, value=1.25, flags=[False, None]), allow_nan=False)
dump(R / 'PLAN-FREEZE.json', plan)
print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets))

