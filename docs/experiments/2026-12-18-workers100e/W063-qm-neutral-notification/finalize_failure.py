from pathlib import Path
import collections, hashlib, json
R = Path(__file__).resolve().parent
B = R.parent
W57 = B / 'W057-qm-unused-loss-optimization'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
read = lambda path: json.loads(Path(path).read_text())
def dump(path, value):
    with Path(path).open('x') as output:
        output.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
def lineRows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]
plan = read(R / 'PLAN-FREEZE.json')
for path, expected in plan['pins'].items():
    assert sha(path) == expected, path
for path, expected in read(R / 'BUILD-FREEZE.json')['pins'].items():
    assert sha(path) == expected, path
initial = {row['label']: row for row in read(R / 'INITIAL-FAILURE.json')}
assert initial['E056']['returncode'] == 0 and initial['W046']['returncode'] == initial['W057']['returncode'] == 1
assert initial['W046']['stdout'] == initial['W057']['stdout'] and 'kind=3' in initial['W046']['stdout']
assert read(R / 'INCLUDE-COVERAGE-CORRECTION.json')['original_SDK_test_unmodified']
assert read(R / 'original-focused-EXIT.json')['returncode'] == 1
for suffix in ['', '-sanitized']:
    assert read(R / ('notifications' + suffix + '-EXIT.json'))['returncode'] == 0
    focused = read(R / ('focused' + suffix + '.stdout'))
    assert focused['all_pass'] and all(focused[key] == 24 for key in ['neutral', 'unprocessed_requests', 'unsettled_requests', 'audible_mismatch', 'recent_output_history', 'reset'])
    assert read(R / ('engineering' + suffix + '.stdout'))['all_pass']
public = read(R / 'public.stdout')
assert public == read(R / 'public-sanitized.stdout') == read(B / 'W058-qm-public-history-regression/candidate.json')
assert public['all_pass'] and public['recent_checks'] == 72 and public['recent_failures'] == 0 and public['future_diagnostic_failures'] == 22
panel = read(R / 'W046-PANELS.json')
assert panel['all_exact'] and panel['cases'] == 72 and panel['clicks'] == 216
assert panel['endpoint_streams'] == 16 and panel['selected_output_past_streams'] == 96
assert len(panel['rows']) == 88 and all(row['exact'] and not row['mismatch_paths'] for row in panel['rows'])
assert lineRows(R / 'new32-endpoints.stdout') == lineRows(W57 / 'new32-endpoints.stdout')
assert lineRows(R / 'new32-native.stdout') == lineRows(W57 / 'new32-native.stdout')
old, new = read(W57 / 'native75-candidate.stdout'), read(R / 'native75.stdout')
differences = read(R / 'EXACT-REPLAY-DIFFERENCES.json')[-1]['differences']
assert len(differences) == 169 and old != new
assert old['metadata'] == new['metadata'] and len(new['metadata']) == 3 and new['case_count'] == 75
nativeGates = dict(
    actual_native_core_audio75=all(case['native_core_audio_exact'] and case['mismatched_channel_samples'] == 0 and case['maximum_absolute_error'] == 0 for case in new['cases']),
    state_reset_latency75=all(case['persistent_state_recall'] and case['state_load_reset_audio_exact'] and case['resume_reset_audio_exact'] and case['latency_zero'] for case in new['cases']),
    all225_control_guard_notification_checks=all(all(action[key] for key in ['output_control_parity', 'only_output_changed', 'button_reset_zero', 'requested_guard_preserved_output', 'output_notification_gate', 'reset_notification_exact_zero']) for case in new['cases'] for action in case['clicks']),
    metadata_exact=old['metadata'] == new['metadata'])
assert all(nativeGates.values())
byCase = collections.defaultdict(list)
for path, before, after in differences:
    byCase[int(path.split('/')[2])].append([path, before, after])
neutralCases, miscellaneous = [], []
for index, deltas in sorted(byCase.items()):
    before, after = old['cases'][index], new['cases'][index]
    neutral = before['kind'] == 'stationary' and not before['auto_gain'] and before['knee'] == 0
    if neutral:
        assert len(deltas) == 14
        assert all(action['output_before_db'] == action['output_after_db'] == 1.430511474609375e-06 and action['output_notifications'] == 0 for action in after['clicks'])
        assert all(abs(b['output_minus_input_rms_db']) < abs(a['output_minus_input_rms_db']) for a, b in zip(before['clicks'], after['clicks']))
        assert all(a['clipped_channel_samples'] == b['clipped_channel_samples'] for a, b in zip(before['clicks'], after['clicks']))
        neutralCases.append(dict(index=index, name=after['name'], differences=len(deltas),
            old_selected_output_db=before['clicks'][0]['output_after_db'], new_selected_output_db=after['clicks'][0]['output_after_db'],
            old_first_future_rms_error_db=before['clicks'][0]['output_minus_input_rms_db'], new_first_future_rms_error_db=after['clicks'][0]['output_minus_input_rms_db']))
    else:
        miscellaneous.append(dict(index=index, name=after['name'], differences=deltas))
