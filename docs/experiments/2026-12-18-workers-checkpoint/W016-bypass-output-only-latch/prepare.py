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
assert shutil.disk_usage(R).free >= 4 * 1024**3
baseline = read(R.parent / 'BASELINE.json')
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
payload = read(O / 'reference/capture-plan.json')
assert len(payload['cases']) == 10
c = next(c for c in baseline['cases'] if c['name'] == 'fresh-knee09-limiting-mixed-guard-r96000')
assert c['bounds'][3:5] == [128352, 184992]
assert c['process_controls'][3]['bypass'] and not c['process_controls'][4]['bypass']
assert c['process_controls'][2]['auto_gain'].strip() == 'Auto'
assert c['process_controls'][3]['auto_gain'].strip() == 'Manual'
assert c['process_controls'][4]['auto_gain'].strip() == 'Auto'
paths = [R.parent / n for n in ['CHARTER.md', 'BASELINE.json', 'common.py', 'SCORER.py']]
for name in ['W010-bypass-gain-clock', 'W013-bypass-wet-target-latch', 'W014-bypass-nested-ceiling']:
    for n in ['REPORT.md', 'RESULT.json', 'PLAN-FREEZE.json', 'candidate.patch']:
        p = R.parent / name / n
        if p.exists():
            paths.append(p)
paths += [O / 'reference/capture-plan.json', O / 'RESULTS.json']
paths += list(R.glob('*.py')) + list(R.glob('*.cpp'))
pins = {str(p): sha(p) for p in paths}
for c in payload['cases']:
    for p in [Path(c['input']), O / 'reference' / (c['name'] + '-reference.f32')]:
        pins[str(p)] = sha(p)
for p in R.glob('*.py'):
    ast.parse(p.read_text())
json.dumps(dict(test=True, finite=0.0), allow_nan=False)
dump(R / 'PLAN-FREEZE.json', dict(
    complete=True, worker='W016', before_first_candidate_output=True,
    baseline_commit=baseline['main_commit'], readonly_source=str(SOURCE),
    hypothesis='Bypass holds only the manual Output requested dB. AutoGain makeup remains derived from current requested Threshold/Knee/AutoGain, and the existing gain state follows their amplitude sum continuously.',
    exact_model=dict(
        held_output='One float heldOutputDb initialized0 onreset. After existing request sanitization, if requestedBypass=false set heldOutputDb=requestedOutput; otherwise retain. InitialBypass retains reset0dB, matching W010 unity manual target.',
        makeup='EXACT existing makeup=max(0, Hard?(-currentThreshold-14.4)/3.05:(-currentThreshold-2.4)/4.14) if currentAutoGain, else0; no wet-control latch.',
        gain_target='amplitudeFromDb(heldOutputDb+currentMakeup).',
        gain_state='gain+=(gainTarget-gain)*controlSmoothing EVERYsample, includingBypass.',
        blend='EXACT W010: blend+=( (bypass?0:requestedMix*.01)-blend)*controlSmoothing; outputBlend=bypass?blend*blend:blend; initialBypass blend0.',
        alpha='1-exp(-1/(sampleRate*.020)); unchanged coefficient.',
        output='EXACT W010 clamp(input+outputBlend*(gain*wet-input),-.99,.99).',
        unchanged='All other exactE056 controls/curves/envelope/filter state, no nested ceiling/newconstant/wetcontrollatch/audioFIFO/staging/allocation/delay.'),
    chronology_correction=dict(
        prior_reports='W010 REPORT.md and W013 PLAN-FREEZE describe frames184992..186912 as entry. Those frozen original reports remain untouched; that description is incorrect.',
        bypass_interval=[128352,184992], entry_requested_control_index=3, exit_requested_control_index=4,
        entry='At128352: active->Bypass; Auto->Manual; Output18.4->-5.6.',
        exit='At184992: Bypass->active; Manual->Auto; Output-5.6->21.7. control-3-post20ms184992..186912 is LEAVING bypass.',
        discriminator='W010 holds old Output+makeup through bypass; W016 retains Output18.4 but lets AutoGain makeup become0 during bypass, changing the gain state carried into the leave event.'),
    selection='ONE exact global model; no sweep/calibration/fallback; priorW010/W013/W014 failures retained.',
    order=dict(oracle_all10=[c['name'] for c in payload['cases']], default19=baseline['default_panel'],
        conditional_all248='Only after >=1percent oracle meanABS AND RR reduction vsE056, oracle unchanged strict/material/clip/means, engineering/compatibility pass, default19 unchanged strict/material/clip/means and live-bypass target fractions0.',
        oracle_fail='Still evaluate all default19 via prospective panel-only scorer; never full248.'),
    gates=dict(strict='Preserve every baseline strict RR AND peak<=1e-4.',
        material='Per-record RR/peak increase<=max(.001,.05baseline)+1e-10RR/1e-8peak.',
        clipping='No increased percase absY>=.989999 count with absRef<.9; retain legacy.99.',
        means='Primary/nested ABS/RR/peak nonincreasing within1e-10/1e-10/1e-8.',
        useful='All10 oracle meanABS AND RR >=1percent lower vsE056 plus nonincreasingpeak and all unchanged gates.',
        canonical='live-bypass-steps-r48000 minABSfraction0/minRRfraction0; oracle is external usefulgate.'),
    engineering='Existing core/controls/stability plus prospective output-latch algebra/blocks1,37,128,511/reset/fresh/initialBypass/zero-block/API0/process-reset-zeroalloc tests normally+ASanUBSan. All10 neutral oracle hashes exactW010 and blocks1/37 exact128. NonBypass default19 +8 procedural parity exactE056.',
    protocol='Freshcore/raw128 shortened only original bounds; no fitting/alignment/masks/reset/priming/resampling/clippedsample omission. Casewise candidateaudio discarded.',
    no_reference_calls=True, candidate_audio_arrays_saved=0,
    limits='Seen development only; root owns fresh/native387/ARM/state/UI/hardware/listening acceptance.', pins=pins))

