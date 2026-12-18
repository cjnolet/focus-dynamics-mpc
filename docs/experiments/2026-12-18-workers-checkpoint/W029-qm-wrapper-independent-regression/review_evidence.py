"""Independent scalar reduction; imports none of W024's analysis code."""
from pathlib import Path
import hashlib
import json
import math

LANE = Path(__file__).resolve().parent
PRIOR = LANE.parent / 'W024-qm-latest-notifications'
SOURCE = LANE / 'source'

def read(path):
    return json.loads(Path(path).read_text())

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify(pins, root):
    for filename, expected in pins.items():
        p = Path(filename)
        if not p.is_absolute(): p = root / p
        assert p.is_file(), str(p)
        assert sha(p) == expected, str(p)
    return len(pins)

counts = {}
counts['W024_final'] = verify(read(PRIOR / 'FINAL-PINS.json')['pins'], PRIOR)
frozen = read(PRIOR / 'SOURCE-FREEZE.json')
counts['W024_source'] = verify(frozen['sourcepins'], PRIOR)
counts['W024_SDK'] = verify(frozen['sdk_pins'], PRIOR)
counts['W024_plan'] = verify(read(PRIOR / 'PLAN-FREEZE.json')['pins'], PRIOR)
counts['W024_prior_rejections'] = verify(read(PRIOR / 'PRIOR-PINS.json')['pins'], PRIOR)
our_source = read(LANE / 'SOURCE-FREEZE.json')
counts['W029_source'] = verify(our_source['source_pins'], SOURCE)
counts['W029_SDK'] = verify(our_source['sdk_pins'], SOURCE)
counts['W029_plan'] = verify(read(LANE / 'PLAN-FREEZE.json')['pins'], SOURCE)
counts['E056_headers'] = verify(our_source['headers'], SOURCE)

wrapper = Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
assert (SOURCE / wrapper).read_text().replace('    friend struct FocusQuickMatchTestAccess;\n', '') == (PRIOR / 'source' / wrapper).read_text()
public_test = (SOURCE / 'tests/quickmatch_notifications.cpp').read_text()
assert 'matchNotifications' not in public_test
assert 'sleep' not in public_test and 'MatchReset' not in public_test and 'MatchOutput' not in public_test
assert public_test.count('plugin.publishMatchNotifications();') == 1

candidate = read(PRIOR / 'recovery-native-candidate.stdout')
baseline = read(PRIOR / 'recovery-native-baseline.stdout')
assert candidate['case_count'] == baseline['case_count'] == len(candidate['cases']) == 75
assert candidate['metadata'] == baseline['metadata']
for m in candidate['metadata']:
    assert m['uid'] == 'FQsg' and m['vendor'] == 'FreqHeads' and m['version'] == 505
    assert m['parameters'] == 387 and m['persistent_controls'] == 15 and m['programs'] == 4
    assert m['all_ordered_ids_verified'] and m['all_program_names_verified']
    assert m['state_version'] == 2 and m['state_bytes'] == 8944
    assert m['reported_latency'] == m['impulse_onset'] == 0
clicks = samples = changed = outputs = resets = guard_clicks = 0
stationary_errors = []
pair_hashes = {}
for a, b in zip(candidate['cases'], baseline['cases']):
    assert a['name'] == b['name']
    assert a['full_output_fnv1a64'] == b['full_output_fnv1a64']
    assert a['compared_channel_samples'] == b['compared_channel_samples']
    assert a['maximum_absolute_error'] == b['maximum_absolute_error'] == 0
    assert a['mismatched_channel_samples'] == b['mismatched_channel_samples'] == 0
    for flag in ['native_core_audio_exact', 'latency_zero', 'persistent_state_recall',
                 'state_load_reset_audio_exact', 'resume_reset_audio_exact']:
        assert a[flag] and b[flag]
    samples += a['compared_channel_samples']
    if a['kind'] == 'stationary':
        key = a['name'].rsplit('-p', 1)[0]
        pair_hashes.setdefault(key, []).append(a['full_output_fnv1a64'])
    for x, y in zip(a['clicks'], b['clicks']):
        clicks += 1
        for key in ['output_before_db', 'output_after_db', 'core_expected_output_db', 'rms_window_frames',
                    'output_minus_input_rms_db', 'clipped_channel_samples']:
            assert x[key] == y[key], (a['name'], key)
        for flag in ['output_control_parity', 'only_output_changed', 'button_reset_zero',
                     'requested_guard_preserved_output', 'output_notification_gate', 'reset_notification_exact_zero']:
            assert x[flag], (a['name'], flag)
        was_changed = x['output_after_db'] != x['output_before_db']
        changed += was_changed
        assert x['output_notifications'] == int(was_changed)
        assert x['button_notifications'] == 1
        assert y['output_notifications'] == y['button_notifications'] == 0
        outputs += x['output_notifications']
        resets += x['button_notifications']
        if a['requested_guard'] or a['kind'] == 'silence':
            assert not was_changed
            guard_clicks += 1
        if a['kind'] == 'stationary' and x['click'] in [1, 3]:
            stationary_errors.append(abs(x['output_minus_input_rms_db']))