assert len(neutralCases) == 12 and sum(row['differences'] for row in neutralCases) == 168
assert miscellaneous == [dict(index=66, name='guard-r48000-g3', differences=[['/cases/66/clicks/0/display_updates', 1, 2]])]
assert sum(a['full_output_fnv1a64'] == b['full_output_fnv1a64'] for a, b in zip(old['cases'], new['cases'])) == 63
assert all(read(R / 'SOURCE-USE-PROOF.json')['checks'].values())
assert read(R / 'INHERITED-DEPENDENCY-AUDIT.json')['all_pass']
bad = [str(path) for path in R.rglob('*') if path.is_file() and path.suffix.lower() in ['.wav', '.aif', '.aiff', '.flac', '.mp3', '.npy', '.f64', '.f32']]
assert not bad
dump(R / 'NATIVE75-DIAGNOSTIC-CLASSIFICATION.json', dict(complete=True, posthoc_diagnostic_only=True,
    does_not_change_frozen_gate=True, exact_replay_pass=False, differences=169, affected_cases=13,
    intended_neutral_cases=neutralCases, other_differences=miscellaneous, native_functional_gates=nativeGates,
    original_full_audio_hashes_retained_cases=63, changed_full_audio_hashes_cases=12,
    all36_changed_neutral_future_errors_closer_to_zero=True,
    maximum_new_neutral_future_error_db=max(abs(action['output_minus_input_rms_db']) for row in neutralCases for action in new['cases'][row['index']]['clicks']),
    no_gate_waiver_or_candidate_revision=True))
commands = sorted((read(path) for path in R.glob('*-EXIT.json')), key=lambda row: row['started_utc'])
result = dict(worker='W063', complete=True, setup_failure=False, qualification_failure=True,
    primary_target_pass=True, development_eligible=False, true_acceptance=False,
    verdict='REJECTED_FROZEN_UNCONDITIONAL_NATIVE75_EXACT_GATE', candidate_sha256=sha(R / 'source/include/focus/dynamics.hpp'),
    candidate_revision_count=0, original_actual_SDK_failure_preserved=True, original32_actual_SDK_normal_sanitized_pass=True,
    focused_checks_per_build=144, focused_original_W057_detected=True, engineering_normal_sanitized_pass=True,
    W058_public_normal_sanitized_saved_exact=True, W046_panel_all_exact=True,
    W046_programs=72, W046_commands=216, W046_past_streams=96, W046_endpoint_streams=16,
    W052_endpoints32_exact=True, W052_native32_exact=True, W052_commands=96,
    W057_native75_unconditionally_exact=False, native75_cases=75, native75_commands=225,
    native75_functional_gates=nativeGates, native75_compared_channel_samples=sum(case['compared_channel_samples'] for case in new['cases']),
    native75_differences=169, native75_changed_neutral_cases=12, native75_other_difference='guard-r48000-g3 click1 display_updates1to2',
    all_source_build_and_inherited_dependency_audits_pass=True,
    W052_notification_include_setup_error='Actual E056 header8cbee570 selected instead of claimed W046b251bfd; original report untouched.',
    no_retroactive_gate_waiver=True, unused248_run=False, unused248_reason=plan['unused248'],
    resource_protocol_exception='RESOURCE-PROTOCOL-NOTE.json', no_audio_files_or_arrays_saved=True,
    no_production_Git_device_Waves_subagent_changes=True, commands=commands,
    limits='This sole frozen epoch fails its unconditional exact replay gate, despite intended neutral corrections and passing actual functional checks. Root may independently define a new prospective qualification epoch for this identical source; no promotion is claimed here.')
dump(R / 'RESULT.json', result)
dump(R / 'SCALAR-SOURCE-AUDIT.json', dict(complete=True, all_facts_verified=True, verdict_is_failure=True,
    does_not_override_frozen_gate=True, original_failures_retained=True, command_audio_differences_retained=169,
    source_build_and_inherited_freeze_checks_pass=True, no_case_or_sample_omitted=True, no_new_audio_or_dense_array_files=True))
