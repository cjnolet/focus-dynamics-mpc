from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast

R = Path(__file__).resolve().parent
W10 = R.parent / 'W010-bypass-gain-clock'
ast.parse(Path(__file__).read_text())
oracle = read(R / 'ORACLE-RESULT.json')
canonical = read(R / 'currentmain-scoring/RESULT.json')
panel = read(R / 'currentmain-scoring/PANEL.json')
engineering = read(R / 'ENGINEERING-RESULT.json')
baseline = read(R.parent / 'BASELINE.json')
case = next(c for c in baseline['cases'] if c['name'] == 'fresh-knee09-limiting-mixed-guard-r96000')
assert case['bounds'][3:5] == [128352, 184992]
assert case['process_controls'][3]['bypass'] and not case['process_controls'][4]['bypass']
failure = canonical['material_regressions'][0]
assert failure['window']['bounds'] == [184992, 186912]
assert not canonical['full248_evaluated']
assert len(canonical['strict_losses']) == 0
assert len(canonical['material_regressions']) == 1
assert len(canonical['clipping_count_increases']) == 2
assert oracle['pass_gate'] and engineering['pass_gate']

dump(R / 'CHRONOLOGY-CORRECTION.json', dict(complete=True, reporting_only=True,
    retains_original_plan_and_W010_report=True, no_model_gate_metric_or_decision_change=True,
    original_inaccurate_description='W010 REPORT and W014 PLAN primary diagnostic call control-3-post20ms184992..186912 enteringBypass.',
    corrected_observation='Actual original controls: enterBypass128352; leaveBypass184992. The failing window is the first20ms AFTER LEAVING Bypass.',
    bypass_interval=[128352,184992], failure_window=[184992,186912],
    entering_controls=case['process_controls'][3], leaving_controls=case['process_controls'][4],
    pinned_original_baseline_sha256=sha(R.parent / 'BASELINE.json'),
    interpretation='The nested-ceiling change affects output only during requestedBypass; gain/blend/wet audio states are inherited unchanged from W010. Output-power metering differs, but no QuickMatch clicks occur in these streams. Thus this output-routing change cannot alter the post-exit audio samples. This is source/control-flow reasoning, not vendor-internal architecture identification.'))

hash_rows = []
block_count = reset_count = 0
for name, info in oracle['rows'].items():
    row = read(info['path'])
    prior = read(W10 / ('oracle-r048000' if 'r048000' in name else 'oracle-r096000') / (name + '.json'))
    hash_rows.append(dict(case=name, group='oracle10',
        W010_raw_sha256=prior['output_raw_sha256'], W014_raw_sha256=row['output_raw_sha256'],
        bitexact=row['output_raw_sha256'] == prior['output_raw_sha256']))
    block_count += sum(bool(x['bitexact']) for x in row['blocks'])
    reset_count += int(row['reset_bitexact'])
for name, info in canonical['cases'].items():
    row = read(info['path'])
    prior = read(W10 / 'currentmain-scoring/cases' / (name + '.json'))
    hash_rows.append(dict(case=name, group='default19',
        W010_raw_sha256=prior['output_raw_sha256'], W014_raw_sha256=row['output_raw_sha256'],
        bitexact=row['output_raw_sha256'] == prior['output_raw_sha256']))
different = [r['case'] for r in hash_rows if not r['bitexact']]
assert different == ['fresh-knee09-limiting-mixed-guard-r96000']
old_failure = read(W10 / 'currentmain-scoring/RESULT.json')['material_regressions'][0]
assert failure == old_failure
dump(R / 'W010-OUTPUT-COMPARISON.json', dict(complete=True, existing_scalar_hashes_only=True,
    new_audio_renders=0, cases=len(hash_rows), bitexact_cases=len(hash_rows)-len(different),
    different_cases=different, original_failure_record_identical=True, rows=hash_rows,
    no_claim_of_identical_diff_case_full_output=True))

improvement = {k:1.-oracle['means']['candidate'][k]/oracle['means']['baseline'][k]
    for k in ['absolute_rms','relative_rms','peak_error']}