assert (clicks, samples, changed, outputs, resets, guard_clicks) == (225, 103608300, 144, 144, 225, 45)
assert len(pair_hashes) == 24 and all(len(v) == 2 and v[0] == v[1] for v in pair_hashes.values())
assert len(stationary_errors) == 96

focused = {}
for variant in ['normal', 'asan-ubsan', 'tsan']:
    p = read(PRIOR / ('recovery-focused-' + variant + '.stdout'))
    assert read(PRIOR / ('recovery-focused-' + variant + '-EXIT.json'))['returncode'] == 0
    assert (PRIOR / ('recovery-focused-' + variant + '.stderr')).stat().st_size == 0
    expected = dict(ownership_cases=16, new_click_preservation_cases=8,
                    coalesced_20_publication_batches=120, concurrent_audio_blocks=7200,
                    serialized_state_loads=36, actual_burst_clicks=60,
                    joined_close_cycles=15, after_close_callbacks=0,
                    audio_wrapper_hostcalls=0, audio_allocations=0)
    assert p['all_pass']
    assert all(p[k] == v for k, v in expected.items())
    assert len(p['all_getter_divergences']) == p['getter_divergence_count']
    for d in p['all_getter_divergences']:
        assert d['index'] in [0, 12]
        assert all(math.isfinite(d[k]) and 0 <= d[k] <= 1 for k in ['emitted', 'getter_before_host_policy', 'getter_after_host_policy'])
        assert d['emitted'] != d['getter_before_host_policy'] or d['emitted'] != d['getter_after_host_policy']
    assert p['later_getter_equality_not_assumed_during_concurrency']
    focused[variant] = dict(**expected, getter_divergence_count=p['getter_divergence_count'],
                            Output_callbacks=p['Output_callbacks'], explicit_zero_reset_callbacks=p['explicit_zero_reset_callbacks'],
                            skipped_resets_with_live_trigger=p['skipped_resets_with_live_trigger'],
                            independent_rerun=False)
sdk_log = (PRIOR / 'recovery-sdk-candidate-all.stdout').read_text()
assert read(PRIOR / 'recovery-sdk-candidate-all-EXIT.json')['returncode'] == 0
assert all(x in sdk_log for x in ['[native] ok', '[arm32] ok', '[arm64] ok', '0 errors, 0 warnings'])
native_source = (PRIOR / 'native_quickmatch.cpp').read_text()
focused_source = (PRIOR / 'focused_latest.cpp').read_text()
assert 'operator new' in focused_source and 'afterclose callback' in focused_source
assert 'audioMasterGetTime' in focused_source and 'notifyHostParameterChanged' in (SOURCE / wrapper).read_text()

execution = read(LANE / 'EXECUTION.json')['rows']
assert all(r['returncode'] == 0 for r in execution if r['name'] != 'unchanged-ui-tests')
assert next(r for r in execution if r['name'] == 'unchanged-ui-tests')['returncode'] == 1
assert read(LANE / 'UI-SETUP-CORRECTION-RESULT.json')['returncode'] == 0
assert (LANE / 'asan-ubsan-test.stderr').stat().st_size == 0
assert '32 deterministic SDK cases passed' in (LANE / 'asan-ubsan-test.stdout').read_text()
assert '100% tests passed, 0 tests failed out of 8' in (LANE / 'normal-ctest.stdout').read_text()
assert 'Ran 7 tests' in (LANE / 'unchanged-ui-tests-recovery.stderr').read_text()

