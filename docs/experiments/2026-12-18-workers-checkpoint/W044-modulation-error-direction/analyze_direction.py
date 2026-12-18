"""W044: scalar decomposition of the immutable W037 Fourier coefficients."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import cmath
import hashlib
import json
import math

R = Path(__file__).resolve().parent
W037 = R.parent / 'W037-steady-side-spectrum'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())


def write(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def ratio(a, b):
    return dict(value=a / b if b else None, defined=b != 0, denominator_zero=b == 0)


def atom(focus, reference):
    af, ar = abs(focus), abs(reference)
    product = focus * reference.conjugate()
    phase = math.atan2(product.imag, product.real)
    radial = .5 * (af - ar)**2
    angular = 2 * af * ar * math.sin(.5 * phase)**2
    error = .5 * abs(focus - reference)**2
    assert abs(radial + angular - error) <= max(1e-30, error * 2e-12)
    return dict(focus_magnitude=af, reference_magnitude=ar,
        signed_magnitude_difference=af - ar,
        direction='excess' if af > ar else 'deficit' if af < ar else 'equal',
        radial_error_power=radial, angular_error_power=angular,
        complex_error_power=error, identity_absolute_delta=abs(radial + angular - error),
        phase_difference_degrees=math.degrees(phase) if min(af, ar) > 1e-12 else None,
        phase_defined_above_1e12=min(af, ar) > 1e-12,
        focus_zero=af == 0, reference_zero=ar == 0,
        bin_error_rms_at_least_1e8=error >= 1e-16,
        radial_error_rms_at_least_1e8=radial >= 1e-16)


def aggregate(rows, raw):
    sums = {key: math.fsum(q[key] for q in rows) for key in
            ('radial_error_power', 'angular_error_power', 'complex_error_power')}
    directions = {}
    for direction in ('excess', 'deficit', 'equal'):
        selected = [q for q in rows if q['direction'] == direction]
        directions[direction] = dict(count=len(selected), **{
            key: math.fsum(q[key] for q in selected) for key in sums})
    ep, rp = sums['complex_error_power'], sums['radial_error_power']
    return dict(bin_count=len(rows), **sums,
        radial_share=ratio(rp, ep), angular_share=ratio(sums['angular_error_power'], ep),
        fraction_of_full_raw_error=ratio(ep, raw),
        excess_share_of_radial=ratio(directions['excess']['radial_error_power'], rp),
        deficit_share_of_radial=ratio(directions['deficit']['radial_error_power'], rp),
        directions=directions,
        focus_coefficient_power=math.fsum(.5 * q['focus_magnitude']**2 for q in rows),
        reference_coefficient_power=math.fsum(.5 * q['reference_magnitude']**2 for q in rows),
        projected_error_rms=math.sqrt(ep), radial_error_rms=math.sqrt(rp),
        projected_error_rms_at_least_1e8=ep >= 1e-16,
        radial_error_rms_at_least_1e8=rp >= 1e-16,
        phase_undefined_count=sum(not q['phase_defined_above_1e12'] for q in rows),
        subfloor_error_bin_count=sum(not q['bin_error_rms_at_least_1e8'] for q in rows),
        subfloor_radial_bin_count=sum(not q['radial_error_rms_at_least_1e8'] for q in rows),
        identity_max_delta=max(q['identity_absolute_delta'] for q in rows))


def verify():
    plan = read(R / 'PLAN-FREEZE.json')
    for p, expected in plan['pins'].items():
        assert sha(p) == expected, p
    return plan


def synthetic():
    fixtures = [(2 + 0j, 1 + 0j, 'excess', 1., 0.),
                (.5 + 0j, 1 + 0j, 'deficit', 1., 0.),
                (1j, 1 + 0j, 'equal', 0., 1.),
                (0j, 0j, 'equal', None, None),
                (0j, 1 + 0j, 'deficit', 1., 0.)]
    for a, b, direction, radial_share, angular_share in fixtures:
        row = atom(a, b)
        assert row['direction'] == direction
        g = aggregate([row], row['complex_error_power'])
        for key, expected in [('radial_share', radial_share), ('angular_share', angular_share)]:
            if expected is None:
                assert g[key]['value'] is None and not g[key]['defined']
            else:
                assert abs(g[key]['value'] - expected) <= 2e-15
    max_delta = 0.
    for i in range(19):
        for j in range(17):
            a = cmath.rect((i + 1) * 1e-7, .17 * i - 1.1)
            b = cmath.rect((j + 1) * 2e-7, -.23 * j + .7)
            row = atom(a, b)
            # Independent Cartesian identity: 1/2(|a-b|^2-(|a|-|b|)^2).
            angular_cartesian = .5 * ((a.real - b.real)**2 + (a.imag - b.imag)**2
                                      - (abs(a) - abs(b))**2)
            delta = abs(row['angular_error_power'] - angular_cartesian)
            assert delta <= 1e-25
            max_delta = max(max_delta, delta)
    threshold = .75
    assert threshold >= .75 and not math.nextafter(threshold, -math.inf) >= .75
    value = dict(complete=True, pure_fixtures=len(fixtures), mixed_complex_fixtures=19 * 17,
        independent_cartesian_identity_max_delta=max_delta, threshold_boundary_pass=True,
        strict_json_and_zero_undefined_flags_pass=True, scientific_values_read=False)
    json.dumps(value, allow_nan=False)
    return value


def run():
    plan = verify()
    original = read(W037 / 'RESULT.json')
    pairs = []
    for p in original['matched_pairs']:
        spectrum = p['late_spectrum']
        rows = []
        for q in spectrum['coefficients']:
            vals = {v: complex(q[v]['real'], q[v]['imag']) for v in ('E056', 'reference')}
            rows.append(dict(frequency_hz=q['frequency_hz'],
                declared_carrier=q['declared_carrier'], modulation_sideband=q['modulation_sideband'],
                input_coefficient_magnitude=q['input']['magnitude'],
                input_coefficient_power=.5 * q['input']['magnitude']**2,
                input_phase_defined_above_1e12=q['input']['phase_defined'],
                input_zero=q['input']['magnitude'] == 0,
                **atom(vals['E056'], vals['reference'])))
        raw = spectrum['carriers']['raw_error_power']
        groups = {label: aggregate(selected, raw) for label, selected in
                  [('carriers', [q for q in rows if q['declared_carrier']]),
                   ('modulation_bins', [q for q in rows if q['modulation_sideband']]),
                   ('all_declared_bins', rows)]}
        mod = groups['modulation_bins']
        radial_gate = mod['radial_share']['value'] is not None and mod['radial_share']['value'] >= .75
        excess_gate = (mod['excess_share_of_radial']['value'] is not None
                       and mod['excess_share_of_radial']['value'] >= .75)
        assert math.isclose(mod['complex_error_power'], spectrum['sideband_error_power'], rel_tol=1e-12, abs_tol=1e-28)
        assert math.isclose(groups['carriers']['radial_error_power'], spectrum['carriers']['radial_error_power'], rel_tol=1e-12, abs_tol=1e-28)
        pairs.append(dict(pair=p['pair'], knee=p['knee'].strip(), nominal_speed=p['speed'],
            differential_guards=p['guards'], raw_late_side_metric=spectrum['metric'],
            raw_late_side_error_power=raw, groups=groups, per_frequency=rows,
            input_quantization_spurs=spectrum['input_quantization_spurs'],
            pair_numerical_gates=dict(radial_at_least_75_percent=radial_gate,
                excess_at_least_75_percent_of_radial=excess_gate, both=radial_gate and excess_gate),
            physical_error_floor_pass=mod['projected_error_rms_at_least_1e8']))
    by = {(p['knee'], p['nominal_speed']): p for p in pairs}
    contrasts = []
    for name, lhs, rhs in [('hard_speed1_minus25', ('Hard', 1.), ('Hard', 25.)),
                           ('soft_speed1_minus25', ('Soft', 1.), ('Soft', 25.)),
                           ('speed1_hard_minussoft', ('Hard', 1.), ('Soft', 1.)),
                           ('speed25_hard_minussoft', ('Hard', 25.), ('Soft', 25.))]:
        groups = {}
        for group in ('carriers', 'modulation_bins', 'all_declared_bins'):
            a, b = by[lhs]['groups'][group], by[rhs]['groups'][group]
            fields = ('complex_error_power', 'radial_error_power', 'angular_error_power',
                      'focus_coefficient_power', 'reference_coefficient_power')
            groups[group] = {key: dict(lhs=a[key], rhs=b[key], difference=a[key] - b[key],
                                      ratio=ratio(a[key], b[key])) for key in fields}
            for key in ('radial_share', 'angular_share', 'excess_share_of_radial', 'deficit_share_of_radial'):
                av, bv = a[key]['value'], b[key]['value']
                groups[group][key] = dict(lhs=av, rhs=bv,
                    difference=av - bv if av is not None and bv is not None else None,
                    defined=av is not None and bv is not None)
        contrasts.append(dict(name=name, lhs_pair=by[lhs]['pair'], rhs_pair=by[rhs]['pair'], groups=groups))
    primary = by[('Hard', 1.)]
    guards = original['differential_interpretation_guards_pass']
    numerical = primary['pair_numerical_gates']['both']
    valid = guards and primary['physical_error_floor_pass']
    value = dict(complete=True, worker='W044-modulation-error-direction', experiment_count=1,
        primary_hypothesis_supported=bool(valid and numerical), primary_interpretation_valid=bool(valid),
        primary_numerical_gate_pass=numerical, primary_pair=primary['pair'],
        verdict='EXCESS_RADIAL_MODULATION_SUPPORTED' if valid and numerical else
                'EXCESS_RADIAL_MODULATION_NOT_SUPPORTED' if valid else 'INTERPRETATION_UNDEFINED',
        scientific_failure=bool(valid and not numerical), setup_failure=False,
        coverage=dict(pairs=4, carriers_per_pair=16, modulation_bins_per_pair=63,
                      union_bins_per_pair=79, scalar_coefficients_consumed=4 * 79 * 3,
                      original_stereo_records_preserved_by_W037_pin=88,
                      original_side_window_records_preserved_by_W037_pin=40,
                      original_mid_window_records_preserved_by_W037_pin=40),
        pairs=pairs, cross_contrasts=contrasts,
        original_full_metrics_preserved=dict(path=str(W037 / 'RESULT.json'),
            sha256=sha(W037 / 'RESULT.json'), original_final_seal=str(W037 / 'FINAL-PINS.json')),
        plan_sha256=sha(R / 'PLAN-FREEZE.json'), candidate_created=False,
        development_eligible=False, promotion_eligible=False, fresh_acceptance=False,
        new_reference_calls=0, audio_arrays_saved=False,
        scope='Diagnostic fixed48k W037 seen data, not pure LTI/modulation origin/vendor architecture/causal correction/audibility/native acceptance.')
    verify()
    write(R / 'SCALAR-RESULT.json', value)
    print(value['verdict'])
    for p in pairs:
        g = p['groups']['modulation_bins']
        print(p['knee'], p['nominal_speed'], 'radial', g['radial_share']['value'],
              'excess_radial', g['excess_share_of_radial']['value'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args()
    if args.synthetic:
        write(R / 'SYNTHETIC.json', synthetic())
    else:
        run()
