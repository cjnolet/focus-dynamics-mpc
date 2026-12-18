"""Additive independent scalar/raw audit; no model, sample selection or gate change."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import hashlib
import itertools
import json
import math
import struct

R = Path(__file__).resolve().parent
ROOT = R.parent
CAPTURE = ROOT / 'oracle05-bypass-history/reference'


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def raw64(path, event):
    with Path(path).open('rb') as f:
        f.seek(event * 8)
        data = f.read(64 * 8)
    assert len(data) == 64 * 8
    return list(struct.iter_unpack('<ff', data))


def ulp32(value):
    bits = struct.unpack('<I', struct.pack('<f', abs(value)))[0]
    exponent = (bits >> 23) & 255
    assert exponent != 255
    return math.ldexp(1., exponent - 150) if exponent else math.ldexp(1., -149)


def main():
    result = read(R / 'REFERENCE-RESULT.json')
    plan = read(R / 'ORACLE-PROPOSAL-FREEZE.json')
    execution = read(R / 'REFERENCE-EXECUTION-FREEZE.json')
    acquisition = read(CAPTURE.parent / 'ACQUISITION-RESULT.json')
    report = read(CAPTURE / 'HOST-REPORT.json')
    cases = read(CAPTURE / 'capture-plan.json')['cases']
    output = {c['name']: CAPTURE / c['output'] for c in report['cases']}
    for p, expected in (plan['pins'] | execution['pins']).items():
        assert sha(p) == expected, p
    for row in acquisition['cases']:
        assert sha(row['reference_raw']) == row['reference_raw_sha256']
    assert acquisition['new_reference_streams'] == 12
    assert acquisition['cached_validation_streams'] == 1
    assert all(q['API0'] and q['readbacks_matched'] and q['source_shape_valid'] for q in acquisition['cases'])
    kernels, uncertainty = {}, {}
    for c in cases:
        if c['side_offset'] is None:
            continue
        control = raw64(output[c['matched_control']], c['side_event'])
        probe = raw64(output[c['name']], c['side_event'])
        key = c['history'], c['side_offset']
        kernels[key] = [((a - b) - (x - y)) / (2 * c['side_amplitude'])
                        for (a, b), (x, y) in zip(probe, control)]
        uncertainty[key] = [(ulp32(a) + ulp32(b) + ulp32(x) + ulp32(y)) / (4 * c['side_amplitude'])
                            for (a, b), (x, y) in zip(probe, control)]
    audited, delta = [], 0.
    for q in result['history_contrasts']['reference']['rows']:
        a, b = q['histories']
        ka, kb = kernels[a, q['side_offset']], kernels[b, q['side_offset']]
        ua, ub = uncertainty[a, q['side_offset']], uncertainty[b, q['side_offset']]
        error = [x - y for x, y in zip(ka, kb)]
        guard = [.001 + x + y for x, y in zip(ua, ub)]
        peak = max(abs(e) for e in error)
        excess = max(abs(e) - g for e, g in zip(error, guard))
        bad = sum(abs(e) > g for e, g in zip(error, guard))
        ep, rp = math.fsum(e*e for e in error), math.fsum(x*x for x in kb)
        actual = dict(peak_error=peak, absolute_rms=math.sqrt(ep / 64),
                      relative_rms=math.sqrt(ep) / max(math.sqrt(rp), 1e-20),
                      rounding_guarded_excess_peak=excess)
        expected = q['windows']['first64']
        delta = max(delta, *(abs(actual[k] - expected[k]) for k in actual))
        assert delta <= 2e-12
        assert bad == expected['taps_exceeding_gate']
        assert (bad == 0) == expected['practical_invariance_pass']
        audited.append(dict(histories=[a,b], side_offset=q['side_offset'],
                            first64_metrics=actual, taps_exceeding_gate=bad))
    assert len(audited) == 9
    assert sum(r['taps_exceeding_gate'] > 0 for r in audited) == 5
    pins = {str(p): sha(p) for p in (R / 'audit.py', R / 'REFERENCE-RESULT.json',
            CAPTURE.parent / 'ROOT-ORACLE-FREEZE.json', CAPTURE.parent / 'ACQUISITION-RESULT.json')}
    out = dict(complete=True, independent_raw_reader='stdlibstruct littleendian binary32; directseek original first64frames',
               independent_reduction='Pythonfloat/math.fsum; independent binary32 exponent-derived ULP',
               frozen_pins_revalidated=True, root_acquisition_sha_checks=12,
               audited_reference_history_contrasts=9, max_scalar_numpy_delta=delta,
               primary_noninvariant_contrasts=5, same_frozen_primary_outcome=True,
               candidate_or_reference_calls=0, dense_audio_or_vectors_saved=False,
               reporting_key_note='features first_above_1e8_offset/last_above_1e8_offset mean abs(k)>1e-8, as the frozen code states; these descriptive names do not affect the gate.',
               rows=audited, pins=pins)
    with (R / 'INDEPENDENT-SCALAR-RAW-AUDIT.json').open('x') as f:
        f.write(json.dumps(out, indent=2, allow_nan=False) + '\n')
    print('W018_INDEPENDENT_AUDIT_PASS', delta)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