result = dict(complete=True, worker='W014', verdict='REJECT_FIXED_NESTED_CEILING_CANDIDATE',
    scientific_outcome='FAIL_CURRENTMAIN_REGRESSION_GATES', setup_failure=False,
    partial_coverage=True, development_eligible=False, true_acceptance=False,
    hypothesis='W010 gain target latch plus two requestedBypass blend stages with ceiling between them.',
    baseline_commit=baseline['main_commit'], exact_model='PLAN-FREEZE.json',
    candidate_library_sha256=sha(R / 'libcandidate.dylib'),
    candidate_dynamics_sha256=sha(R / 'source/include/focus/dynamics.hpp'),
    candidate_patch_sha256=sha(R / 'candidate.patch'),
    from_W010_patch_sha256=sha(R / 'from-W010.patch'),
    coverage=dict(oracle_full=oracle['cases'], oracle_full_named=oracle['records'],
        canonical_full=canonical['coverage']['full'],
        canonical_original_named=canonical['coverage']['original_named'],
        canonical_supplemental_aliases=canonical['coverage']['supplemental_prefix_aliases'],
        combined_full=oracle['cases']+canonical['coverage']['full'],
        combined_full_named_alias=oracle['records']+canonical['coverage']['full']+canonical['coverage']['original_named']+canonical['coverage']['supplemental_prefix_aliases'],
        full248_evaluated=False),
    oracle=dict(pass_gate=oracle['pass_gate'], target1percent=oracle['target1percent'],
        means=oracle['means'], fractional_reduction=improvement,
        strict_losses=len(oracle['strict_losses']), material_regressions=len(oracle['material_regressions']),
        clipping_count_increases=len(oracle['clip_count_increases'])),
    canonical=dict(panel_regression_gates_pass=False, target_live_bypass_nonincrease_pass=canonical['primary_target_pass'],
        panel_means=panel['panel_means'], target_means=panel['target_means'],
        strict_losses=canonical['strict_losses'], material_regressions=canonical['material_regressions'],
        clipping_count_increases=canonical['clipping_count_increases'],
        reason_full248_not_released='Default19 contains one material record and469 more unexpectedlyclipped channel samples; means cannot override them.',
        nested_means_unevaluated=canonical['unevaluated_groups']),
    engineering=dict(pass_gate=True, executables=len(engineering['tests']),
        normal_and_ASanUBSan=True, existing_core_controls_stability_pass=True,
        independent_formula=next(t['observations'] for t in engineering['tests'] if t['name']=='routing-formula'),
        sanitized_independent_formula=next(t['observations'] for t in engineering['tests'] if t['name']=='routing-formula-sanitized'),
        mechanism_block1_37_vs128_bitexact_comparisons=block_count,
        mechanism_reset_vsfresh_bitexact_comparisons=reset_count,
        mechanism_allfinite=True, API_latency0_verified_directly_in_independent_CAPI_test=True,
        no_input_relative_dynamic_phase_or_hardware_latency_claim=True),
    W010_comparison=dict(bitexact_full_streams=len(hash_rows)-len(different), full_streams_compared=len(hash_rows),
        only_changed_stream=different, failure_record_exactly_unchanged=True,
        chronology_correction='CHRONOLOGY-CORRECTION.json'),
    interpretation='Nested ceiling changes one scientific waveform but cannot repair the surviving postBypassexit failure while inherited audio state policy is unchanged. No vendor-internal architecture is proved or disproved by these data.',
    scope_limits=['All oracle10 and canonical data are SEEN; no genuinelyfresh reference acceptance.',
        'Canonical coverage19/248; unvisited groups unevaluated after frozen gate failure.',
        'No native387/ARM/state/UI/hardwareCPU/roundtrip/listening acceptance.',
        'No Waves/plugin/reference load, Git/device/production/wrapper edit or install.',
        'No audioFIFO/staging/addedlatency/alignment/gainfit/mask/clippedframe omission.',
        'ScalarJSON/sourcepatches/headers/privatebinaries only; no candidateaudio files.'],
    new_reference_calls=0, candidate_audio_arrays_saved=0, production_edits=0,
    source_unchanged_pins_verified=True)
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
for p, h in read(R / 'PLAN-FREEZE.json')['pins'].items():
    assert sha(p) == h, p
