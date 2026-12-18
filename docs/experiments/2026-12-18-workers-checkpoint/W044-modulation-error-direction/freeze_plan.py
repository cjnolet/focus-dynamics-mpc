"""Freeze W044 before reading any new error-direction scientific values."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import shutil
import analyze_direction as D

R, W037 = D.R, D.W037
seal = D.read(W037 / 'FINAL-PINS.json')
pins = {}
for category in ('lane_pins', 'external_pins'):
    for p, expected in seal[category].items():
        assert D.sha(p) == expected, p
        pins[p] = expected
pins[str(W037 / 'FINAL-PINS.json')] = D.sha(W037 / 'FINAL-PINS.json')
for name in ('analyze_direction.py', 'audit_raw_fourier.py', 'freeze_plan.py'):
    ast.parse((R / name).read_text())
    pins[str(R / name)] = D.sha(R / name)
for name in ('SYNTHETIC.json', 'AUDIT-SYNTHETIC.json'):
    assert D.read(R / name)['complete']
    pins[str(R / name)] = D.sha(R / name)
assert shutil.disk_usage(R).free >= 4 * 1024**3
proposal = D.read(W037 / 'ORACLE-PROPOSAL-FREEZE.json')
value = dict(complete=True, worker='W044-modulation-error-direction', experiment_count=1,
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    frozen_before_new_direction_values=True,
    interruption='Parent reported transport disconnect before any W044 science/output/process existed; same task resumed, no variant or new experiment.',
    hypothesis='Hard/Speed1 declared modulation-bin error is at least75% radial AND at least75% of radial error energy is in bins where abs(E056)>abs(reference).',
    contrary='Failure of either75% gate does not support excess radial modulation. No fallback subset/window/gate or fitted source candidate.',
    primary='Hard/Speed1 ONLY; other3pairs plus16carrier/63modulation/79union bins and4crosscontrasts descriptive, all retained.',
    case_order=proposal['design']['order'], window=[67200, 115200], rate=48000,
    frequencies=proposal['all_measured_frequencies_hz'],
    modulation_bins=proposal['modulation_frequencies_hz'], modulation_origins=proposal['modulation_origins'],
    protocol='Use exact W037 matched MID-only subtraction and pinned raw absolute-index Fourier coefficients. No gain/time/phase fit, alignment, waveform rescale/taper/resample/extra reset/preroll/audio FIFO/clipped omission.',
    equations=dict(error='.5*abs(F-R)^2', radial='.5*(abs(F)-abs(R))^2',
        angular='2*abs(F)*abs(R)*sin(.5*arg(F*conj(R)))^2',
        excess='sum radial where abs(F)>abs(R); deficit where <; equality separate. Exact sign/no threshold exclusion.',
        fractions='radial/sum complex error; excess radial/sum radial. Null+defined/zero flags if denominator0.',
        crosscontrasts='Hard1-Hard25, Soft1-Soft25, Hard1-Soft1, Hard25-Soft25; powers, magnitude powers and shares, ratios only when denominator nonzero.'),
    physical_flags='Inherited1e-8 projected error RMS diagnostic floor (power1e-16); report for each group/bin and radial part, omit no bin. Phase undefined if either coefficient magnitude<=1e-12. No measured capture noise floor/repeat variance.',
    interpretation='Numerical primary requires both75% gates; interpretation also requires original W037 differential guards and modulation-error RMS>=1e-8. Quantized INPUT spurs retained quantitatively; do not infer pure LTI, modulation origin, internal vendor architecture or audibility.',
    auditor='Before result sealing: independent synthetic complex/cartesian radial-angular identities + independent raw math.fsum trig all79bins/input/ref/E056 on all4pairs. Audit-only authorized four E056 probe rerenders immutable lib/raw128/freshcore/actual controls, exact W037 output hash; pinned exactzero controlSIDE establishes model differential. Raw reference subtraction reads matched control. No saves; discard each pair.',
    auditor_tolerances=dict(complex_coefficient=2e-12, summed_power=1e-18),
    original_metrics='All88stereo+40SIDE+40MID window records remain unchanged through W037 RESULT/FINAL-PINS. This followup creates no source candidate/acceptance claim.',
    host='PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py',
    library=str(R.parent / 'libcurrent-main.dylib'), pins=pins,
    storage='Sparse scalar JSON/scripts/report only; never save transient model audio/derived dense vectors, no plugin loads/captures/Git/device/source edits.')
D.write(R / 'PLAN-FREEZE.json', value)
print('W044_PLAN_FROZEN', D.sha(R / 'PLAN-FREEZE.json'))
