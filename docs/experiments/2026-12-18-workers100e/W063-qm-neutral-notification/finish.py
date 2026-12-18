from pathlib import Path
import hashlib, json, math
R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
def dump(path, value):
    with Path(path).open('x') as output:
        output.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
result = read(R / 'RESULT.json')
assert result['complete'] and result['development_eligible']
initial = {row['label']: row for row in read(R / 'INITIAL-FAILURE.json')}
assert initial['E056']['returncode'] == 0
assert initial['W046']['returncode'] == initial['W057']['returncode'] == 1
assert 'kind=3' in initial['W046']['stdout'] and 'rate=44100' in initial['W046']['stdout']
assert initial['W046']['stdout'] == initial['W057']['stdout']
assert read(R / 'INCLUDE-COVERAGE-CORRECTION.json')['W052_actual_header_sha256'] == '8cbee5708597c534a8393ae0755dc18dc6525ba049437f6dd2af2dd242ef7855'
for name in ['focused', 'focused-sanitized']:
    value = read(R / (name + '.stdout'))
    assert value['all_pass'] and all(value[key] == 24 for key in ['neutral', 'unprocessed_requests', 'unsettled_requests', 'audible_mismatch', 'recent_output_history', 'reset'])
assert read(R / 'original-focused-EXIT.json')['returncode'] == 1
public = read(R / 'public.stdout')
assert public == read(R / 'public-sanitized.stdout') == read(R.parent / 'W058-qm-public-history-regression/candidate.json')
assert public['all_pass'] and public['recent_checks'] == 72 and public['recent_failures'] == 0
assert public['future_diagnostic_failures'] == 22
panels = read(R / 'W046-PANELS.json')
assert panels['all_exact'] and panels['cases'] == 72 and panels['clicks'] == 216
assert len(panels['rows']) == 88 and all(row['exact'] and not row['mismatch_paths'] for row in panels['rows'])
assert panels['endpoint_streams'] == 16 and panels['selected_output_past_streams'] == 96
for phase in ['endpoints', 'native']:
    rows = [json.loads(line) for line in (R / ('new32-' + phase + '.stdout')).read_text().splitlines()]
    old = [json.loads(line) for line in (R.parent / 'W057-qm-unused-loss-optimization' / ('new32-' + phase + '.stdout')).read_text().splitlines()]
    assert len(rows) == 32 and rows == old
native = read(R / 'native75.stdout')
assert native == read(R.parent / 'W057-qm-unused-loss-optimization/native75-candidate.stdout')
assert native['case_count'] == 75 and all(case['native_core_audio_exact'] and case['mismatched_channel_samples'] == 0 for case in native['cases'])
assert all(read(R / 'SOURCE-USE-PROOF.json')['checks'].values())
for path, expected in read(R / 'PLAN-FREEZE.json')['pins'].items():
    assert sha(path) == expected, path
for path, expected in read(R / 'BUILD-FREEZE.json')['pins'].items():
    assert sha(path) == expected, path
bad = [str(path) for path in R.rglob('*') if path.is_file() and path.suffix.lower() in ['.wav', '.aif', '.aiff', '.flac', '.mp3', '.npy', '.f64', '.f32']]
assert not bad
dump(R / 'SCALAR-SOURCE-AUDIT.json', dict(complete=True, all_pass=True, separate_standard_library_rereduction=True,
    original_failure_retained=True, original_actual_SDK_test_unmodified=True, no_guard_or_case_dropped=True,
    focused_checks_per_build=144, public_recent_checks=72, public_future_diagnostic_misses=22,
    W046_programs=72, W046_commands=216, W046_endpoint_streams=16, W046_selected_output_past_streams=96,
    W052_native_programs=32, W052_commands=96, actual_native75_programs=75, actual_native75_commands=225,
    all_data_source_build_pins_verified=True, audio_or_dense_array_files=bad,
    resource_protocol_exception='RESOURCE-PROTOCOL-NOTE.json'))
