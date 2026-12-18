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
payload = read(O / 'reference/capture-plan.json')
assert len(payload['cases']) == 10
for name in ['prepare.py', 'run_oracle.py', 'run_engineering.py', 'run_compatibility.py', 'finalize.py']:
    ast.parse((R / name).read_text())
json.dumps(dict(test=True, finite=0.0), allow_nan=False)
pins = {str(p): sha(p) for p in [
    R.parent / 'CHARTER.md', R.parent / 'BASELINE.json', R.parent / 'common.py',
    R.parent / 'SCORER.py', W10 / 'PLAN-FREEZE.json', W10 / 'REPORT.md',
    W10 / 'RESULT.json', W10 / 'candidate.patch', W10 / 'libcandidate.dylib',
    O / 'reference/capture-plan.json', O / 'RESULTS.json',
    R / 'target_latch_engineering.cpp', Path(__file__).resolve()]}
for c in payload['cases']:
    for p in [Path(c['input']), O / 'reference' / (c['name'] + '-reference.f32')]:
        pins[str(p)] = sha(p)
dump(R / 'PLAN-FREEZE.json', dict(
    complete=True, worker='W013', before_first_candidate_output=True,
    baseline_commit=baseline['main_commit'], source=str(SOURCE),
    hypothesis='Bypass latches every requested wetprocessor control target while all causal states keep running; requested Bypass and Mix stay live.',
    exact_model=dict(
        sanitization='Existing finite/clamp/quantization unchanged and applied before caching.',
        cache='Parameters heldWetParameters plus bool wetParametersValid. On first nonempty process OR requestedBypass=false, copy sanitized requested Parameters to cache. If requestedBypass=true replace local Parameters by cache then restore requestedBypass and requestedMix. First initialBypass thus caches first request, never defaults; zero-count returns before any mutation.',
        wet_controls=['threshold','auto_gain','output','speed','knee','priority','tilt','priority_freq','priority_type','priority_on_off'],
        wet_states='Existing threshold/knee smoothers, detector energy, shelf/filter state and speed/curve computations continue causally from cached targets. No detector freeze.',
        W010='Exact W010 continuous gain state toward active-only heldGainTarget, 20ms Mix state, bypass outputBlend=m*m, active outputBlend=m.',
        alpha='1-exp(-1/(sampleRate*.020))',
        output='y=clamp(x+outputBlend*(g*wet-x),-.99,.99)',
        reset='W010 reset plus heldWetParameters={} and wetParametersValid=false.',
        exclusions='No changed constants, nested ceiling, audioFIFO, staging, added latency, fitted parameters, or case-specific rule.'),
    selection='ONE fixed global candidate, no fallback; W007 and W010 remain rejected with original evidence retained.',
    order=dict(oracle_all10=[c['name'] for c in payload['cases']],
        compatibility='NonBypass exactE056; all10 neutral-oracle exactW010; synthetic variable-block/reset/zero-block/zeroalloc/API0 tests normal and ASanUBSan.',
        panel=baseline['default_panel'],
        conditional_all248='Only if oracle>=1percent ABS/RR improvement vsE056, engineering/compatibility pass, default19 zero strict/material/clip failures and nonincreasingmeans. Both48and96 are SEEN.',
        main_discriminator='fresh-knee09-limiting-mixed-guard-r96000 control3 simultaneously changes wetcontrols and Mix onBypass entry.'),
    gates=dict(strict='Retain RR AND peak<=1e-4 strict records.',
        material='Perrecord RR/peak increase<=max(.001,.05baseline)+1e-10RR/1e-8peak.',
        clipping='No increased percase COUNT absY>=.989999 with absRef<.9; retain.99.',
        means='Nonincreasing primary and all nested means within1e-10ABS/RR,1e-8peak.',
        useful='All10 oracle primary meanABS AND meanRR at least1percent lower than exactE056, nonincreasingpeak; no oracle strict/material/clip failures.',
        canonical_target='live-bypass-steps nonincreasing only; useful target is the external frozen oracle target, since canonical unchanged W010 baseline is documented.'),
    engineering='Existingcore/controls/stability plus prospective target_latch_engineering; normal+ASanUBSan. Oracle block1/37/128 parity. NonBypass baseline parity across all existing nonBypass cases in19panel plus synthetic controls.',
    no_reference_calls=True, candidate_audio_arrays_saved=0,
    limits='Seen development only; actual387/nativeFP/ARM/state/UI/hardware/listening/freshacceptance remainroot-owned.',
    pins=pins))
(R / 'source/include/focus').mkdir(parents=True)
for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
    shutil.copyfile(p, R / 'source/include/focus' / p.name)
p = R / 'source/include/focus/dynamics.hpp'
old = p.read_text()
w10 = (W10 / 'source/include/focus/dynamics.hpp').read_text()
new = w10
replacements = {
    'initialized=false;desiredSpeed=-1.f;curveValid=false;clock=0;':
        'initialized=false;desiredSpeed=-1.f;curveValid=false;clock=0;\n        heldWetParameters={};wetParametersValid=false;',
    'const float makeup=p.auto_gain?':
        'if(!wetParametersValid || !p.bypass) {heldWetParameters=p;wetParametersValid=true;}\n        if(p.bypass) {\n            const bool requestedBypass=p.bypass;const float requestedMix=p.mix;\n            p=heldWetParameters;p.bypass=requestedBypass;p.mix=requestedMix;\n        }\n        const float makeup=p.auto_gain?',
    'bool initialized=false,curveValid=false,curveEnabled=false;':
        'bool initialized=false,curveValid=false,curveEnabled=false;\n    Parameters heldWetParameters{};bool wetParametersValid=false;',
}
for a, b in replacements.items():
    assert new.count(a) == 1, a
    new = new.replace(a, b)
p.write_text(new)
(R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
    old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
flags = ['clang++', '-std=c++17', '-O3', '-isysroot',
    'SDKROOT', '-isystem',
    'SDKROOT/usr/include/c++/v1', '-I' + str(R / 'source/include')]
builds = [dict(name='libcandidate.dylib', argv=flags + ['-dynamiclib', str(SOURCE / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')])]
for name, file in [('core', SOURCE / 'tests/live_dynamics.cpp'), ('controls', SOURCE / 'tests/live_controls_observed.cpp'), ('stability', SOURCE / 'tests/live_stability.cpp'), ('latch-engineering', R / 'target_latch_engineering.cpp')]:
    for sanitized in [False, True]:
        n = name + ('-sanitized' if sanitized else '')
        builds.append(dict(name=n, argv=flags + (['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else []) + [str(file), '-o', str(R / n)]))
dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    no_fallback=True, plan_sha256=sha(R / 'PLAN-FREEZE.json'),
    source_pins={str(p): sha(p) for p in sorted((R / 'source/include/focus').glob('*.hpp'))},
    patch_sha256=sha(R / 'candidate.patch'), builds=builds))
for b in builds:
    r = subprocess.run(b['argv'], capture_output=True, text=True)
    (R / (b['name'] + '.compile.stdout')).write_text(r.stdout)
    (R / (b['name'] + '.compile.stderr')).write_text(r.stderr)
    assert r.returncode == 0, b['name']
dump(R / 'CANDIDATE-BUILDS.json', dict(complete=True, artifacts={b['name']: sha(R / b['name']) for b in builds}))
print('W013 frozen candidate and nine artifacts', flush=True)
