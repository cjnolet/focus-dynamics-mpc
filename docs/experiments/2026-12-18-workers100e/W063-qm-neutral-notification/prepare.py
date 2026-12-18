from pathlib import Path
import ast, datetime, difflib, hashlib, json, shutil

R = Path(__file__).resolve().parent
B = R.parent
MAIN = Path('PRIVATE-WORKTREES/focus-quickmatch-history/focus-dynamics-mpc')
W57 = B / 'W057-qm-unused-loss-optimization'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not (R / 'PLAN-FREEZE.json').exists()
assert shutil.disk_usage(R).free > 4 * 1024**3
for path in R.glob('*.py'):
    ast.parse(path.read_text())
old = (MAIN / 'include/focus/dynamics.hpp').read_text()
assert sha(MAIN / 'include/focus/dynamics.hpp') == '09c1ac073dc414636a7048c2504f7dbc743ae92281af552cd4ff1dbac774f149'
replacements = [
    ('        virtualGain.fill(1.);virtualPower.fill(0.);',
     '        virtualGain.fill(1.);virtualPower.fill(0.);\n        processedOutput=std::numeric_limits<float>::quiet_NaN();'),
    ('        const double output=20.*std::log10(a)-double(makeup);',
     '''        // Preserve a settled, already matched Output at float precision.
        // One float amplitude ulp changes power by at most 2e+e^2. This also
        // covers the SDK's normalized/plain zero-dB roundtrip. The requested
        // Output must have been processed and its effective gain must have
        // settled; an earlier equal-power history cannot approve a new knob.
        constexpr double e=std::numeric_limits<float>::epsilon();
        constexpr double powerRoundoff=2.*e+e*e;
        if(p.output==processedOutput && float(gain)==amplitudeFromDb(p.output+makeup) &&
           std::abs(outputPower-inputPower)<=powerRoundoff*std::max(inputPower,outputPower))return;
        const double output=20.*std::log10(a)-double(makeup);'''),
    ('        p.output=std::clamp(finite(p.output,0.f),-30.f,24.f);',
     '        p.output=std::clamp(finite(p.output,0.f),-30.f,24.f);\n        processedOutput=p.output;'),
    ('    float virtualMakeup=std::numeric_limits<float>::quiet_NaN();',
     '    float virtualMakeup=std::numeric_limits<float>::quiet_NaN();\n    float processedOutput=std::numeric_limits<float>::quiet_NaN();'),
]
new = old
for before, after in replacements:
    assert new.count(before) == 1, before
    new = new.replace(before, after)
shutil.copytree(MAIN / 'include', R / 'source/include')
(R / 'source/include/focus/dynamics.hpp').write_text(new)
wrapper = Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
(R / 'source' / wrapper.parent).mkdir(parents=True)
shutil.copyfile(MAIN / wrapper, R / 'source' / wrapper)
(R / 'source/tests').mkdir()
shutil.copyfile(MAIN / 'tests/quickmatch_notifications.cpp', R / 'source/tests/quickmatch_notifications.cpp')
shutil.copyfile(B / 'W058-qm-public-history-regression/tests/live_quickmatch.cpp', R / 'source/tests/live_quickmatch.cpp')
for name in ['engineering.cpp', 'host.cpp', 'acceptance.cpp', 'cases.hpp', 'native75.cpp']:
    shutil.copyfile(W57 / name, R / name)
(R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
    old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
pins = list((R / 'source').rglob('*')) + [p for p in R.glob('*.py')] + [R / 'focused_neutral.cpp']
pins += [W57 / 'run.py', W57 / 'NEW32-EXACT.json', W57 / 'new32-native.stdout', W57 / 'new32-endpoints.stdout',
         W57 / 'native75-candidate.stdout', W57 / 'RESULT.json', B / 'W046-qm-always-bank-history/PLAN-FREEZE.json',
         B / 'W052-qm-bound-qualification/run.py', B / 'W058-qm-public-history-regression/candidate.json',
         MAIN / 'tests/quickmatch_notifications.cpp', MAIN / wrapper, MAIN / 'include/focus/dynamics.hpp']
pins += [R / n for n in ['engineering.cpp', 'host.cpp', 'acceptance.cpp', 'cases.hpp', 'native75.cpp']]
plan = dict(worker='W063', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    before_any_candidate_outputs=True, initial_failure_preserved='INITIAL-FAILURE.json',
    hypothesis='The fixed65-node bank interpolates between nonzero gain nodes at zero dB and spuriously changes a settled already-level-matched Output, causing an unwanted host Output notification.',
    new_model_count=1, exact_change=replacements,
    rule='After all original guards and analytic-validity checks, retain Output only when it equals the most recently processed sanitized Output, float(gain) equals the requested effective float amplitude target, and abs(Pout-Pin)<= (2*FLT_EPSILON+FLT_EPSILON^2)*max(Pin,Pout). Reset processedOutput to NaN. Otherwise bank selection is unchanged.',
    numerical_basis='For one binary32 amplitude ULP e around unit gain, |(1+e)^2-1|=2e+e^2. The 300ms nonnegative EMA cannot amplify this relative power bound. This is a representation-scale no-op bound, about1.04e-6dB, not a fitted matching tolerance. No parameter or constant sweep.',
    order=['Compile and seal before candidate run', 'Unchanged existing32 actualSDK notification ownership cases normal+ASanUBSan',
           'Focused24 neutral and120 requested/history/reset checks normal+ASanUBSan; originalW057 must fail neutral',
           'Existing engineering7guards/6partition/64cells normal+ASanUBSan', 'W058 public72 recent/guards full regression normal+ASanUBSan exact saved JSON',
           'Conditional allW04672programs/216commands/96past+16endpoint streams exact; W052new32 actualSDK phases exact saved rows',
           'Conditional native75 actual387 controls+225commands+audio/state/notification exact saved W057 rows'],
    gates='Original existing32 SDK test is unmodified and must pass. New focused checks must pass. Every saved W058 public JSON, W04672program scalar command/audio record (excluding already deleted clip_loss), W05232endpoint/native row and W057native75 row must remain exact; all original finite/reset/partition/allocation/guard/API0 tests pass. Failure means reject this sole candidate, no revision/tuning.',
    unused248='Conditional unnecessary if exact source review proves sole audio-process change writes processedOutput, read only by quickMatch; no process/audio/control arithmetic or counterfactual bank arithmetic changes. Root can broaden; no duplicate corpus will be made.',
    include_correction='W052 source compiled quoted wrapper-relative dynamics.hpp in focus-quickmatch-notifications checkout; its -I candidate did not select candidate DSP for notification ownership. Original claim retained; direct SDK test now physically stages candidate header at relative path.',
    limits='Development integration correction only; no vendor/fresh sonic/perceptual/hardwareCPU claim. No Waves/device/Git/production edits/subagents/audio files.',
    max_jobs=2, free_guard_bytes=4*1024**3,
    pins={str(p): sha(p) for p in pins if p.is_file()})
(R / 'PLAN-FREEZE.json').write_text(json.dumps(plan, indent=2, allow_nan=False) + '\n')
print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'candidate', sha(R / 'source/include/focus/dynamics.hpp'))
