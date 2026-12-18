from pathlib import Path
import ctypes
from decimal import Decimal, localcontext
import itertools
import math

R = Path(__file__).resolve().parent
U = 2.**-53


def reference(old, instantaneous, attack, release):
    with localcontext() as context:
        context.prec = 90
        old, instantaneous, attack, release = map(Decimal.from_float, (old, instantaneous, attack, release))
        if instantaneous > old:
            return old+(instantaneous-old)*attack
        if instantaneous == 0:
            return old+(instantaneous-old)*release
        if instantaneous == old:
            return old
        # Independent convex sum and exact coefficient complement, unlike the
        # candidate's subtractive old^2 + (2r-r^2)*(instant^2-old^2).
        decay = (Decimal(1)-release)**2
        return (decay*old**2+(Decimal(1)-decay)*instantaneous**2).sqrt()


def execute():
    library = ctypes.CDLL(str(R/'librule.dylib'))
    update = library.w079_update
    update.argtypes = [ctypes.c_double, ctypes.c_double, ctypes.c_float, ctypes.c_float]
    update.restype = ctypes.c_double
    coefficients = [float(ctypes.c_float(v).value) for v in [1e-7, 1e-5, .0001, .001, .0125]]
    levels = [0., 1e-140, 1e-30, .001, .5, 4., 1e100]
    failures = rows = falling = 0
    max_scaled_error = max_error = 0.
    for old, instant, attack, release in itertools.product(levels, levels, coefficients, coefficients):
        actual = update(old, instant, attack, release)
        expected = float(reference(old, instant, attack, release))
        scale = max(old, instant)
        # At most two squares, coefficient product/subtraction, difference,
        # multiply/add, sqrt and rounding; r<=.0125 keeps q>=.975*old^2
        # on falling branches. 32u*scale conservatively exceeds the propagated
        # first-order operation bound. All nonzero square operands are normal.
        budget = 32*U*scale
        error = abs(actual-expected)
        failures += not math.isfinite(actual) or error > budget
        max_error = max(max_error, error)
        max_scaled_error = max(max_scaled_error, error/max(scale, 1e-300))
        rows += 1
        falling += 0 < instant < old
    # Independent high-precision recurrent state. Each branch is nonexpansive
    # in old on its branch domain; absolute local bounds therefore add, rather
    # than demanding floating-point equality or an arbitrary fixed epsilon.
    sequence_samples = 0
    max_sequence_error = max_sequence_error_fraction_of_budget = 0.
    for attack, release in [(coefficients[0], coefficients[-1]), (coefficients[-1], coefficients[0]),
                            (coefficients[2], coefficients[3])]:
        actual, expected, budget = .7, Decimal.from_float(.7), 0.
        with localcontext() as context:
            context.prec = 90
            for n in range(4096):
                instant = [0., .2, 1., .05][(n//128)%4]
                scale = max(actual, instant)
                actual = update(actual, instant, attack, release)
                # Retain Decimal state rather than rounding it between samples.
                i, a, r = map(Decimal.from_float, (instant, attack, release))
                if i > expected:
                    expected += (i-expected)*a
                elif i == 0:
                    expected += (i-expected)*r
                elif i != expected:
                    decay = (Decimal(1)-r)**2
                    expected = (decay*expected**2+(1-decay)*i**2).sqrt()
                budget += 32*U*scale
                error = abs(actual-float(expected))
                failures += not math.isfinite(actual) or error > budget
                max_sequence_error = max(max_sequence_error, error)
                max_sequence_error_fraction_of_budget = max(max_sequence_error_fraction_of_budget, error/budget)
                sequence_samples += 1
    return dict(complete=True, all_pass=failures == 0, failures=int(failures),
                decimal_precision_digits=90, scalar_rows=rows, positive_falling_rows=falling,
                scalar_max_absolute_error=max_error, scalar_max_scale_relative_error=max_scaled_error,
                recurrent_samples=sequence_samples, recurrent_max_absolute_error=max_sequence_error,
                recurrent_max_error_fraction_of_budget=max_sequence_error_fraction_of_budget,
                numerical_budget='32*2^-53*max(old,instant) per update; accumulated for nonexpansive recurrences',
                domain='nonnegative finite levels through1e100, nonzero levels>=1e-140; represented binary32 coefficients1e-7..0.0125',
                no_floating_point_exactness_required_for_changed_branch=True, audio_arrays_saved=0)