out = dict(complete=True, independently_verified_pin_counts=counts,
    exact_W024_plus_only_friend=True, all_eight_E056_headers_unchanged=True, W008_excluded=True,
    public_regression=dict(cases=32,rates=[44100,96000],passive_and_mirroring=True,
                           normal_pass=True,asan_ubsan_pass=True,empty_sanitizer_stderr=True,
                           real_process_publications_only=True,no_sleep_no_pending_bit_injection=True,
                           worker_joined_before_owned_host_effect_assignment=True),
    existing_checks=dict(CTest_passed=8,onepage_UI_passed=7,original_main_hygiene_pass=True,
                         UI_setup_failure_retained=True,UI_recovered_using_existing_readonly_Pillow=True),
    W024_native_reduction=dict(cases=75,clicks=clicks,compared_channel_samples=samples,
        all75_full_audio_hashes_match_current_E056_native=True,
        all225_clicked_Output_values_match_current_E056_native=True,
        native_core_max_error=0,native_core_mismatches=0,changed_clicks=changed,
        output_callbacks=outputs,explicit_zero_reset_callbacks=resets,
        unchanged_guard_clicks=guard_clicks,fixed_irregular_inplace_pairs=24,
        stationary_first_third_checks=96,stationary_within_0p1dB=sum(e<=.1 for e in stationary_errors),
        stationary_max_error_dB=max(stationary_errors),stationary_errors_exact_baseline=True,
        metadata_verified=candidate['metadata'],independent_audio_rerender=False),
    W024_focused_reduction=focused,
    W024_SDK_evidence=dict(native_arm32_arm64_pass=True,zero_errors_warnings=True,independent_ARM_rebuild=False),
    scope='Independent wrapper-only acceptance recommendation; root owns promotion. No new audio/IDX matching acceptance.',
    source_audit=dict(release_acquire='Audio sets normalized Output and resets QuickMatch, then release fetch_or. Worker acquire exchange consumes sticky output/reset bits; no snapshot float can replay stale A. All uint32 pending operations are always-lockfree by static assertion.',
      latest_readpoint='Unmodified SDK helper evaluates getNormalised(Output) as the callback argument. That atomic getter observation supplies the payload, not a previous queued click value. No promise of equality to subsequent concurrent getters.',
      trigger_guard='Only send literal reset0 if pending reset bit and current QuickMatch getter is0; a previously installed1 prevents the stale reset. A new1 after the guard read is outside this serialized guarantee.',
      coalescing='Sticky OR retains earlier changed Output through later unchanged click; exchange empties batch. No one-notification-per-click promise.',
      lifetime='Existing wrapper destructor release-stops and joins worker before base destruction; SDK effClose deletes plugin before freeing AEffect. Requires ordinary nonreentrant host lifetime; pending work may be dropped on close.',
      boundary='No transaction spans current getter/guard and later host writes or callbacks; arbitrary concurrent mirroring policy is not certified. Test stops worker before SDK host/effect assignment, avoiding unsynchronized setup in its owned fixture.',
      audio_path='Original set(Output,p.output) mapping retained. Only normalized comparison and uint32 release OR added; no queue/delay/host callback/allocations added to process.'),
    limits=['No fresh vendor-button/reference query, sonic identity, listening, hardware CPU/UI/install claim',
            'Large native/stress/TSan/ARM evidence is independently reduced sealed W024 evidence, not new executions',
            'Known stationary Quick Match level misses remain exactly baseline; wrapper notification fix does not fix DSP matching',
            'Public test exercises deterministic serialized ownership boundaries; not arbitrary concurrent host transactions'])
(LANE / 'INDEPENDENT-EVIDENCE-REVIEW.json').write_text(json.dumps(out, indent=2, allow_nan=False)+'\n')
print(json.dumps(dict(pin_counts=counts, native_cases=75, native_clicks=225, public_cases=32),allow_nan=False))
