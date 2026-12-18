"""Scalar-only Decimal check of constant-input EMA recurrence rounding."""
from pathlib import Path
from decimal import Decimal, localcontext
import hashlib
import json
import math

R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def main():
    plan = read(R/'NUMERICAL-DIAGNOSTIC-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    rows = []
    for path in sorted((R/'cases').glob('kink-*.json')):
        case = read(path)
        for i, stream in enumerate([case['candidate']['stream']]+case['candidate']['past']):
            rate, frames = case['case']['rate'], stream['stop_frame']
            alpha = 1.-math.exp(-1./(rate*.300))
            with localcontext() as ctx:
                ctx.prec = 90
                sample = Decimal.from_float(case['input']['level'])
                power = sample*sample
                ideal = power*(Decimal(1)-(Decimal(1)-Decimal.from_float(alpha))**frames)
                raw = Decimal.from_float(stream['meter']['input_ema'])
                raw_error = abs(raw-ideal)
            rows.append(dict(case=case['id'], stream=i, rate=rate, frames=frames,
                raw_input_ema=stream['meter']['input_ema'], ideal_constant_input_ema_decimal=str(ideal),
                raw_recurrence_absolute_error=float(raw_error),
                raw_vs_closedform_max_power_difference=stream['meter']['closed_form_max_power_difference'],
                original_gate_failed=stream['meter']['closed_form_max_power_difference'] > 1e-12))
    result = dict(scalar_only=True, audio_decodes_or_renders=0, Decimal_precision=90,
        alpha='Exactbinary64 value1-exp(-1/(rate*.300)) usedbyrawmeter; convertedexactlytoDecimal',
        equation='Pideal=float32(level)^2*(1-(1-alpha)^stopFrame), noDSPorfit',
        rows=rows, max_raw_recurrence_absolute_error=max(r['raw_recurrence_absolute_error'] for r in rows),
        frozen_gate_remains_failed=True, no_threshold_change=True, no_audio_rerender=True,
        scope='Explains independent recurrence rounding only; cannot qualify model or waive any gate.')
    with (R/'NUMERICAL-DIAGNOSTIC.json').open('x') as f:
        f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(rows=len(rows), max_raw_recurrence_absolute_error=result['max_raw_recurrence_absolute_error'])))

if __name__ == '__main__':
    main()
