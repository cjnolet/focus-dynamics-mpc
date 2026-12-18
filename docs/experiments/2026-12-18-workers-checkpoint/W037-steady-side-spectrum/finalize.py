"""Add audited outcome/coverage and root acquisition pins without altering raw results."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json

R = Path(__file__).resolve().parent
ORACLE = R.parent / 'oracle06-steady-side-spectrum'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    result = json.loads((R / 'REFERENCE-RESULT.json').read_text())
    audit = json.loads((R / 'AUDIT.json').read_text())
    assert result['complete'] and audit['all_pass']
    acquisition = json.loads((ORACLE / 'ACQUISITION-RESULT.json').read_text())
    assert acquisition['complete'] and acquisition['new_reference_streams'] == 8
    assert acquisition['cached_validation_streams'] == 1
    assert all(c['API0'] and c['readbacks_matched'] and c['source_shape_valid']
               for c in acquisition['cases'])
    records = [r for c in result['cases']
               for r in c['original_full_and_all_declared_windows']['records']]
    assert len(records) == 88
    summary = []
    for p in result['matched_pairs']:
        s = p['late_spectrum']
        d = s['carriers']
        summary.append(dict(pair=p['pair'], knee=p['knee'], nominal_speed=p['speed'],
            late_side_relative_rms=s['metric']['relative_rms'],
            late_side_absolute_rms=s['metric']['absolute_rms'],
            late_side_peak_error=s['metric']['peak_error'],
            carrier_fraction_of_late_raw_side_error=d['projected_fraction_of_raw_error'],
            radial_fraction_of_carrier_error=d['radial_fraction_of_projected_error'],
            angular_fraction_of_carrier_error=d['angular_fraction_of_projected_error'],
            outside_carrier_fraction_of_late_raw_side_error=1. - d['projected_fraction_of_raw_error'],
            declared_modulation_fraction_of_late_raw_side_error=s['sideband_error_power'] / d['raw_error_power'],
            outside_all_declared_bins_fraction_of_late_raw_side_error=(
                s['carriers_and_declared_modulation_bins']['residual_outside_declared_bins_power'] / d['raw_error_power']),
            primary_pair_pass=d['primary_gate']['angular_dominance_pass']))
    additions = dict(
        outcome_classification='COMPLETED_NEGATIVE_PRIMARY_SCIENTIFIC_OUTCOME_ENGINEERING_PASS',
        setup_failure=False, partial_coverage=False, candidate_tested=False,
        development_eligible=False, true_acceptance=False,
        audit_sha256=sha(R / 'AUDIT.json'), audit_all_pass=True,
        unmodified_frozen_scientific_result_sha256=sha(R / 'REFERENCE-RESULT.json'),
        root_acquisition_pins={str(ORACLE / p): sha(ORACLE / p) for p in
            ('ROOT-ORACLE-FREEZE.json', 'ACQUISITION-RESULT.json', 'VALIDATION-PASS.json')},
        root_new_reference_streams=8, root_cached_validation_streams=1,
        root_cached_validation_raw_uint32_exact=True,
        coverage=dict(original_full_streams=8, original_named_windows_per_stream=10,
            stereo_primary_plus_named_records=88,
            strict_stereo_records=sum(r['strict'] for r in records),
            strict_stereo_full_streams=sum(c['original_full_and_all_declared_windows']['records'][0]['strict']
                                           for c in result['cases']),
            differential_side_window_records=40, output_mid_window_records=40,
            measured_bins_per_pair=79, carriers_per_pair=16, modulation_bins_per_pair=63,
            scalar_complex_coefficients_per_pair=79 * 3,
            independent_scalar_metric_records=audit['metric_records'],
            independent_carrier_coefficients=audit['carrier_coefficients']),
        spectral_summary=summary,
        substantive_constraint='The late mismatch is not uniformly phase-only: Hard1 is mostly outside carriers in declared modulation bins; both Soft controls retain roughly half-or-more radial carrier error. This does not uniquely identify a cause or propose a candidate.',
        reporting_notes=[
            'All frozen primary gates and scientific values preserved. RESULT adds only audited coverage, classification, summaries and root acquisition pins to REFERENCE-RESULT.',
            'Compact JSON names carrier_error_rms_at_least_1e8 and ratio_denominator_above_1e12 denote thresholds1e-8 and1e-12, respectively; frozen numerical equations are authoritative.',
            'Root reported an inherited ORACLE05 preparation stdout label only; actual oracle06 directory,8budget,W037proposal and payload pins are correct. No payload/model edits or recapture.',
            'READY.json is the retained earlier pre-acquisition readiness checkpoint; this RESULT is final.',
            'Main wrapper/public docs advanced during capture; scientific24b source/library pins remain exact E056. No wrapper/native acceptance claimed.'])
    assert not (set(additions) & set(result))
    result.update(additions)
    with (R / 'RESULT.json').open('x') as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
