"""Independent scalar/uint32 review of the frozen W088 cached audit."""
from pathlib import Path
import hashlib
import json
import math
import sys

sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan = read(R / 'PLAN-FREEZE.json')
for path, digest in plan['pins'].items():
    assert sha(path) == digest, path
result = read(R / 'RESULT.json')
metadata = read(R / 'METADATA-PREFLIGHT.json')
checks, exact_plateaus, resolved = [], 0, 0
for group in metadata['groups']:
    entries = {v['name']: v for v in group['entries']}
    for row in result['families'][group['family']]['pairs']:
        left = np.fromfile(entries[row['left']]['reference'], np.float32).reshape(-1, 2)
        right = np.fromfile(entries[row['right']]['reference'], np.float32).reshape(-1, 2)
        exact = left.tobytes() == right.tobytes()
        assert exact == row['uint32_equal']
        start, end = group['windows']['first_burst40ms']
        # Independent scalar loop/fsum; no vectorized original reducer reused.
        excesses = []
        for a, b in zip(left[start:end].flat, right[start:end].flat):
            a, b = float(a), float(b)
            budget = 32. * (2. ** -24) * (abs(a) + abs(b)) + 1.e-12
            excesses.append(max(abs(a - b) - budget, 0.))
        rms = math.sqrt(math.fsum(e * e for e in excesses) / len(excesses))
        peak = max(excesses)
        fraction = sum(e > 0. for e in excesses) / len(excesses)
        original = next(v for v in row['records'] if v['label'] == 'first_burst40ms' and v['quantity'] == 'stereo')
        assert abs(rms - original['excess_rms']) <= 1e-15
        assert peak == original['excess_peak'] and fraction == original['above_budget_fraction']
        distinct = rms > 1e-8 and peak > 1e-7 and fraction > .001
        assert distinct == row['resolved']
        if row['kind'] == 'same_integer':
            assert exact and row['plateau'] and not distinct
            exact_plateaus += 1
        else:
            assert not exact and not row['plateau'] and distinct
            resolved += 1
        checks.append(dict(family=group['family'], requests=row['requests'], exact_uint32=exact,
            independent_excess_rms=rms, independent_excess_peak=peak,
            independent_above_budget_fraction=fraction, decision_reproduced=True))
        del left, right
assert exact_plateaus == 12 and resolved == 6
output = dict(complete=True, all_pass=True, independent_scalar_fsum=True,
    original_plan_unchanged=True, original_RESULT_unchanged=True, pairs=18,
    exact_full_stream_plateaus=exact_plateaus, resolved_half_boundary_jumps=resolved,
    no_new_scientific_rule=True, no_new_reference_call=True, checks=checks,
    pins={str(R / name): sha(R / name) for name in ('PLAN-FREEZE.json', 'RESULT.json',
        'METADATA-PREFLIGHT.json', 'ENGINEERING.json', 'audit.py')})
with (R / 'INDEPENDENT-SCALAR-AUDIT.json').open('x') as stream:
    stream.write(json.dumps(output, indent=2, allow_nan=False) + '\n')
