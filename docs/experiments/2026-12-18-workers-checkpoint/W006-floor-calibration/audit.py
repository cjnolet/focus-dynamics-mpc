"""Offline reducer: no DSP calls, audio writes, or oracle access."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime
import hashlib
import json
import math
import numpy as np

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    plan = read(R / 'PLAN-FREEZE.json')
    trained = read(R / 'TRAINING-RESULT.json')
    frozen = read(R / 'CANDIDATE-FREEZE.json')
    baseline = read(R.parent / 'BASELINE.json')
    case_by_name = {c['name']: c for c in baseline['cases']}
    panel = read(R / 'reserved-validation/PANEL.json')
    outcome = read(R / 'reserved-validation/RESULT.json')
    failures = []
    pin_checks = {}
    for name in ['PLAN-FREEZE.json', 'CANDIDATE-FREEZE.json',
                 'reserved-validation/EXECUTION-FREEZE.json']:
        pins = read(R / name)['pins']
        wrong = [p for p, h in pins.items() if not Path(p).is_file() or sha(p) != h]
        pin_checks[name] = dict(count=len(pins), mismatches=wrong)
        failures.extend(('pin', p) for p in wrong)

    trace = trained['training_trace']
    assert len(trace) == trained['evaluations'] == 24
    assert [t['trial'] for t in trace] == list(range(24))
    assert [t['exponent'] for t in trace[:3]] == [8., 1., 16.]
    phi = (math.sqrt(5.) - 1.) / 2.
    lo, hi = 1., 16.
    left, right = hi - phi * (hi - lo), lo + phi * (hi - lo)
    assert trace[3]['exponent'] == left and trace[4]['exponent'] == right
    fl, fr = trace[3]['objective'], trace[4]['objective']
    for row in trace[5:]:
        if fl <= fr:
            hi, right, fr = right, left, fl
            left = hi - phi * (hi - lo)
            assert row['exponent'] == left
            fl = row['objective']
        else:
            lo, left, fl = left, right, fr
            right = lo + phi * (hi - lo)
            assert row['exponent'] == right
            fr = row['objective']
    prototype = R / 'prototype/include'
    source_checks = []
    for trial in trace:
        folder = R / 'trials' / f"T{trial['trial']:02d}"
        src = read(folder / 'SOURCE.json')
        saved = read(folder / 'TRAINING.json')
        assert saved == trial
        assert src['exponent'] == trial['exponent']
        assert src['library_sha256'] == trial['library_sha256'] == sha(folder / 'libtrial.dylib')
        assert src['header_sha256'] == sha(folder / 'include/focus/dynamics.hpp')
        assert [c['case'] for c in trial['cases']] == plan['training_cases']
        assert all(c['finite'] for c in trial['cases'])
        reduced_loss = math.fsum(c['mean_squared_error'] for c in trial['cases']) / 4
        assert reduced_loss == trial['objective']
        changed = []
        for original in sorted(prototype.rglob('*')):
            if original.is_file():
                rel = original.relative_to(prototype)
                if sha(original) != sha(folder / 'include' / rel):
                    changed.append(str(rel))
        assert changed == ([] if trial['exponent'] == 8. else ['focus/dynamics.hpp'])
        source_checks.append(dict(trial=trial['trial'], changed_headers=changed,
                                  library_and_training_pins_pass=True))
    best = min(trace, key=lambda t: (t['objective'], abs(t['exponent'] - 8.)))
    if best['objective'] >= trace[0]['objective'] * (1. - 1e-12):
        best = trace[0]
    assert best['trial'] == trained['selected_trial'] == frozen['selected_trial']
    assert best['exponent'] == trained['selected_exponent'] == frozen['selected_exponent']
    assert sha(R / 'candidate/libcandidate.dylib') == best['library_sha256']
    assert all(sha(p) == sha(R / 'candidate/include' / p.relative_to(Path(best['source']) / 'include'))
               for p in (Path(best['source']) / 'include').rglob('*') if p.is_file())
    assert all(c['exact_p8_baseline'] for c in trace[0]['cases'])
    spread = (max(t['objective'] for t in trace) - min(t['objective'] for t in trace)) / trace[0]['objective']
    assert spread == trained['loss_range_fraction']

    rows = {n: read(R / 'reserved-validation/cases' / (n + '.json'))
            for n in plan['reserved_panel']}
    assert len(rows) == 21
    strict_losses, material, clipping, raw_hashes = [], [], [], []
    original_named, supplemental, record_count = 0, 0, 0
    for name, row in rows.items():
        assert row['baseline'] == case_by_name[name]['baseline']
        assert len(row['baseline']['records']) == len(row['candidate']['records'])
        for ix, (old, new) in enumerate(zip(row['baseline']['records'], row['candidate']['records'])):
            for key in ['kind', 'label', 'bounds', 'quantity']:
                assert old.get(key) == new.get(key)
            assert old['strict'] == (old['relative_rms'] <= 1e-4 and old['peak_error'] <= 1e-4)
            assert new['strict'] == (new['relative_rms'] <= 1e-4 and new['peak_error'] <= 1e-4)
            if old['strict'] and not new['strict']:
                strict_losses.append([name, ix])
            bad = [k for k, tol in [('relative_rms', 1e-10), ('peak_error', 1e-8)]
                   if new[k] - old[k] > max(.001, .05 * old[k]) + tol]
            if bad:
                material.append(dict(case=name, record=ix, quantities=bad))
            record_count += 1
            if ix:
                if new['kind'] == 'supplemental_alias':
                    supplemental += 1
                else:
                    original_named += 1
        for convention, count in row['baseline']['unexpected_clipped_channel_samples'].items():
            if row['candidate']['unexpected_clipped_channel_samples'][convention] > count:
                clipping.append([name, convention])
        assert row['all_candidate_audio_discarded']
        assert all(x['before'] == x['after'] == 0 for x in row['latency_readbacks'])
        cached = np.load(case_by_name[name]['baseline_output'], allow_pickle=False)
        assert cached.dtype == np.float32
        baseline_raw_sha = hashlib.sha256(cached.tobytes()).hexdigest()
        raw_hashes.append(dict(case=name, baseline_raw_sha256=baseline_raw_sha,
                               candidate_raw_sha256=row['output_raw_sha256'],
                               bitexact=baseline_raw_sha == row['output_raw_sha256']))
        del cached
        assert sha(R / 'reserved-validation/cases' / (name + '.json')) == outcome['cases'][name]['sha256']

    def average(names):
        # Independent scalar reducer; matches the original arithmetic order without importing the scorer.
        return {v: {k: float(np.mean([rows[n][v]['records'][0][k] for n in names]))
                    for k in ['absolute_rms', 'relative_rms', 'peak_error']}
                for v in ['baseline', 'candidate']}
    pm, tm = average(plan['reserved_panel']), average(plan['reserved_target_cases'])
    assert pm == panel['panel_means'] and tm == panel['target_means']
    mean_pass = all(pm['candidate'][k] <= pm['baseline'][k] + tol
                    for k, tol in [('absolute_rms', 1e-10), ('relative_rms', 1e-10), ('peak_error', 1e-8)])
    target_pass = (tm['candidate']['absolute_rms'] <= tm['baseline']['absolute_rms'] * .99
                   and tm['candidate']['relative_rms'] <= tm['baseline']['relative_rms'] * .99 + 1e-10
                   and tm['candidate']['peak_error'] <= tm['baseline']['peak_error'] + 1e-8)
    assert not strict_losses and not material and not clipping
    assert mean_pass and not target_pass
    assert outcome['coverage'] == dict(full=21, original_named=original_named,
                                        supplemental_prefix_aliases=supplemental)
    assert not outcome['full248_evaluated'] and not outcome['development_eligible']
    assert outcome['primary_target_pass'] == target_pass
    assert all(r['bitexact'] for r in raw_hashes)
    assert not failures
    audit = dict(complete=True, all_pass=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 method='Offline independent reducer; no shared scorer imported; no DSP/reference calls or audio writes.',
                 frozen_pin_checks=pin_checks,
                 training=dict(evaluations=len(trace), order_and_golden_updates_pass=True,
                               casewise_objective_reduction_pass=True, source_checks=source_checks,
                               selected_trial=best['trial'], selected_exponent=best['exponent'],
                               selected_argmin_and_tie_rule_pass=True, candidate_exact_trial_copy=True,
                               fractional_mse_improvement=(trace[0]['objective'] - best['objective']) / trace[0]['objective'],
                               loss_range_fraction=spread,
                               near_flat_minimum_not_precise_exponent_identification=True),
                 reserved=dict(full=len(rows), original_named=original_named,
                               supplemental_prefix_aliases=supplemental, total_records=record_count,
                               strict_losses=strict_losses, material_regressions=material,
                               clipping_count_increases=clipping, panel_means=pm, target_means=tm,
                               primary_target_pass=target_pass, regression_gates_pass=mean_pass,
                               baseline_bitexact_streams=sum(r['bitexact'] for r in raw_hashes),
                               raw_hash_comparisons=raw_hashes, all_API_latency_readbacks_zero=True),
                 new_renders=0, new_reference_calls=0, retained_audio_arrays=0, failures=failures)
    with (R / 'AUDIT.json').open('x') as f:
        f.write(json.dumps(audit, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(all_pass=True, training_evaluations=len(trace),
                          reserved_streams=len(rows), all_reserved_bitexact=True,
                          strict_losses=0, material_regressions=0, clipping_increases=0,
                          target_pass=False), allow_nan=False))


if __name__ == '__main__':
    main()