report = '''# W063: neutral Quick Match notification diagnosis and fixed-guard trial

**The primary neutral bug is fixed by the sole candidate, but this epoch is NOT qualified.** Its frozen gate required every saved native75 scalar/hash to remain exact. Twelve already-level-matched native cases now correctly preserve Output instead of applying the old bank nudge, and one unrelated live-worker display count differs. The unconditional gate therefore fails. `development_eligible=false`; no source promotion or gate waiver is claimed.

## Reproduced failure and minimal candidate

The original failing SDK case is `unchanged(rate=44100, mirror=false, kind=3)`: neutral Output moves from normalized `0.55555558204650879` to `0.55536985397338867`, physical `-0.010027885437011719 dB`. Exact W046 and W057 both reproduce it. E056 passes all 32 cases. The failures are preserved in `INITIAL-FAILURE.json`.

The fixed 65-node bank has no zero-dB node; its neighbors are -0.46875 and +0.375 dB. It interpolates amplitude with a power-derived fraction, which creates a small negative nudge on an already-level-matched stream. The SDK normalized/plain zero-dB roundtrip also leaves a tiny float gain offset, so recent input/output powers are not bit-equal and an exact-power guard cannot fix the SDK test.

The candidate adds one fixed no-op guard after all original guards and validity checks: passed Output must equal the most recently processed sanitized Output, the smoothed gain must round to the requested effective float amplitude target, and recent power difference must be at most `(2*FLT_EPSILON+FLT_EPSILON^2)*max(Pin,Pout)`. This is the power error of one float amplitude ULP, approximately 0.00000104 dB, rather than an audio matching tolerance. Reset clears the remembered Output to NaN. It was frozen before candidate output and never revised or tuned. The bank selector and all existing guards remain unchanged.

## Actual results

The original SDK notification test is byte-unmodified and passes all 32 cases normally and under ASan+UBSan. The focused test passes 24 neutral checks plus 120 new-request, unsettled-request, audible-mismatch, recent-Output-history and reset checks per build; it detects the original W057 failure. Existing engineering passes normally and under sanitizers: seven guards, six rate/partition comparisons, 64 interpolation cells, finite/reset/allocation checks and zero API latency.

W058 public results pass normally and under ASan+UBSan and exactly reproduce its saved JSON: all 72 recent checks pass, 24 reset/24 partition pairs and all guards pass, with the same 22 future-level diagnostic misses and clipping counts. W046's 72 programs/216 commands, 96 selected-Output past streams and 16 endpoint streams exactly reproduce saved state/commands/full-audio hashes, excluding only the already deleted `clip_loss` diagnostic as in W057. All W052 32 endpoint histories and 32 actual-native programs/96 commands exactly reproduce saved W057 rows, including 48,628,800 native/core channel samples.

The separately loaded actual 387-parameter native module passes its own 75 native/core audio comparisons with zero error over 103,608,300 channel samples, all 225 control/guard/notification checks, saved-state/reset behavior, and metadata/latency checks. It does **not** exactly equal saved W057:

- Twelve quiet stationary Hard-knee, Auto Gain Off cases (three rates × Mix35/100 × two patterns) account for 168 changed scalar/hash paths. All three clicks now preserve the original SDK-neutral `0.000001430511474609375 dB` instead of selecting approximately -0.00352943 dB at Mix35 or -0.01011479 dB at Mix100. The first unnecessary Output notification disappears; subsequent commands and audio hashes consequently differ. All 36 future RMS offsets move closer to zero, with maximum new absolute error below 0.000000979 dB. No clipping count changes.
- One remaining difference is `guard-r48000-g3`, first-click `display_updates: 1 -> 2`; its commands, audio, state, reset and notification gates remain unchanged. The wrapper's live worker also requests display updates, so this counter is timing-sensitive. This diagnosis does not waive the frozen exact gate.

All 169 differences remain in `EXACT-REPLAY-DIFFERENCES.json`; `NATIVE75-DIAGNOSTIC-CLASSIFICATION.json` is explicitly post-hoc diagnosis. The original runner assertion and logs remain in `EXECUTION-ERROR.json`. Root can independently define a new prospective qualification epoch for this identical source, including intended neutral no-op behavior and the display-counter limitation. This lane does not relabel its failed epoch a pass.

## W052 notification coverage correction

Compiler dependency output proves W052's notification-test compile selected its wrapper-relative E056 header `8cbee570...`, despite the candidate `-I` path, rather than W046 `b251bfd...`. The quoted wrapper-relative include takes precedence. Original W052 reports/results are untouched; this correction concerns that particular notification-test claim. W063 physically stages the unchanged test and wrapper with candidate DSP at the expected relative path, and retains both dependency proofs. Other separately staged native evidence is retained.

The audio `process` body is byte-identical after removing one float cache assignment, and that cache is read only by Quick Match. Selector, wrapper and other seven headers are unchanged. The unused-button248 render was omitted under the frozen source-proof condition; original W057 evidence remains. All 387 ordered IDs, 15 persistent controls, four programs, `FreqHeads`, `FQsg`, version505, statev2/8,944 bytes and zero API/first-signal latency are retained by the real SDK checks.

`candidate.patch` and `focused-regression.patch` are reviewable source artifacts, not accepted production changes. Source/build pins and 186 inherited dependency checks pass; no audio or dense array files were written. W046's original failed fixed numerical epoch and W052's replacement numerical review remain unchanged. No Waves, Git, production/shared worktree, device, install/restart, SDK-copy or subagent action occurred. No fresh sonic/perceptual, future-content equality or MPC CPU acceptance is claimed. Root owns full CTest integration and any further qualification.

`RESOURCE-PROTOCOL-NOTE.json` records one brief resource exception: a 0.155-second dependency-only preprocessor query overlapped both public regression runtimes. Scientific runner batches used at most two jobs; no performance or timing gate is claimed. The source/waveform/command results are unaffected.
'''
(R / 'REPORT.md').write_text(report)
dump(R / 'FINAL-PINS.json', dict(complete=True, all_writers_closed=True,
    pins={str(path): sha(path) for path in R.rglob('*') if path.is_file() and path.name != 'FINAL-PINS.json'}))
print('FINAL REJECTED EXACT GATE', sha(R / 'FINAL-PINS.json'))