for p, h in read(R / 'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p) == h, p
dump(R / 'RESULT.json', result)

report = '''# W014: nested ceiling during requested Bypass

Rejected for development promotion. The one frozen model qualifies on all ten seen oracle01 mechanism streams, then fails the frozen current-main19 regression panel. No fallback, full248 run, new reference load or production change followed.

This variant inherits EXACT W010 gain-target latch, continuous gain clock,20ms blend clock, initialization and every other DSP/control state update. While requested Bypass is true, it computes `a=clamp(input+blend*(gain*wet-input),-.99,.99)`, then `output=clamp(input+blend*(a-input),-.99,.99)`. Active output retains the current expression. It adds no wet-control latch, coefficient/time change, skipped/clipped frame, allocation, audioFIFO, staging or latency. The W013 wet-target latch is excluded. `from-W010.patch` contains only this routing change. This differs from rejected20c13, which clipped `gain*wet` globally before a single Mix blend, including active output.

Oracle10 has750 full/named records, zero strict/material/clipping regressions, and nonincreasing means. MeanABS .000268569432211→.0000000738815520, meanRR .0108152016820→.00000288049754, meanpeak .00475725512952→.00000115446746. The prospective>=1percent ABS/RR target passes. All10 output hashes are exact W010; this improvement is inherited from W010, rather than evidence favoring nested clipping over W010 in these quiet mechanism probes.

Canonical19 has825 original named records and2 supplemental aliases. Zero strict losses, but one material record survives in `fresh-knee09-limiting-mixed-guard-r96000`, `control-3-post20ms`,184992..186912: RR .316214106803→.380775362442; ABS .183153240674→.220547534406; peak .469323500991→.594745427370. Unexpectedly clipped channel samples increase4292→4761 at both.989999 and.99 conventions. These metrics and failures are EXACT W010. Panel means improve slightly and the canonical live-bypass target (fractions0) passes unchanged; neither overrides the explicit regression. Full248 and nested groups were correctly not released.

Chronology correction: W010 REPORT and this lane's frozen plan repeat an inaccurate description of the failing window as entering Bypass. The original controls show Bypass true128352..184992. The failure starts when Bypass turns OFF at184992, with Output-5.6→21.7, Manual→Auto, Mix14→91, and other simultaneous control edits. The immutable prior report/plan remain intact; `CHRONOLOGY-CORRECTION.json` preserves the source evidence and correction. Nested clipping changes only requested-Bypass output and the output-power meter, with no QuickMatch clicks in these streams. It retains W010's gain/blend/wet audio states, so it cannot change the post-exit samples. This is reasoning from our source, not a claim about vendor internals.

Existing output hashes show28/29 scientific full streams exact W010. Only the fresh-knee09 full stream changes; its failing post-exit record is unchanged. The candidate is observably distinct in that stream and in the separate synthetic nonlinear test, so this is a scientific rejection of the frozen proposal, not a dormant-code/setup failure.

Engineering passes all8 executables: core/controls/stability and independent routing formula, normally and under ASan+UBSan. The independent CAPI test uses exact antiphase inputs to make MID detector input zero and isolate known unity wet audio, including over-ceiling inputs. At44.1/48/96/192kHz, initially active/bypassed programs and block1/37/128,227216 checks pass with maxformulaerror0;9256 samples distinguish the nonlinear model from flattened W010;156960 direct API latency readbacks are0 per build. Reset and partitions are bitexact. The ten scientific mechanism streams also pass20 block1/37-versus128 comparisons and10 reset-versusfresh comparisons; all finite. These tests do not establish vendor identity or hardware latency/CPU.

Exact model, equations, sources, patch, build commands, data/order/targets/gates and library were frozen before scientific output. The shared canonical SCORER used the unchanged strict/material/clipping/nested-mean rules and live-bypass target fractions0. All original full waveforms/named windows were retained without alignment, gain/time/phase fitting, masks, resampling, added priming or clipped-sample omission. Only scalar evidence, patches/headers and private build artifacts remain; candidate audio was never saved. No native387/ARM/state/UI/hardware/listening acceptance was attempted. These are seen development results, not fresh or audible identity acceptance.
'''
(R / 'REPORT.md').write_text(report)
dump(R / 'FINAL-PINS.json', dict(complete=True, after_all_scientific_writers_closed=True,
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'},
    external_source_pins=baseline['source_pins'], all_external_source_pins_match=True,
    no_candidate_audio_files=not any(p.suffix in ['.npy','.f32','.f64','.wav','.aiff','.flac'] for p in R.rglob('*'))))
print('W014 finalized: scientific rejection;29full/1596records; engineeringPASS; nofull248', flush=True)
