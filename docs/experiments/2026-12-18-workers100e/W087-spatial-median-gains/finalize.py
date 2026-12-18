from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, hashlib, json, math

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    ast.parse(Path(__file__).read_text())
    plan = read(R / 'PLAN-FREEZE.json')
    science = read(R / 'science/RESULT.json')
    panel = read(R / 'science/PANEL.json')
    engineering = read(R / 'MINIMAL-ENGINEERING.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    dump(R / 'SCALAR-SOURCE-AUDIT-FREEZE.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        purpose='Same-worker independent standard-library scalar gate/mean and source-scope reconstruction; no waveform rerender or second reviewer.',
        budgets=dict(absolute_rms_mean=1e-14, relative_rms_mean=1e-14, peak_error_mean=1e-12),
        audit_script_sha256=sha(Path(__file__)), plan_sha256=sha(R / 'PLAN-FREEZE.json'),
        science_result_sha256=sha(R / 'science/RESULT.json')))
    rows = {name: read(v['path']) for name, v in science['cases'].items()}
    assert list(rows) == plan['panel'] and len(rows) == 21
    strict = [];material = [];clips = [];metadata = 0;zero = 0;positive = 0;strictBaseline = 0
    for name, row in rows.items():
        old = row['baseline'];new = row['candidate']
        assert len(old['records']) == len(new['records'])
        for index, (a, b) in enumerate(zip(old['records'], new['records'])):
            for key in ['kind', 'label', 'bounds', 'quantity', 'reference_rms', 'reference_zero_energy',
                'relative_rms_defined', 'relative_rms_denominator', 'relative_rms_denominator_floored']:
                assert a.get(key) == b.get(key), (name, index, key)
                metadata += 1
            strictBaseline += a['strict'];zero += a['reference_zero_energy']
            assert a['strict'] == (a['relative_rms'] <= 1e-4 and a['peak_error'] <= 1e-4)
            assert b['strict'] == (b['relative_rms'] <= 1e-4 and b['peak_error'] <= 1e-4)
            if a['strict'] and not b['strict']:
                strict.append((name, index))
            failed = [key for key, tolerance in [('relative_rms', 1e-10), ('peak_error', 1e-8)]
                if b[key] - a[key] > max(.001, .05 * a[key]) + tolerance]
            if failed:
                material.append((name, index, failed))
            positive += any(b[key] > a[key] for key in ['absolute_rms', 'relative_rms', 'peak_error'])
        for threshold, count in old['unexpected_clipped_channel_samples'].items():
            if new['unexpected_clipped_channel_samples'][threshold] > count:
                clips.append(dict(case=name, convention=threshold, baseline=count,
                    candidate=new['unexpected_clipped_channel_samples'][threshold]))
    assert strict == [(x['case'], x['record']) for x in science['strict_losses']]
    assert material == [(x['case'], x['record'], list(x['deltas'])) for x in science['material_regressions']]
    assert clips == science['clipping_count_increases']
    maxMeanError = 0.
    for names, actual in [(plan['panel'], panel['panel_means']), (plan['target_cases'], panel['target_means'])]:
        for version in ['baseline', 'candidate']:
            for key, tolerance in [('absolute_rms', 1e-14), ('relative_rms', 1e-14), ('peak_error', 1e-12)]:
                expected = math.fsum(rows[n][version]['records'][0][key] for n in names) / len(names)
                error = abs(expected - actual[version][key]);maxMeanError = max(maxMeanError, error)
                assert error <= tolerance, (version, key, expected, actual[version][key])
    target = panel['target_means'];pm = panel['panel_means']
    targetPass = (target['candidate']['absolute_rms'] <= .99 * target['baseline']['absolute_rms']
        and target['candidate']['relative_rms'] <= .99 * target['baseline']['relative_rms'] + 1e-10
        and target['candidate']['peak_error'] <= target['baseline']['peak_error'] + 1e-8)
    meanPass = all(pm['candidate'][key] <= pm['baseline'][key] + tolerance
        for key, tolerance in [('absolute_rms', 1e-10), ('relative_rms', 1e-10), ('peak_error', 1e-8)])
    assert targetPass == panel['primary_target_pass']
    assert (not (strict or material or clips) and meanPass) == panel['regression_gates_pass']
    source = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
    old = (source / 'include/focus/dynamics.hpp').read_text()
    candidate = (R / 'candidate/include/focus/dynamics.hpp').read_text()
    reverse = candidate.replace('            const auto effectiveBandGain=spatialMedianGains(bandGain);\n', '')
    reverse = reverse.replace('sixthRoot(effectiveBandGain[r]/effectiveBandGain[edge])',
        'sixthRoot(bandGain[r]/bandGain[edge])')
    reverse = reverse.replace('wet[0]*=effectiveBandGain.back();wet[1]*=effectiveBandGain.back();',
        'wet[0]*=bandGain.back();wet[1]*=bandGain.back();')
    helper = '''    static std::array<float,bands> spatialMedianGains(const std::array<float,bands>& raw) noexcept {
        auto effective=raw;
        for(std::size_t b=1;b+1<bands;++b)
            effective[b]=std::max(std::min(raw[b-1],raw[b]),std::min(std::max(raw[b-1],raw[b]),raw[b+1]));
        return effective;
    }
'''
    assert reverse.count(helper) == 1
    assert reverse.replace(helper, '') == old
    assert (R / 'baseline_dynamics_for_test.hpp').read_text() == old.replace(
        'namespace focus {', 'namespace baseline_focus { namespace live = focus::live;')
    unchanged = [p for p in sorted((R / 'candidate/include/focus').glob('*.hpp')) if p.name != 'dynamics.hpp']
    unchanged += [R / 'candidate/tools/core_stream.cpp']
    for p in unchanged:
        assert sha(p) == sha(source / p.relative_to(R / 'candidate')), p
    assert engineering['all_pass'] and not science['development_eligible']
    assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
    audit = dict(complete=True, all_pass=True, scope='Same-worker saved-scalar/source review, not independent waveform or second reviewer.',
        records=sum(len(row['candidate']['records']) for row in rows.values()),
        metadata_equality_checks=metadata, max_fsum_mean_difference=maxMeanError,
        strict_gate_lists_exact=True, material_gate_lists_exact=True, clipping_lists_exact=True,
        target_and_panel_verdict_exact=True, source_four_edits_reverse_exact=True,
        unchanged_headers=7, unchanged_core_transport=True, test_baseline_namespace_only=True,
        no_saved_candidate_audio=True)
    dump(R / 'SCALAR-SOURCE-AUDIT.json', audit)
    materialBy = dict(collections.Counter(x['case'] for x in science['material_regressions']))
    clipCases = [x for x in clips if x['convention'] == '0.989999']
    changes = {key: target['candidate'][key] / target['baseline'][key] - 1.
        for key in ['absolute_rms', 'relative_rms', 'peak_error']}
    result = dict(complete=True, worker='W087-spatial-median-gains', experiment_count=1,
        classification='SCIENTIFIC_REJECTION_WITH_PASSING_MINIMAL_ENGINEERING',
        verdict='REJECT_SPATIAL_MEDIAN_GAINS', development_eligible=False, true_acceptance=False,
        candidate_count=1, fitted_parameters=0, retunes=0, setup_failures=0,
        baseline_commit=plan['baseline_commit'], plan_sha256=sha(R / 'PLAN-FREEZE.json'),
        candidate_patch_sha256=sha(R / 'candidate.patch'), candidate_library_sha256=sha(R / 'libcandidate.dylib'),
        primary_target_pass=targetPass, target_fractional_metric_changes=changes,
        target_means=target, panel_means=pm, panel_regression_gates_pass=panel['regression_gates_pass'],
        coverage=science['coverage'], total_metric_records=audit['records'],
        baseline_strict_records=strictBaseline, strict_loss_count=len(strict),
        material_record_count=len(material), material_records_by_case=materialBy,
        clipping_increase_cases=clipCases, clipping_convention_entries=len(clips),
        invalid_cases=science['invalid_cases'], positive_delta_records_retained=positive,
        zero_reference_records_preserved=zero, minimal_engineering=engineering, scalar_source_audit=audit,
        baseline_identity=dict(cases=len(read(R / 'BASELINE-IDENTITY.json')['cases']), bitexact=True,
            all_full_named_scalar_metadata_exact=True),
        source_scope=dict(changed=['include/focus/dynamics.hpp'], unchanged_other_headers=7,
            unchanged_core_transport=True, research_only=True,
            main5315_QuickMatch_must_be_preserved_in_any_future_integration=True),
        no_new_persistent_state_or_audio_FIFO=True, API_latency=0, neutral_active_first_signal_sample=17,
        full248_evaluated=False,
        skipped='Conditional full248 and further ARM/native387/state/UI/CPU/fresh/listening after initial-panel rejection.',
        latency_limit='First-signal/API zero does not assert unchanged active frequency-dependent phase or hardware roundtrip.',
        candidate_audio_files_saved=0, new_reference_calls=0, production_edits=0, Git_mutations=0, device_actions=0,
        limits='Seen-development21 streams only. Neighbor median rejection does not exclude every spectral coupling model or identify vendor internals.',
        authoritative_science=dict(path=str(R / 'science/RESULT.json'), sha256=sha(R / 'science/RESULT.json')))
    dump(R / 'RESULT.json', result)
    report = f'''# W087 — spatial median of attenuation gains

**Rejected.** The one fixed same-sample median worsens fast/deep target ABS by {100*changes['absolute_rms']:.4f}% and RR by {100*changes['relative_rms']:.4f}%; peak error rises {100*changes['peak_error']:.4f}%. It misses the prospective 1% improvement target and fails regression gates with {len(material)} material records across {len(materialBy)} cases and increased unexpected clipping in {len(clipCases)} cases. No retune or fallback was tried.

The original raw gain computation and states remain unchanged. Interior audio gains become `median(raw[b-1], raw[b], raw[b+1])`; endpoints retain raw[0] and raw[15]. The original adjacent float ratios, SixthRoot, accepted E056 shelves and top attenuation use these effective gains. Selection uses min/max only, with no new persistent history, temporal pole, fitted parameter, FIFO or delay. Raw detector, current-gain and reduction getters keep their original semantics. Seven other headers and core transport are exact. The four edits reverse byte-for-byte to the baseline; this research patch must never replace main5315's newer QuickMatch code or 387-parameter wrapper.

The scoped 720-file prior report/script/patch scan found no spatial-median gain model. W043/W048 and prior gain-ballistics trials smooth temporally; W045/W056 change detector behavior; W086's analysis-bandwidth grid found no eligible candidate. W064/W065/W070 interpolate Mix-dependent gains or pole ratios without neighbor rank selection. No claim is made about every semantically equivalent historical program or vendor architecture.

| Fast3 full-stream mean | Current E056 | Spatial median |
| --- | ---: | ---: |
| ABS | {target['baseline']['absolute_rms']:.12g} | {target['candidate']['absolute_rms']:.12g} |
| RR | {target['baseline']['relative_rms']:.12g} | {target['candidate']['relative_rms']:.12g} |
| Peak | {target['baseline']['peak_error']:.12g} | {target['candidate']['peak_error']:.12g} |

All21 default19-union-fast3 streams complete, retaining827 original named windows, two supplemental aliases and21 primary records (850 overlapping records). All{strictBaseline} baseline strict records remain strict; {zero} zero-reference records and{positive} positive-delta records remain. No nonfinite render occurs. Panel ABS rises {pm['baseline']['absolute_rms']:.12g}→{pm['candidate']['absolute_rms']:.12g}; RR {pm['baseline']['relative_rms']:.12g}→{pm['candidate']['relative_rms']:.12g}; peak {pm['baseline']['peak_error']:.12g}→{pm['candidate']['peak_error']:.12g}. Material records include overlapping aliases/projections and are not288 independent programs. Unexpected clipping under both .989999 and legacy .99 rises Hard88.2k3622→32763, case081273→12987, fresh-knee094292→89861 and Soft192k2978→50674. Original full frames/windows/clipped samples remain included.

Minimal engineering passes:8192 independent sorted-median checks over512 triples;896 uniform exact checks including neutral audio;198144 endpoint/domain checks;130 static/monotonic/repeat checks. Across8/44.1/48/88.2/96/192kHz,589824 actual raw-getter comparisons to a namespace-only baseline remain bit-exact.24576 independently sorted audio-route checks have zero difference and36436 effective band samples differ from raw, proving the new path is exercised. Twelve block comparisons and six reset replays are bit-exact. Six neutral and six active impulse cases retain onset17/API0. These checks separate API/first-signal latency from active synthesis phase; no hardware latency claim follows.

All21 cached E056 streams and every scalar/metadata record reproduce exactly before candidate science. A same-worker standard-library scalar/source audit independently reconstructs every gate and primary mean (maximum fsum mean difference {maxMeanError:.6g}), original metadata and source scope. This is not a second reviewer or independent waveform replay. Comparison-only selection/uniform branches and unchanged states are exact; no outcome-selected floating tolerance is used.

The exact equation/source/library/data/order/targets/gates were frozen before outputs in PLAN-FREEZE.json (`{sha(R / 'PLAN-FREEZE.json')}`). Full248 and further native387/ARM/state/UI/CPU/fresh/listening tests are skipped after panel rejection. No audio/dense arrays were saved; candidate audio was processed casewise in memory and discarded. No Waves/reference load, Git mutation, production/device/install action or write outside this lane occurred. Preparation, compilation and execution had no setup failure. This is a completed seen-development scientific rejection, not production or audible acceptance.
'''
    with (R / 'REPORT.md').open('x') as f:
        f.write(report)
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    pins = {str(p): sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
    dump(R / 'FINAL-PINS.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_plan_pins_reverified=True, all_scientific_writers_closed=True,
        external_plan_pins=plan['pins'], files=pins, final_pin_file_excluded_from_self_hash=True))

if __name__ == '__main__':
    main()
