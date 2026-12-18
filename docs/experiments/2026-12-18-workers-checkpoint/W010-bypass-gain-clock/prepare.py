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
O = R.parent / 'oracle01-bypass'
W7 = R.parent / 'W007-bypass-model'
assert shutil.disk_usage(R).free >= 4 * 1024**3
baseline = read(R.parent / 'BASELINE.json')
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
payload = read(O / 'reference/capture-plan.json')
train = [c for c in payload['cases'] if c['rate'] == 48000]
reserve = [c for c in payload['cases'] if c['rate'] == 96000]
assert len(train) == len(reserve) == 5
descriptors = read(W7 / 'SEGMENT05-SOURCE-INDEPENDENT-DESCRIPTORS.json')
assert descriptors['reserved96k_not_read']
pins = {str(p): sha(p) for p in [
    R.parent / 'CHARTER.md', R.parent / 'BASELINE.json', R.parent / 'common.py',
    R.parent / 'SCORER.py', W7 / 'REPORT.md', W7 / 'RESULT.json',
    W7 / 'SEGMENT05-SOURCE-INDEPENDENT-DESCRIPTORS.json',
    O / 'reference/capture-plan.json', O / 'RESULTS.json', Path(__file__).resolve()]}
# Pin 48 kHz scientific media only here. Reserved sample media are not read/hash-loaded
# until the frozen conditional gate qualifies this one candidate.
for c in train:
    for p in [Path(c['input']), O / 'reference' / (c['name'] + '-reference.f32')]:
        pins[str(p)] = sha(p)
dump(R / 'PLAN-FREEZE.json', dict(
    complete=True, worker='W010', before_first_candidate_output=True,
    baseline_commit=baseline['main_commit'], source=str(SOURCE),
    new_hypothesis='Bypass freezes the final gain target, not the running final gain state.',
    derivation='W007 freezes gain itself. Descriptor segment03 is active at Output -15 for1116samples (23.25ms); segment04 bypass lasts1932samples (40.25ms) with no Output edit. Its visible negative transfer continues towarddry more slowly than a constant-gain Mix-square alone predicts. A target held at last active request permits the existing gain20ms clock tofinish during segment04, yet ignores Output changes made only whilebypassed in earlierlongbypass. This is causal evidence for a new target-latch test, not proof of vendor architecture.',
    exact_model=dict(alpha='1-exp(-1/(sampleRate*.020))',
        gain_target='A=existing amplitudeFromDb(Output+makeup); heldGainTarget initialized1 onreset; if active heldGainTarget=A at process entry, otherwise retain previous target',
        gain_state='g += alpha*(heldGainTarget-g) onEVERYsample, includingBypass',
        mix_state='m += alpha*((bypass?0:requestedMix*.01)-m); existing initializedbypass m=0 retained',
        output='effectiveMix = bypass ? m*m : m; y=clamp(x+effectiveMix*(g*wet-x),-.99,.99)',
        added_state='One scalar control target heldGainTarget; no audioFIFO, staging, allocation or delay',
        unchanged='Every other currentE056 DSP path, controls and reset policy'),
    selection='ExactlyONE globallydefined candidate, no calibration, sweeps or postresult fallback. W007 remainsrejected.',
    execution_order=dict(first=[c['name'] for c in train],
        conditional_reserved=[c['name'] for c in reserve],
        engineering='Existingcore,controls,stability normal+ASanUBSan; all5training streams block1/37/128 evenif sonicfailure; zeroAPIlatency/finite.',
        conditional_currentmain='SharedSCORER default19 then conditional248; target live-bypass-steps-r48000, >=1percent meanABS/RR reduction and nonincreasingpeak'),
    training_gates='Completeall5 48k, all375 full/named records. Preserveall strict; no material RR/peak increase over max(.001,.05baseline)+1e-10RR/1e-8peak; no percase increasedunexpectedclipcounts(.989999and.99); nonincreasingprimarymeans within1e-10ABS/RR,1e-8peak; >=1percent reduction in fullmeanABS AND RR versuscurrentE056.',
    conditional_gate='Load96k samples onlyifall48k gatespass. Reserved5 mustmeetidenticalgates; then allengineering mustpass before sharedSCORER; default19 mustpassitsfrozengates beforefull248. These are seendevelopment/mechanismreserved data, notnewindependentfreshacceptance.',
    no_reference_calls=True, candidate_audio_arrays_saved=0,
    fp_scope='MatchoriginalW007 nominal CAPI/oracle protocol; blockparity explicitlytested. Actualnative387/ARM/ScopedDenormalsOff/state/UI/hardware/listening acceptance remainsroot-owned.',
    pins=pins))

(R / 'source/include/focus').mkdir(parents=True)
for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
    shutil.copyfile(p, R / 'source/include/focus' / p.name)
p = R / 'source/include/focus/dynamics.hpp'
old = p.read_text()
replacements = {
    'inputPower=outputPower=0.;gain=blend=1.;': 'inputPower=outputPower=0.;gain=blend=heldGainTarget=1.;',
    'const double gainTarget=amplitudeFromDb(p.output+makeup);': 'const double gainTarget=amplitudeFromDb(p.output+makeup);\n        if(!p.bypass)heldGainTarget=gainTarget;',
    'gain+=(gainTarget-gain)*controlSmoothing;': 'gain+=(heldGainTarget-gain)*controlSmoothing;',
    'blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);': 'blend+=(blendTarget-blend)*controlSmoothing;\n            const double outputBlend=p.bypass?blend*blend:blend;',
    'input[c]+blend*(gain*wet[c]-input[c])': 'input[c]+outputBlend*(gain*wet[c]-input[c])',
    'double gain=1.,blend=1.,inputPower=0.,outputPower=0.;': 'double gain=1.,blend=1.,heldGainTarget=1.,inputPower=0.,outputPower=0.;',
}
new = old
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
for name, file in [('core', 'live_dynamics.cpp'), ('controls', 'live_controls_observed.cpp'), ('stability', 'live_stability.cpp')]:
    for sanitized in [False, True]:
        n = name + ('-sanitized' if sanitized else '')
        builds.append(dict(name=n, argv=flags + (['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else []) + [str(SOURCE / 'tests' / file), '-o', str(R / n)]))
dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    before_reserved96k=True, no_fallback=True, plan_sha256=sha(R / 'PLAN-FREEZE.json'),
    source_pins={str(p): sha(p) for p in sorted((R / 'source/include/focus').glob('*.hpp'))},
    patch_sha256=sha(R / 'candidate.patch'), builds=builds))
for b in builds:
    r = subprocess.run(b['argv'], capture_output=True, text=True)
    (R / (b['name'] + '.compile.stdout')).write_text(r.stdout)
    (R / (b['name'] + '.compile.stderr')).write_text(r.stderr)
    assert r.returncode == 0, b['name']
dump(R / 'CANDIDATE-BUILDS.json', dict(complete=True, artifacts={b['name']: sha(R / b['name']) for b in builds}))
print('Frozen one target-latch candidate and seven artifacts', flush=True)
