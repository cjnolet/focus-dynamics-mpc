"""One fixed public-normalized whole-ms attack AND release law on E056."""
from pathlib import Path
import ast, datetime, difflib, hashlib, json, shutil, subprocess, sys
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parent
P = L.parent
S = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v, indent=2, allow_nan=False) + '\n')
assert not (L / 'PLAN-FREEZE.json').exists()
assert shutil.disk_usage(L).free >= 4 * 1024**3
for p in [L/'prepare.py', L/'run.py', L/'engineering.py', P/'SCORER.py', P/'common.py']:
    ast.parse(p.read_text())
json.dumps({'zero': 0., 'undefined': None, 'pass': True}, allow_nan=False)
B = read(P/'BASELINE.json')
for p, h in B['source_pins'].items():
    assert sha(p) == h, p
original = (S/'include/focus/dynamics.hpp').read_text()
before = '''        const float at=value-1.f;const auto index=std::size_t(at);const auto next=std::min(std::size_t(399),index+1);const float t=at-float(index);
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][index]+t*(attackTable[b][next]-attackTable[b][index]);
            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);
        }
'''
after = '''        const double normalized=double(float(std::log(double(value))/std::log(400.)));
        const double physical=std::exp(normalized*std::log(400.));
        const auto index=std::size_t(std::clamp(std::floor(physical+.5),1.,400.))-1;
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][index];
            releaseCoeff[b]=releaseTable[b][index];
        }
'''
assert original.count(before) == 1
candidate = original.replace(before, after)
old = L.parent.parent/'parallel10/06-speed-quantization/nearest_public_normalized/source/include/focus/dynamics.hpp'
assert after in old.read_text(), 'Exact old mapping reconstruction must match'
source = L/'candidate'
(source/'include/focus').mkdir(parents=True, exist_ok=True)
for p in (S/'include/focus').glob('*.hpp'):
    shutil.copyfile(p, source/'include/focus'/p.name)
