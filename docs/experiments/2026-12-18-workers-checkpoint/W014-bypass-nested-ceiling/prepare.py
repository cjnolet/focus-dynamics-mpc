from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import difflib
import shutil
import subprocess

R = Path(__file__).resolve().parent
W10 = R.parent / 'W010-bypass-gain-clock'
O = R.parent / 'oracle01-bypass'
assert shutil.disk_usage(R).free >= 4 * 1024**3
baseline = read(R.parent / 'BASELINE.json')
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
for p, h in read(W10 / 'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p) == h, p
payload = read(O / 'reference/capture-plan.json')
assert len(payload['cases']) == 10
assert len(baseline['default_panel']) == 19
pins = {str(p): sha(p) for p in [
    R.parent / 'CHARTER.md', R.parent / 'BASELINE.json', R.parent / 'common.py',
    R.parent / 'SCORER.py', W10 / 'REPORT.md', W10 / 'RESULT.json',
    W10 / 'candidate.patch', W10 / 'CANDIDATE-FREEZE.json',
    O / 'reference/capture-plan.json', O / 'RESULTS.json',
    R.parent.parent / 'parallel20c/13-wet-limiter-routing/candidate.patch',
    Path(__file__).resolve(), R / 'run_science.py', R / 'run_engineering.py',
    R / 'routing_formula.cpp']}
for c in payload['cases']:
    for p in [Path(c['input']), O / 'reference' / (c['name'] + '-reference.f32')]:
        pins[str(p)] = sha(p)
for p in R.glob('*.py'):
    ast.parse(p.read_text())
json.dumps(dict(finite=0.0, valid=True), allow_nan=False)
dump(R / 'PLAN-FREEZE.json', dict(
    complete=True, worker='W014', before_first_candidate_output=True,
    baseline_commit=baseline['main_commit'], readonly_source=str(SOURCE),
    hypothesis='The effective bypass m-squared law is two blend applications with a hard ceiling between them.',
    exact_model=dict(
        inherited='EXACT W010 final gain TARGET latch and continuously running gain state; all W010 reset/control/DSP state updates retained.',
        gain_target='heldGainTarget starts1; only requested active process entry replaces it with existing amplitudeFromDb(Output+AutoGain makeup).',
        gain_state='gain += (heldGainTarget-gain)*controlSmoothing every sample.',
        blend_state='blend += ((requestedBypass?0:requestedMix*.01)-blend)*controlSmoothing every sample; existing initialized-bypass blend0 retained.',
        alpha='controlSmoothing=1-exp(-1/(sampleRate*.020)); no constant changes.',
        requested_bypass='a=clamp(input+blend*(gain*wet-input),-.99,.99); output=clamp(input+blend*(a-input),-.99,.99).',
        requested_active='EXACT current expression output=clamp(input+blend*(gain*wet-input),-.99,.99).',
        unchanged='No other wet-control latch, changed target, coefficient, blend time, skipped frame, audioFIFO, delay, staging or allocation.'),
    distinct_from_old20c13='20c13 clipped gain*wet globally BEFORE a single Mix blend, including active output. W014 clips AFTER the first blend, and applies a second blend only during requestedBypass. Active expression remains current; W010 gain-target and clock policy is retained.',
    no_sweep_or_fallback=True,
    data_status='All10 oracle01 mechanism streams and canonical248 are now SEEN DEVELOPMENT; no new reference acceptance.',
    execution_order=dict(mechanism=[c['name'] for c in payload['cases']],
        canonical_initial=baseline['default_panel'],
        conditional248='Only when oracle10 gates and >=1percent fullmeanABS/RR improvement vsE056 pass AND default19 sharedSCORER gates pass. SharedSCORER target live-bypass-steps fractions0.',
        if_oracle_failure='Still score all default19 using frozen panel-only common scorer, never full248.',
        engineering='Independent closed-form unity-wet antiphase routing, block1/37/128/reset/CAPI0 normally and ASanUBSan; existing core/controls/stability normal+ASanUBSan; 10 mechanismstreams block1/37/128 and reset parity.'),
    primary_diagnostic=dict(case='fresh-knee09-limiting-mixed-guard-r96000',
        label='control-3-post20ms', bounds=[184992, 186912],
        purpose='First W010 strong-limiter entering-Bypass failure; inspect first, retain every record and clipping sample.'),
    gates=dict(strict='Every baseline RR AND peak<=1e-4 record retained.',
        material='RR/peak per-record increases<=max(.001,.05baseline)+1e-10RR/1e-8peak.',
        clipping='No case increased unexpected absY>=.989999 or legacy.99 count with absRef<.9.',
        means='Primary and available nested ABS/RR/peak nonincreasing within1e-10/1e-10/1e-8.',
        useful_oracle='10stream fullmeanABS AND RR reduced>=1percent vsE056.',
        canonical_target='live-bypass fullABS/RR/peak nonincreasing; min fractions0.'),
    protocol='Freshcore originalraw128 shortened only original control bounds; no alignment, gains, masks, resampling, added resets/priming or clippedsample exclusion. Engineering changes blocks/reset only in separate tests.',
    limits='No Waves/reference loads, native387/ARM/UI/state/hardware/listening tests, production/Git/device changes or candidateaudio files.',
    candidate_audio_arrays_saved=0, pins=pins))

(R / 'source/include/focus').mkdir(parents=True)
for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
    shutil.copyfile(p, R / 'source/include/focus' / p.name)
p = R / 'source/include/focus/dynamics.hpp'
old = p.read_text()
w10 = (W10 / 'source/include/focus/dynamics.hpp').read_text()
needle = 'for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+outputBlend*(gain*wet[c]-input[c]),-.99,.99);'
assert w10.count(needle) == 1
replacement = '''for(std::size_t c=0;c<2;++c) {
                const double first=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);
                output[c]=p.bypass?std::clamp(input[c]+blend*(first-input[c]),-.99,.99):first;
            }'''
new = w10.replace('            const double outputBlend=p.bypass?blend*blend:blend;\n', '').replace(needle, replacement)
p.write_text(new)
for q in (R / 'source/include/focus').glob('*.hpp'):
    if q.name != 'dynamics.hpp':
        assert sha(q) == sha(SOURCE / 'include/focus' / q.name)
(R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
    old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
(R / 'from-W010.patch').write_text(''.join(difflib.unified_diff(
    w10.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
flags = ['clang++', '-std=c++17', '-O3', '-isysroot',
    'SDKROOT', '-isystem',
    'SDKROOT/usr/include/c++/v1', '-I' + str(R / 'source/include')]
builds = [dict(name='libcandidate.dylib', argv=flags + ['-dynamiclib', str(SOURCE / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')])]
for name, file in [('core', 'live_dynamics.cpp'), ('controls', 'live_controls_observed.cpp'), ('stability', 'live_stability.cpp'), ('routing-formula', None)]:
    for sanitized in [False, True]:
        n = name + ('-sanitized' if sanitized else '')
        sources = [str(SOURCE / 'tests' / file)] if file else [str(R / 'routing_formula.cpp'), str(SOURCE / 'tools/core_stream.cpp')]
        builds.append(dict(name=n, argv=flags + (['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else []) + sources + ['-o', str(R / n)]))
dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    no_fallback=True, plan_sha256=sha(R / 'PLAN-FREEZE.json'),
    source_pins={str(p): sha(p) for p in sorted((R / 'source/include/focus').glob('*.hpp'))},
    patch_sha256=sha(R / 'candidate.patch'), from_w010_patch_sha256=sha(R / 'from-W010.patch'), builds=builds))
for b in builds:
    r = subprocess.run(b['argv'], capture_output=True, text=True)
    (R / (b['name'] + '.compile.stdout')).write_text(r.stdout)
    (R / (b['name'] + '.compile.stderr')).write_text(r.stderr)
    assert r.returncode == 0, b['name']
dump(R / 'CANDIDATE-BUILDS.json', dict(complete=True, artifacts={b['name']: sha(R / b['name']) for b in builds}))
dump(R / 'SCORER-PLAN.json', dict(library=str(R / 'libcandidate.dylib'), out=str(R / 'currentmain-scoring'),
    panel=baseline['default_panel'], target_cases=['live-bypass-steps-r48000'],
    target=dict(min_absolute_rms_fraction=0., min_relative_rms_fraction=0.),
    diagnostic_full248=False, pins={str(R / n): sha(R / n) for n in ['PLAN-FREEZE.json', 'CANDIDATE-FREEZE.json', 'CANDIDATE-BUILDS.json', 'libcandidate.dylib']}))
print('W014 frozen and compiled', flush=True)
