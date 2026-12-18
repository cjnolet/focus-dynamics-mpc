from pathlib import Path
import ctypes
from decimal import Decimal, localcontext
import itertools
import math

R = Path(__file__).resolve().parent


def decimal_reference(old, previous, current, attack, release, permit_switch=True):
    # Separate residual-solution implementation. Find a crossing by bisection,
    # rather than using the candidate's analytic log1p crossing expression.
    with localcontext() as context:
        context.prec = 70
        old, previous, current, attack, release = map(Decimal.from_float, (old, previous, current, attack, release))
        one, zero = Decimal(1), Decimal(0)
        slope, residual = current-previous, previous-old
        starts_attack = residual >= zero
        tau = -one/(one-(attack if starts_attack else release)).ln()
        def remaining(t):
            return slope*tau+(residual-slope*tau)*(-t/tau).exp()
        if permit_switch and residual == zero and slope < zero:
            tau = -one/(one-release).ln()
            return float(current-slope*tau*(one-(-one/tau).exp())), True
        endpoint = remaining(one)
        if permit_switch and residual*endpoint < zero:
            low, high = zero, one
            for _ in range(180):
                middle = (low+high)/2
                if (remaining(middle) >= zero) == starts_attack:
                    low = middle
                else:
                    high = middle
            crossing = (low+high)/2
            second_tau = -one/(one-(release if starts_attack else attack)).ln()
            final_residual = slope*second_tau*(one-(-(one-crossing)/second_tau).exp())
            return float(current-final_residual), True
        return float(current-endpoint), False


def rk4(old, previous, current, attack, release):
    attack_rate, release_rate = -math.log1p(-attack), -math.log1p(-release)
    steps, value = 16384, old
    step = 1./steps
    def rhs(t, energy):
        residual = previous+(current-previous)*t-energy
        return residual*(attack_rate if residual >= 0. else release_rate)
    for n in range(steps):
        t = n*step
        a = rhs(t, value)
        b = rhs(t+step*.5, value+a*step*.5)
        c = rhs(t+step*.5, value+b*step*.5)
        d = rhs(t+step, value+c*step)
        value += step*(a+2*b+2*c+d)/6.
    return value


def execute():
    library = ctypes.CDLL(str(R/'librule.dylib'))
    update = library.w061_update
    update.argtypes = [ctypes.c_double]*5
    update.restype = ctypes.c_double
    cases = [(old, previous, current, attack, release)
             for attack, release, old, previous, current in itertools.product(
                 (1e-6, .001, .01, .125), (2e-6, .0002, .02, .1),
                 (0., .2, 1.), (0., .3, 1.), (0., .2, 1.))]
    for attack, release in [(1e-9, .01), (.125, 1e-9), (.01, .001)]:
        cases.extend([(.7, .7, 0., attack, release), (.7, .7, 1., attack, release), (.7, .7, .7, attack, release)])
        tau = -1./math.log1p(-attack)
        for duration in (1e-12, 1.-1e-12, 1., 1.+1e-12):
            previous, current = .8, .2
            residual = -(current-previous)*tau*math.expm1(duration/tau)
            cases.append((previous-residual, previous, current, attack, release))
    max_error = 0.
    failures = crossings = crossing_changes = constant_checks = 0
    for row in cases:
        actual = update(*row)
        reference, crossed = decimal_reference(*row)
        frozen, _ = decimal_reference(*row, permit_switch=False)
        error = abs(actual-reference)
        max_error = max(max_error, error)
        tolerance = 2e-12*max(1., *row[:3])
        failures += not math.isfinite(actual) or error > tolerance
        crossings += crossed
        crossing_changes += crossed and abs(actual-frozen) > 1e-12
        constant_checks += row[1] == row[2]
    ode_rows = [(.2, .3, 0., .125, .001), (.2, 0., 1., .125, .001),
                (.7, .7, 0., .01, .001), (.7, .7, 1., .01, .001),
                (1., 0., 0., .125, .1), (0., 1., 1., .125, .001),
                (.2, .3, 0., .001, .1), (.2, 0., 1., .001, .1)]
    max_ode_error = 0.
    for row in ode_rows:
        error = abs(update(*row)-rk4(*row))
        max_ode_error = max(max_ode_error, error)
        failures += error > 5e-10
    failures += crossings == 0 or crossing_changes == 0
    return dict(complete=True, all_pass=failures == 0, failures=int(failures),
                decimal_precision_digits=70, scalar_rows=len(cases),
                decimal_bisection_steps=180, crossing_rows=int(crossings),
                crossing_rows_changed_from_same_initial_branch_frozen_FOH=int(crossing_changes),
                constant_forcing_rows=constant_checks, max_decimal_absolute_error=max_error,
                rk4_rows=len(ode_rows), rk4_steps_per_row=16384, max_rk4_absolute_error=max_ode_error,
                tolerances=dict(decimal='2e-12*max(1,old,previous,current)', rk4=5e-10),
                scalar_validation_only=True, audio_arrays_saved=0)
