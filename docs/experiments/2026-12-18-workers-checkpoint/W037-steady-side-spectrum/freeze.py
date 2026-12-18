"""Freeze W037 hypotheses, raw-time equations, gates and dependencies before outputs."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import shutil

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
import prepare_payload as P
import analyze as A


def main():
    assert not (R / 'ORACLE-PROPOSAL-FREEZE.json').exists()
    assert not (R / 'MODEL-PREFLIGHT-RESULT.json').exists()
    assert not (R / 'REFERENCE-RESULT.json').exists()
    assert shutil.disk_usage(R).free > 4 * 1024**3
    baseline = C.read(ROOT / 'BASELINE.json')
    assert baseline['main_commit'] == '24b2344c79671a05df915f083f3846def5ed91bc'
    for p, expected in baseline['source_pins'].items():
        assert C.sha(p) == expected, p
    validation = C.read(R / 'PROPOSAL-SCHEMA-VALIDATION.json')
    synthetic = C.read(R / 'SYNTHETIC-PREFLIGHT.json')
    assert validation['all8_valid'] and validation['all_temporary_audio_removed']
    assert synthetic['known_complex_coefficients_pass']
    paths = [R / q for q in ('prepare_payload.py', 'analyze.py', 'freeze.py',
        'PROPOSAL-SCHEMA-VALIDATION.json', 'SYNTHETIC-PREFLIGHT.json', 'SETUP-CORRECTION.json')]
    paths += [ROOT / q for q in ('CHARTER.md', 'common.py', 'BASELINE.json',
        'libcurrent-main.dylib', 'W003-fast-dynamics/REPORT.md',
        'W011-early-late-discriminator/REPORT.md', 'oracle02-fast/ROOT-ORACLE-FREEZE.json',
        'oracle03-envelope-grid/ROOT-ORACLE-FREEZE.json',
        'W018-bypass-detector-history/prepare_payload.py',
        'W018-bypass-detector-history/analyze.py',
        'W018-bypass-detector-history/PROPOSAL-SCHEMA-VALIDATION.json')]
    paths += [P.SCHEMA, P.KNOWN, A.HOST, ROOT.parent / 'parallel20d/HARNESS-PREFLIGHT.md']
    for p in paths:
        if p.suffix == '.py':
            ast.parse(p.read_text(), filename=str(p))
    pins = {str(p): C.sha(p) for p in paths}
    pins.update(baseline['source_pins'])
    proposal = dict(complete=True, worker='W037-steady-side-spectrum',
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        frozen_before_model_scientific_outputs=True, frozen_before_new_reference_acquisition=True,
        source_commit=baseline['main_commit'], new_reference_budget=8,
        generator_sha256=C.sha(R / 'prepare_payload.py'),
        primary_hypothesis='At least3 of4 fixed Hard/Soft x Speed1/25 pairs have angular-dominated persistent late SIDE carrier error: carrier-error RMS>=1e-8, declared carriers>=50% of raw late SIDE error power, and angular>=75% of carrier error power.',
        contrary_outcome='Fewer than3 valid pairs pass all three gates. Report the actual radial/angular/spectral distribution rather than substitute another primary window, frequency subset or threshold.',
        motivation='W003 finds material interior residual and angular-heavy Soft late carriers; W011 rejects broad early dominance and finds nonzero late transfer error. This spectrum-wide steady SIDE probe discriminates late magnitude/phase distribution before further envelope sweeps. It does not identify a unique internal cause.',
        design=dict(rate=P.RATE, seconds=2.6, frames=P.FRAMES, case_count=8,
            order=[c['name'] for c in P.cases(Path('ROOT_CAPTURE_DIRECTORY'))],
            controls='Threshold-42; Hard/Soft x Speed1/25; BypassFalse, Manual AutoGain, Output-12, Mix100, PriorityOff, priority0, Tilt0; frequency1000/Bell inactive. Actual normalized/inverse values frozen in payload generator.',
            mid='.25*sin(2pi*1000*(n-9600)/48000), n9600..115199, exact+0 otherwise. rint(value*65536)/65536 to float32; canonical+0.',
            side='Probe only: sum over j0..15 of (1/4096)*sin(2pi*f[j]*(n-48000)/48000 - pi*j*(j-1)/16), n48000..115199; rint SUM*65536 /65536 to float32 and canonical+0; zero otherwise. Control SIDE=+0. Form L=M+S,R=M-S in float32; canonicalize all zero values.',
            carrier_frequencies_hz=list(P.FREQUENCIES),
            source_guards='Exact MID32 uint32 identical to generated MID, exact MID64 and SIDE64; .npy/.f32 uint32 identity; no negative zero. Same source pair for every fixed control.',
            acquisition='Root alone may acquire exactly8NEW streams after mandatory existing cached host validation. Fresh stereo reference per stream, raw128/final residual only. All acquired data seen mechanism data, not heldout candidate acceptance.'),
        fixed_raw_spectrum_window=dict(seconds=[1.4, 2.4], samples=list(P.LATE), length=P.RATE,
            reason='One complete second; every carrier/modulation bin is an integer Hz strictly between DC and Nyquist. Positive/negative frequencies distinct modulo48000 yield exact real sine/cosine orthogonality.'),
        sideband_definition='For each carrier fc and offsets -4000,-2000,+2000,+4000, retain positive real-signal bin abs(fc+offset) iff0<abs(fc+offset)<24000. Deduplicate bins, retain every signed origin; do not alias out-of-Nyquist bins into range.',
        modulation_origins=[list(q) for q in A.SIDEBAND_ORIGINS],
        modulation_frequencies_hz=list(A.SIDEBANDS), all_measured_frequencies_hz=list(A.MEASURED),
        equations=dict(differential_side='d[n]=((probeL-probeR)-(controlL-controlR))/2 using binary64 lifts of original float32 values. Known source xSIDE has same MID and quantized composite SIDE; no empirical gain normalization.',
            raw_coefficient='c(f)=2/N*sum(n=67200..115199, d[n]*exp(-i2pi*f*n/48000)), original absolute n; no window taper, alignment, waveform time/phase/gain fit, resampling or rescaling.',
            descriptive_ratio='H(f)=cY(f)/cX(f) only if abs(cX)>1e-12, else null with flag. Quantized input spurs and all outside-carrier energy retained; H does not establish pure LTI behavior.',
            carrier_error_power='Each orthogonal real carrier contributes .5*abs(cE056-cRef)^2; summed carrier error power plus raw residual outside carriers equals full late differential SIDE error power.',
            radial='.5*(abs(cE056)-abs(cRef))^2',
            angular='2*abs(cE056)*abs(cRef)*sin(.5*arg(cE056*conj(cRef)))^2; radial+angular equals complex carrier error. Measured phase undefined when either coefficient magnitude<=1e-12.',
            outside='mean((dE056-dRef)^2)-sum(.5*abs(cE056-cRef)^2), retain unmodified signed floating result. Also measure union of carrier+declared modulation bins and quantized-input power in/out of those sets.'),
        primary_gates='Pair passes only projected carrier error power>=1e-16 (RMS>=1e-8), carrier/raw error fraction>=.5, angular/carrier error fraction>=.75. Global primary requires>=3/4 pairs AND all differential guards. Thresholds are descriptive mechanism gates, not audibility or promotion criteria.',
        required_differential_guards='All4 matched pairs in E056 and reference: full-stream output MID perturbation peak<=1e-8 AND pre-SIDE stereo difference exactly0. Failure invalidates primary interpretation but retains every raw/full metric and coefficient.',
        reporting='Every8 full stereo and10 declared window metrics including full alias, both clipping conventions absY>=.989999/.99 with absRef<.9, absolute peaks, input-relative exact and1e-8 MID/SIDE onsets, API/readback0, fixed-window SIDE and outputMID metrics. RR AND peak<=1e-4 strict diagnostic flags, including zero/undefined-relative flags. No clipped frames excluded.',
        current_model='Only immutable accepted E056 libcurrent-main.dylib, exact current source pins; fresh core perstream at actual exposed controls, raw128/final residual, block37 bit-exact diagnostic; unscoped CAPI context matches root reference pattern, not actual-native denormal/format acceptance.',
        engineering='Casewise TemporaryDirectory schema validation including deliberate failure cleanup; synthetic known complex coefficients on all measured bins, independent scalar trigonometry/math.fsum Fourier validation, pure radial/angular identity and prospective gate boundaries, strict JSON/ast.parse before freeze. Scientific carrier coefficients independently math.fsum-checked.',
        storage='Worker keeps scalar JSON/source/reports/pins only; candidate outputs/differentials transient in memory, no saved audio arrays/dense vectors. Only root authorized capture materializer may retain private inputs/reference.',
        limitations='One fixed48k MID/probe family, one capture perstream, fixed4 controls; no uncertainty estimate, pure LTI/architecture/candidate/promotion/fresh acceptance/audibility/native387/ARM/state/UI/hardware identity claim. Filter magnitude error can also alter minimum-phase phase. No source/model/Git/device/SDK/production changes.',
        pins=pins)
    C.dump(R / 'ORACLE-PROPOSAL-FREEZE.json', proposal)
    print(C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'))


if __name__ == '__main__':
    main()