report = '''# W063: neutral Quick Match notification repair

**The sole frozen candidate qualifies for root integration review.** It fixes the actual neutral-click failure without changing the existing notification test. Root owns full CTest integration, source promotion and hardware decisions.

The failing original case is `unchanged(rate=44100, mirror=false, kind=3)`: requested neutral Output changes from normalized `0.55555558204650879` to `0.55536985397338867` (physical `-0.010027885437011719 dB`). Exact W046 and W057 both reproduce it; E056 passes all 32 cases. `INITIAL-FAILURE.json` preserves these results. The 65-node bank has no zero-dB node: its neighboring controls are -0.46875 and +0.375 dB. Interpolating amplitude with a power-derived fraction nudges a genuinely level-matched stream below unity.

The SDK's normalized/plain zero-dB roundtrip itself leaves a tiny positive control and float amplitude target. Consequently, actual recent input/output powers are not bit-equal; an exact-power guard cannot fix the existing case. The candidate preserves Output only when (1) the passed Output equals the last sanitized Output actually processed, (2) the smoothed gain rounds to the requested effective float amplitude target, and (3) recent powers agree within `2*FLT_EPSILON + FLT_EPSILON^2` relative to their maximum. This fixed representation-scale bound is the power error of one float amplitude ULP, approximately 0.00000104 dB. It was frozen before candidate output, with no sweep or revision. Every original guard and the bank selector remain unchanged. Reset clears the remembered Output to NaN.

Verification coverage (the original SDK, focused, engineering and W058 checks run normally and under ASan+UBSan; W046/W052/native75 replays run normally):

- Original unmodified real-SDK notification test: 32 cases per build.
- New focused regression: 24 neutral checks and 120 new-request, unsettled-request, audible-mismatch, recent-Output-history and reset checks per build. It detects the original W057 failure. Scratch audio only.
- Existing engineering: seven guards, six rate/partition comparisons, all 64 interpolation cells, finite/reset/allocation checks and zero API latency.
- W058 public regression: all 72 recent checks pass; normal/sanitized JSON exactly equals saved W058, including its 22 retained future-level diagnostic misses, reset/partition/guard results and clipping counts.
- W046: all 72 click programs, 216 commands, 96 selected-Output past streams and 16 endpoint streams exactly reproduce original scalar state, commands and full-audio hashes; only the previously deleted `clip_loss` diagnostic remains excluded, as in W057.
- W052: all 32 endpoint histories and 32 actual native programs exactly reproduce saved W057 rows, including 96 commands, callbacks, guards, metadata and 48,628,800 native/core channel samples.
- Actual 387-parameter native module: all 75 programs, 225 commands, saved state/reset behavior, guards/notifications and 103,608,300 native/core channel samples exactly reproduce W057.

The audio `process` body is byte-identical after removing one float cache assignment; that cache is read only by Quick Match. The selector, wrapper and other seven headers are unchanged. The unused-button 248-case render was therefore omitted under the frozen source-proof condition; W057's original 248-case evidence remains intact. No new audio corpus was created. Ordered 387 IDs, 15 persistent controls, four programs, `FreqHeads`, `FQsg`, version 505, state v2/8,944 bytes and zero API latency are checked by the real SDK tests and retained.

## W052 coverage correction

W052's claimed candidate notification-test coverage contains an include-path setup error. Its test includes the real wrapper by a quoted relative path; that wrapper then includes its own checkout's `../../../../include/focus/dynamics.hpp`. Compiler dependency output proves this selected E056 header `8cbee570...`, overriding the candidate `-I` directory, rather than W046 `b251bfd...`. Its original report/results are untouched. This correction concerns that specific notification-test claim; the separately staged candidate/native checks are preserved. W063 physically stages the original wrapper and test with the candidate header at the expected relative location, and records the compiler dependency proof for both builds.

`candidate.patch` contains only the minimal DSP correction. `focused-regression.patch` adds the tested standalone procedural regression and four CMake lines. Plan/source/build pins, original failures, commands, stdout/stderr and scalar/source audit are retained. W046's original failed fixed numerical epoch and W052's separately qualified replacement numerical review remain unchanged. This is a scoped integration correction, not IDX algorithm, fresh sonic/perceptual identity, future-content equality or MPC CPU acceptance. No Waves calls, production/shared worktree changes, Git operations, device actions, SDK copies, audio files or dense arrays occurred.

`RESOURCE-PROTOCOL-NOTE.json` records a brief exception: a 0.155-second dependency-only preprocessor query overlapped the two public regression runtimes, exceeding the strict two-process compiler/runtime cap for that query. All scientific runner batches use at most two jobs. No performance result or timing gate is claimed; source, waveform and command results are unaffected.
'''
(R / 'REPORT.md').write_text(report)
(R / 'FINAL-PINS.json').rename(R / 'EXECUTION-FINAL-PINS.json')
dump(R / 'FINAL-PINS.json', dict(complete=True, all_writers_closed=True,
    pins={str(path): sha(path) for path in R.rglob('*') if path.is_file() and path.name != 'FINAL-PINS.json'}))
print('FINAL PASS', sha(R / 'FINAL-PINS.json'))