(R / 'source/include/focus').mkdir(parents=True)
for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
    shutil.copyfile(p, R / 'source/include/focus' / p.name)
p = R / 'source/include/focus/dynamics.hpp'
old = p.read_text()
replacements = {
    'inputPower=outputPower=0.;gain=blend=1.;': 'inputPower=outputPower=0.;gain=blend=1.;heldOutputDb=0.f;',
    'const double gainTarget=amplitudeFromDb(p.output+makeup);': 'if(!p.bypass)heldOutputDb=p.output;\n        const double gainTarget=amplitudeFromDb(heldOutputDb+makeup);',
    'blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);': 'blend+=(blendTarget-blend)*controlSmoothing;\n            const double outputBlend=p.bypass?blend*blend:blend;',
    'input[c]+blend*(gain*wet[c]-input[c])': 'input[c]+outputBlend*(gain*wet[c]-input[c])',
    'double gain=1.,blend=1.,inputPower=0.,outputPower=0.;': 'float heldOutputDb=0.f;\n    double gain=1.,blend=1.,inputPower=0.,outputPower=0.;',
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
for name, file in [('core', SOURCE/'tests/live_dynamics.cpp'), ('controls', SOURCE/'tests/live_controls_observed.cpp'), ('stability', SOURCE/'tests/live_stability.cpp'), ('output-latch', R/'output_latch_engineering.cpp')]:
    for sanitized in [False, True]:
        n = name + ('-sanitized' if sanitized else '')
        builds.append(dict(name=n, argv=flags + (['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else []) + [str(file), '-o', str(R/n)]))
dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    plan_sha256=sha(R/'PLAN-FREEZE.json'), source_pins={str(p):sha(p) for p in sorted((R/'source/include/focus').glob('*.hpp'))},
    patch_sha256=sha(R/'candidate.patch'), builds=builds))
for b in builds:
    result = subprocess.run(b['argv'], capture_output=True, text=True)
    (R / (b['name']+'.compile.stdout')).write_text(result.stdout)
    (R / (b['name']+'.compile.stderr')).write_text(result.stderr)
    assert result.returncode == 0, b['name']
dump(R/'CANDIDATE-BUILDS.json', dict(complete=True, artifacts={b['name']:sha(R/b['name']) for b in builds}))
dump(R/'SCORER-PLAN.json', dict(library=str(R/'libcandidate.dylib'), out=str(R/'currentmain-scoring'),
    panel=baseline['default_panel'], target_cases=['live-bypass-steps-r48000'],
    target=dict(min_absolute_rms_fraction=0.,min_relative_rms_fraction=0.), diagnostic_full248=False,
    external_useful_target=dict(dependency=str(R/'ORACLE-RESULT.json'),requires_pass_gate=True,
        min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
    pins={str(R/n):sha(R/n) for n in ['PLAN-FREEZE.json','CANDIDATE-FREEZE.json','CANDIDATE-BUILDS.json','libcandidate.dylib','run_scoring.py']}))
print('Frozen and built one Output-only latch candidate', flush=True)
