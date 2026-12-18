"""Seal the completed diagnostic; preserve original scalar outcome unchanged."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import analyze_direction as D

R = D.R
plan = D.verify()
data = D.read(R / 'SCALAR-RESULT.json')
audit = D.read(R / 'RAW-FOURIER-AUDIT.json')
assert data['complete'] and audit['complete'] and audit['all_pass']
assert data['coverage']['pairs'] == len(audit['pairs']) == 4
for p in R.glob('*.py'):
    ast.parse(p.read_text())
data['engineering_pass'] = True
data['partial_coverage'] = False
data['raw_fourier_audit'] = dict(path=str(R / 'RAW-FOURIER-AUDIT.json'),
    sha256=D.sha(R / 'RAW-FOURIER-AUDIT.json'), **audit)
data['synthetic_checks'] = {name: dict(path=str(R / name), sha256=D.sha(R / name),
    **D.read(R / name)) for name in ('SYNTHETIC.json', 'AUDIT-SYNTHETIC.json')}
data['physical_floor_caveat'] = ('1e-8 is a prospectively fixed physical diagnostic error-RMS floor, '
    'not an empirically estimated noise floor; no repeated capture variance measured. '
    'All bins included even when individual error or radial error lies below this floor.')
D.write(R / 'RESULT.json', data)

lines = ['# W044 — modulation error direction', '',
    'The frozen excess-model-modulation hypothesis is **not supported**. '
    'Hard/Speed 1 modulation-bin error is 77.6098% radial, passing the first 75% gate, '
    'but only 44.2648% of that radial energy occurs where current E056 magnitude exceeds '
    'the reference, failing the second 75% gate. The remaining 55.7352% is model deficit. '
    'Both directions are substantial; this does not justify a uniform modulation-amplitude correction.', '',
    'The four matched pairs use every one of W037’s 63 declared ±2/4 kHz modulation bins. '
    'Percentages below retain the full raw late differential SIDE error as the first denominator; '
    'radial/angular and excess/deficit percentages use their explicitly labeled projected denominators.', '',
    '| Knee | Speed | Modulation error / raw error | Radial / modulation error | Excess / radial | Deficit / radial | Modulation error RMS |',
    '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
for p in data['pairs']:
    g = p['groups']['modulation_bins']
    lines.append(f"| {p['knee']} | {p['nominal_speed']:g} | {100*g['fraction_of_full_raw_error']['value']:.6f}% | "
        f"{100*g['radial_share']['value']:.6f}% | {100*g['excess_share_of_radial']['value']:.6f}% | "
        f"{100*g['deficit_share_of_radial']['value']:.6f}% | {g['projected_error_rms']:.9g} |")
lines += ['', 'All four modulation-group errors exceed the frozen 1e−8 RMS physical diagnostic floor, '
    'and every original W037 differential MID/pre-probe guard passes. None of the other three pairs '
    'passes both numerical gates either; only Hard/Speed 1 is the registered primary. '
    'Every input, E056 and reference coefficient is above the inherited 1e−12 phase-definition floor. '
    'No per-bin error was omitted when below the separate 1e−8 RMS diagnostic floor. '
    'This floor is not a measured noise distribution; no repeat-capture variance is available.', '',
    '| Knee | Speed | Modulation radial excess power | Modulation radial deficit power | Excess / deficit bin count | Bins below 1e−8 error RMS |',
    '| --- | ---: | ---: | ---: | ---: | ---: |']
for p in data['pairs']:
    g = p['groups']['modulation_bins']
    a, b = g['directions']['excess'], g['directions']['deficit']
    lines.append(f"| {p['knee']} | {p['nominal_speed']:g} | {a['radial_error_power']:.12g} | "
        f"{b['radial_error_power']:.12g} | {a['count']} / {b['count']} | {g['subfloor_error_bin_count']} / 63 |")
lines += ['', 'Counts do not determine energy direction: Hard/Speed 1 has 38 excess bins and 25 deficit '
    'bins while deficit accounts for more radial energy. Its projected modulation error power is '
    '1.1377224658443e−12, comprising radial 8.82983876516115e−13 and angular '
    '2.54738589328185e−13. These terms sum to the complex-coefficient error without fitting a phase.', '',
    'The complete 16-carrier, 63-modulation and 79-bin union tables remain in `RESULT.json`, '
    'with exact signed magnitude differences, radial/angular powers, excess/deficit/equality partitions, '
    'phase/zero/floor/undefined-ratio flags, and all 316 frequency rows. The four predeclared contrasts '
    'also retain every group’s power and share difference. Their modulation-error power ratios are:', '',
    '| Contrast (left / right) | Modulation error-power ratio |',
    '| --- | ---: |']
for c in data['cross_contrasts']:
    value = c['groups']['modulation_bins']['complex_error_power']['ratio']['value']
    lines.append(f"| {c['name']} | {value:.12g} |")
lines += ['', 'Quantized INPUT spurs remain in the analysis: total late SIDE power '
    '4.768394319398794e−7; outside-carrier power 1.955942650778162e−11; declared modulation-bin '
    'power 1.0572616602580227e−13. Model modulation-bin power is below reference modulation-bin '
    'power in all four pairs, but this descriptive observation is not the primary statistic. '
    'Energy at these frequencies does not establish a pure LTI transfer, a pure modulation origin '
    'or a vendor implementation.', '',
    'The raw window is the original absolute frame interval [67200,115200), 1.4–2.4 seconds '
    'at 48 kHz. For each bin, c(f)=2/N Σ d[n] exp(−i2πfn/48000), using the exact matched '
    'probe-minus-MID-only differential SIDE. Error is ½|F−R|²; radial is ½(|F|−|R|)²; angular '
    'is 2|F||R|sin²(arg(F·conj(R))/2). Excess radial power sums the radial term only where '
    '|F|>|R|, with deficit and equality retained separately. There is no waveform rescaling, '
    'gain/time/phase fit, replacement window, taper, resampling, alignment or omitted clipped sample.', '',
    'Engineering passed. Independent synthetic complex fixtures exercise pure radial, pure angular, '
    'mixed, excess/deficit/equality and zero/undefined cases plus 75% boundaries. A separate scalar '
    'trigonometry/`math.fsum` raw Fourier auditor verifies all 948 input/reference/E056 coefficients '
    f"(maximum complex difference {audit['maximum_complex_delta']:.12g}) and radial/angular/excess "
    f"powers (maximum difference {audit['maximum_power_delta']:.12g}). The four permitted immutable "
    'E056 probe rerenders match W037 full output hashes exactly; pinned all-zero model control SIDE '
    'establishes their differential. Reference subtraction independently reads both raw matched streams. '
    'Fresh cores, actual exposed controls, raw128/final-residual calls and API zero are preserved. '
    'Each model output was discarded after its pair; no derived audio/dense vectors were saved.', '',
    'W037’s original 88 stereo, 40 differential SIDE and 40 output MID records are unchanged and '
    'preserved through the pinned original result and final seal. All eight full stereo records '
    'continue to fail the joint 1e−4 RR/peak strict diagnostic. This followup changes no model, '
    'full metric or acceptance decision. It is a completed negative mechanism diagnostic on seen '
    'data, not a development/promotion candidate, fresh acceptance, listening/native387/ARM/state/UI '
    'or hardware test. No plugin load, reference capture, production/source/Git/device change occurred.', '',
    'The parent’s pre-execution transport-disconnect notice is recorded in `PLAN-FREEZE.json`; '
    'there was no prior W044 scientific output or running process to overwrite. The same worker '
    'and single experiment continued. Original `SCALAR-RESULT.json` remains unchanged; final '
    '`RESULT.json` adds only the engineering audit and coverage classification.', '',
    f"Plan SHA-256: `{D.sha(R / 'PLAN-FREEZE.json')}`.", '']
with (R / 'REPORT.md').open('x') as f:
    f.write('\n'.join(lines))
D.verify()
assert not any(p.suffix.lower() in ('.npy', '.f32', '.f64', '.wav', '.aiff', '.flac') for p in R.rglob('*'))
lane_pins = {str(p): D.sha(p) for p in sorted(R.iterdir()) if p.is_file() and p.name != 'FINAL-PINS.json'}
D.write(R / 'FINAL-PINS.json', dict(complete=True, worker='W044-modulation-error-direction',
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    all_lane_writers_closed_before_seal=True, no_audio_or_dense_vectors=True,
    original_W037_model_source_reference_and_scalar_pins_reverified=True,
    lane_pins=lane_pins, external_pins=plan['pins']))
