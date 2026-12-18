"""W018 scalar report finalizer; no DSP or scientific gate changes."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json

R = Path(__file__).resolve().parent
ROOT = R.parent


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, x):
    with Path(p).open('x') as f:
        f.write(json.dumps(x, indent=2, allow_nan=False) + '\n')


def main():
    result = read(R / 'REFERENCE-RESULT.json')
    proposal = read(R / 'ORACLE-PROPOSAL-FREEZE.json')
    audit = read(R / 'INDEPENDENT-SCALAR-RAW-AUDIT.json')
    assert result['complete'] and result['reference_differential_interpretation_guards_pass']
    assert result['primary_reference_history_invariance'] is False
    assert audit['same_frozen_primary_outcome'] and audit['max_scalar_numpy_delta'] == 0
    for p, h in proposal['pins'].items():
        assert sha(p) == h, p
    cases = result['cases']
    models = ('E056', 'W010')
    original = {v: [row for c in cases for row in
                    c['original_full_and_all_declared_windows'][v]['records']] for v in models}
    means = {v: {k: sum(c['original_full_and_all_declared_windows'][v]['records'][0][k]
                        for c in cases) / len(cases)
                 for k in ('absolute_rms', 'relative_rms', 'peak_error')} for v in models}
    probe_cases = [c for c in cases if 'side_probe' in c]
    reference = result['history_contrasts']['reference']
    summary = dict(
        complete=True, worker='W018-bypass-detector-history',
        verdict='SCIENTIFIC_REJECTION_OF_REFERENCE_HISTORY_INVARIANCE',
        interpretation='Reference post-bypass SIDE response depends on MID audio presented only while bypassed. Complete isolation/hold of all relevant wet detector+audio state is contradicted for these inputs; detector alone is not isolated.',
        candidate_created=False, source_patch_applicable=False,
        source_promotion_eligible=False, fresh_acceptance=False,
        scientific_setup_failure=False, planned_scope_complete=True,
        partial_coverage_limits='48k only, one fixed setting, three MID histories, three post-exit SIDE offsets; mechanism data are now seen development.',
        coverage=dict(new_reference_streams_root_owned=12, mandatory_cached_root_validation_streams=1,
                      reference_controls=3, reference_side_probes=9,
                      primary_pair_offset_contrasts=9, first64_taps_per_contrast=64,
                      full_stereo_and_declared_records_per_model=len(original['E056']),
                      model_versions=2, streams_per_model_per_pass=12,
                      model_passes='models-only preflight + reference analysis; each pass has24 raw128 renders and24 block37 comparisons',
                      nonempty_control_segments_per_stream=3),
        frozen_primary=dict(history_invariance=False,
            noninvariant_contrasts=reference['first64_noninvariant_contrasts'],
            threshold='abs(kA-kB)<=0.001+uA+uB per tap, every64tap/all9pairs',
            physical_floor_output_side=0.001/64,
            max_normalized_contrast=max(q['windows']['first64']['peak_error'] for q in reference['rows']),
            max_output_side_contrast=max(q['windows']['first64']['output_side_contrast_peak'] for q in reference['rows']),
            maximum_guarded_excess=max(q['windows']['first64']['rounding_guarded_excess_peak'] for q in reference['rows']),
            all9_longtail_practically_invariant=reference['all9_longtail_practical_invariance'],
            rows=[dict(histories=q['histories'],side_offset=q['side_offset'],
                       peak_normalized_difference=q['windows']['first64']['peak_error'],
                       taps_exceeding_gate=q['windows']['first64']['taps_exceeding_gate'],
                       guarded_excess=q['windows']['first64']['rounding_guarded_excess_peak']) for q in reference['rows']]),
        current_model_diagnostics=dict(
            all12_E056_W010_full_outputs_bitexact=all(c['output_sha256']['E056'] == c['output_sha256']['W010'] for c in cases),
            full_stereo_means=means,
            strict_full_or_named_records={v: sum(q['strict'] for q in original[v]) for v in models},
            full_or_named_record_counts={v: len(original[v]) for v in models},
            first64_kernel_strict_counts={v: sum(c['side_probe'][v]['reference_kernel_comparison']['first64']['strict'] for c in probe_cases) for v in models},
            first64_kernel_comparisons_per_model=len(probe_cases),
            max_first64_model_reference_peak_error=max(c['side_probe']['E056']['reference_kernel_comparison']['first64']['peak_error'] for c in probe_cases),
            noninvariant_history_contrasts={v: result['history_contrasts'][v]['first64_noninvariant_contrasts'] for v in models},
            model_max_normalized_history_contrast={v: max(q['windows']['first64']['peak_error'] for q in result['history_contrasts'][v]['rows']) for v in models},
            unexpected_clip_counts_all_zero=all(count == 0 for c in cases for v in models for count in
                  c['original_full_and_all_declared_windows'][v]['unexpected_clipped_channel_samples'].values()),
            inherited_W010_canonical_failures_retained=True),
        guards=dict(source_mid32_uint32_mid64_side64_raw_npy_all_exact=True,
            outside_bypass_MID_identical=True, canonical_positive_zero=True,
            all_public_normalized_readbacks_matched=True,
            reference_API_latency_zero=True, model_API_latency_zero=True,
            reference_SIDE_input_relative_onset_all_zero=all(c['side_probe']['reference']['features']['first_exact_nonzero_offset']==0 for c in probe_cases),
            reference_mid_perturbation_peak=max(c['side_probe']['reference']['output_mid_invariance_peak'] for c in probe_cases),
            model_mid_perturbation_peak=max(c['side_probe']['E056']['output_mid_invariance_peak'] for c in probe_cases),
            preprobe_reference_stereo_difference_peak=max(c['side_probe']['reference']['pre_probe_stereo_difference_peak'] for c in probe_cases),
            block37_128_all_bitexact=all(all(c['block37_128_uint32_exact'].values()) for c in cases),
            independent_stdlib_raw_first64_contrast_audit_delta=audit['max_scalar_numpy_delta'],
            final_source_library_pins_unchanged=True,
            schema_casewise_success_failure_cleanup=True),
        method='Fresh perstream; raw128 shortened only original Bypass bounds; original frames, all full/named samples including any clipping; no added reset/priming/FIFO/delay, fitted gain/time/phase, resampling or alignment.',
        storage=dict(worker_new_reference_calls=0, worker_audio_or_dense_vector_files_saved=0,
                     private_acquisition_retained_by_root=True, scalar_reports_only=True),
        limits='Not a proof of detector-specific processing, exact vendor architecture, sonic/audible identity, candidate regression acceptance, or native387/ARM/UI/state/hardware behavior. No production source/Git/device/SDK changes.',
        next_identification='Future distinct study could hold wet audio-filter states while allowing detector/envelope update, versus the complementary detector hold; freeze model and gate before outputs. Current result does not authorize either patch or waive prior canonical clipping failures.',
        proposal_sha256=sha(R/'ORACLE-PROPOSAL-FREEZE.json'),
        reference_result_sha256=sha(R/'REFERENCE-RESULT.json'),
        independent_audit_sha256=sha(R/'INDEPENDENT-SCALAR-RAW-AUDIT.json'))
    write(R / 'RESULT.json', summary)
    table = '\n'.join('| ' + ' | '.join([str(q['side_offset']), ' / '.join(q['histories']),
                       f"{q['peak_normalized_difference']:.10g}", str(q['taps_exceeding_gate'])]) + ' |'
                       for q in summary['frozen_primary']['rows'])
    report = f'''# W018: MID history received during Bypass

The frozen reference-history-invariance hypothesis is rejected. IDX's post-exit normalized SIDE response changes when only the MID audio presented during Bypass changes. Five of nine fixed first64-tap history contrasts exceed the prospective0.001 normalized-gain floor plus propagated binary32 representation allowance. The largest difference is0.0162450373173, or0.000253828708082 outputSIDE at the known1/64 probe amplitude. The independent standard-library raw-reader audit reproduces every first64 contrast, allowance and gate exactly (maximum scalar/NumPy metric delta0).

This contradicts a complete hold or isolation of all relevant wet detector/audio state for these inputs. It does not identify detector state separately from wet audio-filter memory, nor prove the vendor's internal architecture. Invariance at this finite resolution would not have established an exact hold either.

Root alone captured the12 new48k streams once, after the worker source/schema/gates/model sources were frozen. Each1.9s program has the same quantized.25sin1k MID from.2 through1.6s, except while Bypassed.5..1.2s: the three fixed histories continue1k, become exact zero, or use equally quantized4k. All MID samples before Bypass and after exit are identical. Each history has one MID-only control and three otherwise identical first-ever SIDE1/64 impulses at exit+0,+48,+960frames. Threshold-42/Hard/ManualOutput-12/Speed1/Mix100/PriorityOff/Tilt0 remain fixed. No extra reset, priming or fitted timing was used.

| Probe offset (frames) | MID histories | Reference first64 peak contrast | Taps above frozen gate |
| --- | --- | ---: | ---: |
{table}

All three immediate-exit contrasts are below the prospective floor. Two of three+48 comparisons and all three+960 comparisons exceed it. The strongest guarded excess is0.015244918108. All nine longtail contrasts (tap64 through original stream end) stay below the same per-tap practical floor; this does not mean their kernels or energies are zero. Every original full stereo waveform and all declared windows remain in scoring:192records per model, including the named full aliases. No failing or clipped samples were omitted.

Exact currentE056 and rejectedW010 both show5/9 noninvariant first64 contrasts, with a different pair pattern and larger maximum0.024225473404. Their12 full outputs are bitexact to each other in this fixed-control study. Their identical full-stereo meanRR is0.0600824426469, meanABS0.00199431802941 and meanpeak0.0617624326842;24/192 full/named records are strict, and only1/9 first64 model/reference kernels is strict. The largest first64 kernel peak error is0.0379324257374. Sharing qualitative history sensitivity does not make either model an exact match or accept W010; its original canonical limiting/clipping rejection remains unchanged. No model or patch was created here.

All sourceMID32 uint32/MID64/SIDE64 guards, positive-zero canonicalization and.npy/.f32 identity checks pass. Reference and both model outputMID probe-minus-control peaks are7.45058059692e-9, below1e-8; reference pre-probe stereo differences are exactly zero. Root's mandatory cached validation is full uint32 exact, and all new normalized readbacks/finite/shape/API checks pass. Every reference SIDE response begins at original probe offset0, while actual reference/core API latency is0 at every control segment; no signal or host latency was fitted. Model blocks37 and128 are bitexact for all24 model streams, both in the preflight and the reference-analysis passes. Both unexpected-clipping conventions give zero for all12 streams. Original source/core-library hashes remain unchanged.

This completes one frozen mechanism experiment at one rate/control setting, now seen development data. It provides no candidate promotion, new independent fresh acceptance, audible identity, native387/ARM/state/UI/hardware result, or detector-only attribution. Only scalarJSON, source and pins remain in this lane; procedural schema audio was removed casewise on success and intentional failure, and model/kernel arrays existed only in memory. Root retains its separately authorized private captures. This worker made no reference-plugin calls and changed no Git, production source, SDK or device.

ORACLE-PROPOSAL-FREEZE.json preceded all model science and new capture; REFERENCE-EXECUTION-FREEZE.json pins the returned capture before reading its sample values. REFERENCE-RESULT.json retains every diagnostic and original window. INDEPENDENT-SCALAR-RAW-AUDIT.json adds an independent result check without changing the frozen analysis. There were no setup failures or scientific fallbacks. The descriptive feature-key suffix1e8 means a1e-8 threshold as stated in frozen code; the additive audit documents that naming ambiguity without changing any values or gates.
'''
    with (R / 'REPORT.md').open('x') as f:
        f.write(report)
    # All report writers are now closed. Seal this lane plus immutable external evidence.
    pins = {str(p): sha(p) for p in R.iterdir() if p.is_file()}
    pins.update(proposal['pins'])
    pins.update(read(R / 'REFERENCE-EXECUTION-FREEZE.json')['pins'])
    pins.update(audit['pins'])
    for p, h in pins.items():
        assert sha(p) == h, p
    write(R / 'FINAL-PINS.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_writers_closed_before_pin_collection=True, excludes_self=True,
        external_private_audio_pins_are_not_publication_authorization=True,
        source_library_revalidation_pass=True, pins=pins))
    print('W018_SEALED', sha(R / 'RESULT.json'), sha(R / 'FINAL-PINS.json'))


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
