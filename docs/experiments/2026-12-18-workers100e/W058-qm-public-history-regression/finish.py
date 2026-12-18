"""Write the reviewable result after all frozen runs and the scalar audit stop."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import sys

R = Path(__file__).resolve().parent
read = lambda name: json.loads((R / name).read_text())
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
dump = lambda name, value: (R / name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
commands = read('EXECUTION.json')
assert len(commands) == 6
assert [x['returncode'] for x in commands] == [0, 1, 0, 0, 0, 0]
p = subprocess.run([sys.executable, str(R/'audit.py')], text=True, capture_output=True)
(R/'audit.stdout').write_text(p.stdout)
(R/'audit.stderr').write_text(p.stderr)
assert p.returncode == 0, p.stderr
a = read('SCALAR-AUDIT.json')
assert a['all_pass']
summary = a['summary']
normal = summary['candidate']
baseline = summary['baseline']
future_losses = []
for old, new in zip(read('baseline.json')['cases'], read('candidate.json')['cases']):
    for i, (x, y) in enumerate(zip(old['clicks'], new['clicks'])):
        if abs(x['future_error_db']) <= .1 < abs(y['future_error_db']):
            future_losses.append(dict(case=old['name'], rate=old['rate'], click=i+1,
                                      baseline_db=x['future_error_db'], candidate_db=y['future_error_db']))
result = dict(complete=True, worker='W058', verdict='PUBLIC_RECENT_HISTORY_REGRESSION_PASSES',
              scientific_failure=False, setup_failure=False, partial_coverage=False,
              development_eligible=True, true_acceptance=False, new_DSP_models=0,
              normal_and_ASan_UBSan_pass=True,
              exact_candidate_header_sha256='b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33',
              public_test_sha256=sha(R/'tests/live_quickmatch.cpp'), plan_sha256=sha(R/'PLAN-FREEZE.json'),
              summary=summary, independent_scalar_audit_pass=True,
              exact_normal_sanitized_public_JSON=True, endpoint_brackets=72,
              reset_pairs_per_run=24, irregular_pairs_per_run=24,
              non_Output_controls_preserved=True, all_non_Output_events_replayed=True,
              zero_reported_latency_and_event_sample_Output_response=True,
              E056_future_diagnostic_pass_losses=future_losses,
              future_guarantee=False, original_W046_failed_numerical_epoch_unchanged=True,
              qualified_W052_exact_candidate_used=True,
              no_Waves_SDK_Git_production_device_subagents=True,
              no_audio_files_or_dense_vectors=True,
              skipped=['full repository CTest integration is root-owned',
                       'no new native387/ARM/state/UI/hardware CPU/reference or listening validation'],
              artifacts=['tests/live_quickmatch.cpp','CMakeLists.patch','candidate.patch',
                         'PLAN-FREEZE.json','baseline.json','candidate.json','candidate-sanitized.json',
                         'SCALAR-AUDIT.json','EXECUTION.json'])
dump('RESULT.json', result)
report = f'''# W058 public Quick Match history regression

**The stronger public recent-level regression passes against exact qualified W046.** It detects {baseline['recent_failures']} of 72 measured recent failures in accepted E056, then passes all 72 with W046 normally and under ASan+UBSan. Maximum absolute recent error falls from {baseline['max_abs_recent_db']:.12g} dB to {normal['max_abs_recent_db']:.12g} dB. Normal and sanitized public JSON are identical. This qualifies the regression harness for root integration; it is not fresh sonic or vendor-button acceptance.

The plan/source were frozen before any output (`PLAN-FREEZE.json`, SHA256 `{sha(R/'PLAN-FREEZE.json')}`). No model was edited or tuned. The candidate header is exactly `b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33`; the seven remaining headers equal E056. W046's original failed fixed numerical epoch remains unchanged; W052's separately qualified epoch is the candidate context.

The source retains all four W039 fixtures and adds Threshold, Auto Gain, Knee+Threshold and joint Priority+Tilt+Mix histories, each 50/600 ms before the first click, at both 48/96 kHz. The new history signal is an indexwise stereo multitone bounded by .405/.36. All 72 legal-Output endpoint brackets were independently completed before the corresponding case's first button call. No case was dropped. The actual float32 Output is replayed constantly from reset through each original 5/7/9-second click, preserving the complete non-Output history. An independent raw-float stereo 300 ms power EMA supplies the +/-0.1 dB recent gate. Every clipped sample remains included.

All 24 reset and 24 irregular-partition full-audio float-bit hash/command pairs pass per candidate build. Raw 128-frame calls are shortened at every declared event, click and future-window boundary. Only Output may change on a click; finite/legal commands/audio, exact history-event occurrence, dry/bypass/silence/reset guards, unreachable high-endpoint guards, zero reported API latency and event-sample Output onset checks pass. Each generator uses only 128-frame stereo scratch arrays; no audio/sample-vector files or corpus are written.

Future errors remain diagnostic: candidate has {normal['future_diagnostic_failures']} of 72 +/-0.1 dB misses, maximum absolute {normal['max_abs_future_db']:.12g} dB. Both clipping thresholds and every signed error remain in the public JSON; E056 future pass losses: {len(future_losses)}. Recent matching does not guarantee later level equality. The independent standard-library scalar/source audit verifies all counts, brackets, pins, finite ranges, exact normal/sanitized outputs, exact baseline/candidate endpoint errors and no E056 recent pass loss. Baseline guards also retain their two unreachable-endpoint failures without aborting the measured panel.

`tests/live_quickmatch.cpp` is standalone. `CMakeLists.patch` adds exactly five lines; `candidate.patch` contains only the new test and those CMake lines, with no DSP/wrapper transplant. Commands/stdout/stderr and strict scalar JSON are retained. Full repository CTest integration, native387/ARM/state/UI, hardware CPU, reference and listening acceptance were outside this lane and remain root-owned. No Waves, SDK load/copy, Git, production/shared source, device or subagent action occurred. No setup correction or case/gate change was needed after freezing.
'''
(R/'REPORT.md').write_text(report)
for path, digest in read('PLAN-FREEZE.json')['pins'].items():
    assert sha(path) == digest, path
files = sorted(p for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json')
assert not any(p.suffix.lower() in {'.wav','.aif','.aiff','.flac','.mp3','.npy','.f64'} for p in files)
dump('FINAL-PINS.json', dict(writers_closed=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                           files={str(p.relative_to(R)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
print(json.dumps(dict(complete=True, baseline=baseline, candidate=normal,
                      result_sha256=sha(R/'RESULT.json'), final_pins_sha256=sha(R/'FINAL-PINS.json')), allow_nan=False))