(source/'include/focus/dynamics.hpp').write_text(candidate)
(L/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
wrapper = (S/'tools/core_stream.cpp').read_text()
for ret, name in [('void*', 'new'), ('void', 'free'), ('int', 'latency'), ('void', 'reset'), ('void', 'process')]:
    needle = f'{ret} focus_core_{name}('
    assert wrapper.count(needle) == 1
    wrapper = wrapper.replace(needle, '__attribute__((visibility("default"))) ' + needle)
(L/'core_stream_hidden.cpp').write_text(wrapper)
flags = ['clang++', '-std=c++17', '-O3', '-fvisibility=hidden', '-fvisibility-inlines-hidden', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']
commands = []
for name, inc in [('baseline', S/'include'), ('candidate', source/'include')]:
    command = flags + ['-dynamiclib', '-I', str(inc), str(L/'core_stream_hidden.cpp'), '-o', str(L/('lib'+name+'.dylib'))]
    q = subprocess.run(command, capture_output=True, text=True)
    (L/(name+'-compile.stdout')).write_text(q.stdout)
    (L/(name+'-compile.stderr')).write_text(q.stderr)
    assert q.returncode == 0, q.stderr
    symbols = subprocess.check_output(['nm', '-gU', str(L/('lib'+name+'.dylib'))], text=True)
    (L/(name+'-nm.txt')).write_text(symbols)
    exported = sorted(line.split()[-1] for line in symbols.splitlines() if line.strip())
    assert exported == sorted('_focus_core_'+n for n in ['new','free','latency','reset','process']), exported
    commands.append(command)
command = flags + ['-I', str(source/'include'), str(L/'engineering.cpp'), '-o', str(L/'engineering')]
q = subprocess.run(command, capture_output=True, text=True)
(L/'engineering-compile.stdout').write_text(q.stdout)
(L/'engineering-compile.stderr').write_text(q.stderr)
assert q.returncode == 0, q.stderr
commands.append(command)
old_plan = read(L.parent.parent/'parallel10/06-speed-quantization/PLAN-FREEZE.json')
targets = old_plan['fixed26_order']
assert len(targets) == 26 and len(set(targets)) == 26
cases = {c['name']: c for c in B['cases']}
assert set(targets) <= set(cases)
panel = targets + [n for n in B['default_panel'] if n not in targets]
assert len(panel) == len(set(panel))
pins = {str(p): sha(p) for p in [P/'BASELINE.json', P/'SCORER.py', P/'common.py', L/'prepare.py', L/'run.py', L/'engineering.py', L/'engineering.cpp', L/'engineering', L/'candidate.patch', L/'core_stream_hidden.cpp', L/'libbaseline.dylib', L/'libcandidate.dylib', old, L.parent.parent/'parallel10/06-speed-quantization/REPORT.md', L.parent/'W088-speed-precision-discriminator/RESULT.json', L.parent/'W088-speed-precision-discriminator/PLAN-FREEZE.json']}
pins.update(B['source_pins'])
for p in sorted((source/'include').rglob('*.hpp')):
    pins[str(p)] = sha(p)
for c in B['cases']:
    for key in ['input', 'reference', 'baseline_output']:
        p = c[key]
        assert sha(p) == c[key+'_sha256'], (c['name'], key)
        pins[p] = c[key+'_sha256']
host = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
pins[str(host)] = sha(host)
plan = dict(
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    candidate='W090: BOTH attack and release nearest_public_normalized integer Speed on current E056 shelf',
    baseline_epoch=B['main_commit'], current_root_main_warning='Root a880 additionally contains 5315 QuickMatch guard/bank; integrate ONLY candidate.patch, never replace newer main dynamics.hpp/wrapper.',
    hypothesis='The E056 unity-state repair permits the exact older nearest-public-normalized table law without old late clip bursts, and a useful gain survives the full original protections.',
    equation='For clamped finite binary32 physical v: n=double(float(log(double(v))/log(400.))); s=exp(n*log(400.)); k=clamp(floor(s+.5),1,400)-1. attackCoeff[b]=attackTable[b][k]; releaseCoeff[b]=releaseTable[b][k].',
    public_precision='Exact old mapping: binary32 v and normalized roundtrip, binary64 log/exp, no tie epsilon; nominal1.5 recovers1.4999999854719226,2.5→2.4999999016252765,3.5→3.4999999942292841. Only representable operations define rounding; no universal true-half vendor tie claim.',
    preserved='Original p.speed and desiredSpeed cache remain physical binary32; no parameter/readback/GUI/state/UID/387-ID/version/latency/FIFO change. Only coefficient indices differ. Current E056 shelf and all other headers retained bytewise.',
    no_calibration_or_fallback=True, no_candidate_audio_yet=True,
    target_cases=targets, panel=panel, panel_count=len(panel), default19=B['default_panel'],
    target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01),
    gates=dict(primary='Target26 meanABS and meanRR each improve >=1%; meanpeak nonincrease +1e-8.', strict='Retain all baseline RR<=1e-4 AND peak<=1e-4 passes.', material='Per-record RR/peak delta<=max(.001,.05*baseline)+1e-10RR/1e-8peak.', clips='No per-case increase absY>=.989999 while absRef<.9; also retain legacy.99.', means='Panel, root248 and every available original nested group ABS/RR nonincrease+1e-10,peak+1e-8.', zeros='Preserve zero/undefined/floored flags and all original aliases/windows.'),
    execution='Before candidate scientific output: compiled integer/domain/map checks; own hidden baseline CAPI matches all26 cached outputs bitwise and all scalar records exactly; synthetic finite/reset/block/API/onset checks. Then fixed26+default19 union, raw128 at original bounds, freshCore perstream, no newpriming/alignment/fits. Conditional remaining248 only if panel and target pass; finish panel after sonic failure unless nonfinite. Stop with no alternative law.',
    engineering='Six rates8/44.1/48/88.2/96/192k x400integerSpeeds x16bands x2coefficients; 39901 .01ms domain grid +binary32 neighbors at every half; physical-cache retention; synthetic rates44.1/48/96k with integer/fractional/nonfinite/outofrange speed, reset, blocks1/37/128/511; first-signal neutral/bypass/compression onset atframe37 and API0. Hidden C++ exports exactly five CABI names verified bynm.',
    limits='Seen development only; no independent fresh/Waves/actual387/ARM/state/UI/hardware/listening acceptance. Broader release behavior above5 remains an unverified model assumption.',
    old_rejection='Old parallel10 BOTH-rounding laws remain rejected on main14090 with3new101302-sample clipbursts; this is a single predeclared rounding×E056 interaction.',
    commands=commands, pins=pins,
    library=str(L/'libcandidate.dylib'), out=str(L/'science'))
dump(L/'PLAN-FREEZE.json', plan)
print(json.dumps(dict(plan_sha256=sha(L/'PLAN-FREEZE.json'), panel=len(panel), pins=len(pins)), allow_nan=False), flush=True)
