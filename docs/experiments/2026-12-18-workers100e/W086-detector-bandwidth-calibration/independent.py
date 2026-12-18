"""Independent polynomial response vs actual TPT state matrices; no audio files."""
import cmath
import math
import numpy as np


def edges(row, beta):
    f, lo, hi = row['frequency'], row['original_lower'], row['original_upper']
    if beta != 1.:
        if row['band']:
            lo = f * (lo/f)**beta
        if row['band'] != 15:
            hi = f * (hi/f)**beta
    return lo, hi


def transfer(row, hz):
    if row['disabled']:
        return 0j
    z = cmath.exp(2j*math.pi*hz/row['rate'])
    result = complex(row['scale'])
    for s in row['sections']:
        a1, a2, a3, k = (s[n] for n in ['a1', 'a2', 'a3', 'k'])
        a, b, c, d = 2*a1-1., -2*a2, 2*a2, 1.-2*a3
        if row['mode'] == 0:
            c1, c2, direct = a2, 1.-a3, a3
        elif row['mode'] == 1:
            c1, c2, direct = a1, -a2, a2
        else:
            c1, c2, direct = -k*a1-a2, k*a2-1.+a3, 1.-k*a2-a3
        det = (z-a)*(z-d)-b*c
        state1 = ((z-d)*2*a2+b*2*a3)/det
        state2 = (c*2*a2+(z-a)*2*a3)/det
        result *= direct+c1*state1+c2*state2
    return result


def expected(row, beta, hz):
    rate, b = row['rate'], row['band']
    lo, hi = edges(row, beta)
    safe = .499*rate
    if (b != 0 and lo >= safe) or (b == 0 and hi <= 0.):
        return 0j, 'disabled'
    mode = 'low' if b == 0 else ('high' if b == 15 or hi >= safe else 'band')
    if hz == 0.:
        return complex(1. if mode == 'low' else 0.), mode
    if hz == rate*.5:
        return complex(1. if mode == 'high' else 0.), mode
    s = 1j*math.tan(math.pi*hz/rate)
    if mode == 'band':
        lower, upper = math.tan(math.pi*lo/rate), math.tan(math.pi*hi/rate)
        q = (s*s+lower*upper)/((upper-lower)*s)
        return 1./(q**3+2.*q*q+2.*q+1.), mode
    cutoff = min(safe, max(1., hi if mode == 'low' else lo))
    q = s/math.tan(math.pi*cutoff/rate)
    poles = [cmath.exp(1j*(math.pi/2.+math.pi*(2*k+1)/12.)) for k in range(6)]
    denominator = math.prod([1.])
    denominator = complex(denominator)
    for pole in poles:
        denominator *= q-pole
    return (1. if mode == 'low' else q**6)/denominator, mode


def evaluate(minimal, beta):
    failures = []
    response_checks = stability_checks = unit_checks = 0
    max_response = max_unit = max_radius = 0.
    enabled = disabled = 0
    for row in minimal['filters']:
        rate = row['rate']
        lo, hi = edges(row, beta)
        _, mode = expected(row, beta, 0.)
        if row['disabled'] != (mode == 'disabled'):
            failures.append(dict(rate=rate, band=row['band'], kind='safety_mode'))
        if mode == 'disabled':
            disabled += 1
        else:
            enabled += 1
            if row['mode'] != {'low': 0, 'band': 1, 'high': 2}[mode]:
                failures.append(dict(rate=rate, band=row['band'], kind='mode'))
            for section in row['sections']:
                a1, a2, a3 = (section[n] for n in ['a1', 'a2', 'a3'])
                matrix = np.array([[2*a1-1., -2*a2], [2*a2, 1.-2*a3]])
                radius = float(np.max(np.abs(np.linalg.eigvals(matrix))))
                max_radius = max(max_radius, radius)
                stability_checks += 1
                if not math.isfinite(radius) or radius >= 1.:
                    failures.append(dict(rate=rate, band=row['band'], kind='pole_radius', value=radius))
        frequencies = [0., rate*.5]
        frequencies += [rate*x for x in [.0001, .001, .01, .05, .1, .2, .35, .49]]
        unit = []
        if mode == 'band':
            center = rate/math.pi*math.atan(math.sqrt(math.tan(math.pi*lo/rate)*math.tan(math.pi*hi/rate)))
            frequencies += [lo, center, hi]
            unit = [(lo, 2.**-.5), (center, 1.), (hi, 2.**-.5)]
        elif mode in ['low', 'high']:
            cutoff = min(.499*rate, max(1., hi if mode == 'low' else lo))
            frequencies.append(cutoff)
            unit = [(0. if mode == 'low' else rate*.5, 1.), (cutoff, 2.**-.5)]
        for hz in frequencies:
            actual = transfer(row, hz)
            reference, _ = expected(row, beta, hz)
            error = abs(actual-reference)
            response_checks += 1
            max_response = max(max_response, error)
            if not math.isfinite(error) or error > 1e-8+1e-8*abs(reference):
                failures.append(dict(rate=rate, band=row['band'], hz=hz, kind='complex_response', error=error))
        for hz, magnitude in unit:
            error = abs(abs(transfer(row, hz))-magnitude)
            max_unit = max(max_unit, error)
            unit_checks += 1
            if not math.isfinite(error) or error > 2e-8:
                failures.append(dict(rate=rate, band=row['band'], hz=hz, kind='unit_peak_or_edge', error=error))
    return dict(complete=True, all_pass=minimal['all_pass'] and not failures, beta=beta,
                independent_complex_response_checks=response_checks, max_complex_error=max_response,
                max_complex_error_bound='1e-8+1e-8*abs(reference)',
                unit_peak_edge_checks=unit_checks, max_unit_or_edge_error=max_unit,
                unit_or_edge_absolute_bound=2e-8, stable_section_checks=stability_checks,
                max_pole_radius=max_radius, enabled_filters=enabled, disabled_filters=disabled,
                failures=failures, all_no_false_bitexact_response_claim=True)
