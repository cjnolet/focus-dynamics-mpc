"""Fixed raw-time temporal/carrier decomposition; no source edit or audio rendering."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime, hashlib, json, math
import numpy as np

R = Path(__file__).resolve().parent
C = R.parent
M = C.parent
D = M / 'parallel20d'
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write(name, obj):
    with (R / name).open('x') as f:
        f.write(json.dumps(obj, indent=2, allow_nan=False) + '\n')

def metric(y, ref):
    y, ref = np.asarray(y, np.float64), np.asarray(ref, np.float64)
    error = y - ref
    reference_power = float(np.sum(ref * ref))
    error_energy = float(np.sum(error * error))
    norm = math.sqrt(reference_power)
    rr = math.sqrt(error_energy) / max(norm, 1e-20)
    peak = float(np.max(np.abs(error)))
    return dict(absolute_rms=math.sqrt(error_energy / error.size), relative_rms=rr,
                peak_error=peak, error_energy=error_energy, reference_energy=reference_power,
                strict=rr <= 1e-4 and peak <= 1e-4,
                reference_zero_energy=reference_power == 0., relative_rms_defined=reference_power > 0.)

def components(signal, rate, start, frequencies):
    """Raw Fourier coefficients at PREDECLARED frequencies; no signal adjustment."""
    n = np.arange(start, start + len(signal), dtype=np.float64)
    basis = np.exp(-2j * np.pi * np.outer(n, np.asarray(frequencies, float)) / rate)
    return 2. * basis.T @ np.asarray(signal, float) / len(signal)

def carrier_error(focus, reference, rate, start, frequencies):
    zf = components(focus, rate, start, frequencies)
    zr = components(reference, rate, start, frequencies)
    # For real orthogonal sine/cosine carrier pairs, half the squared complex
    # coefficient difference is the contribution to mean waveform error power.
    radial = .5 * np.square(np.abs(zf) - np.abs(zr))
    # Half-angle evaluation avoids subtracting nearly equal powers in passing
    # controls; this estimates an observed phase difference, never a correction.
    angular = 2. * np.abs(zf) * np.abs(zr) * np.square(np.sin(.5 * np.angle(zf * np.conj(zr))))
    complex_power = .5 * np.square(np.abs(zf - zr))
    raw_power = float(np.mean(np.square(np.asarray(focus, float) - reference)))
    per_frequency = []
    for k, freq in enumerate(frequencies):
        phase_defined = abs(zf[k]) > 1e-12 and abs(zr[k]) > 1e-12
        per_frequency.append(dict(frequency_hz=freq,
            focus_amplitude=float(abs(zf[k])), reference_amplitude=float(abs(zr[k])),
            radial_error_power=float(radial[k]), angular_error_power=float(angular[k]),
            complex_coefficient_error_power=float(complex_power[k]),
            measured_phase_difference_degrees=float(np.angle(zf[k] * np.conj(zr[k]), deg=True)) if phase_defined else None,
            phase_defined=bool(phase_defined)))
    total_carrier = float(np.sum(complex_power))
    return dict(raw_error_power=raw_power, carrier_error_power=total_carrier,
        radial_error_power=float(np.sum(radial)), angular_error_power=float(np.sum(angular)),
        residual_outside_declared_carriers_power=raw_power - total_carrier,
        carrier_fraction_of_raw_error=total_carrier / raw_power if raw_power else None,
        radial_fraction_of_carrier_error=float(np.sum(radial)) / total_carrier if total_carrier else None,
        angular_fraction_of_carrier_error=float(np.sum(angular)) / total_carrier if total_carrier else None,
        identity_max_power_delta=float(np.max(np.abs(radial + angular - complex_power))),
        raw_complex_measurements_only_no_rephasing_or_rescaling=True,
        per_frequency=per_frequency)

def engineering(frequencies):
    rate, start, count = 48000, 60000, 24000
    n = np.arange(start, start + count, dtype=np.float64)
    # Check all positive/negative-frequency and self cross terms explicitly.
    signed = np.array(list(frequencies) + [-f for f in frequencies], dtype=float)
    b = np.exp(2j * np.pi * np.outer(n, signed) / rate)
    gram = b.conj().T @ b / count
    gram_error = float(np.max(np.abs(gram - np.eye(len(signed)))))
    assert gram_error <= 1e-10
    af = np.array([.31, .17, .09, .07])
    ar = np.array([.28, .19, .12, .04])
    pf = np.array([.2, -.7, 1.1, .9])
    pr = np.array([.13, -.51, .87, .29])
    f = np.sum(af * np.cos(2 * np.pi * np.outer(n, frequencies) / rate + pf), axis=1)
    r = np.sum(ar * np.cos(2 * np.pi * np.outer(n, frequencies) / rate + pr), axis=1)
    observed_f = components(f, rate, start, frequencies)
    observed_r = components(r, rate, start, frequencies)
    known_f, known_r = af * np.exp(1j * pf), ar * np.exp(1j * pr)
    coefficient_error = float(max(np.max(abs(observed_f-known_f)), np.max(abs(observed_r-known_r))))
    detail = carrier_error(f, r, rate, start, frequencies)
    assert coefficient_error <= 1e-10
    assert abs(detail['residual_outside_declared_carriers_power']) <= 1e-12
    assert detail['identity_max_power_delta'] <= 1e-12
    # Pure radial and pure angular examples independently exercise the split.
    radial_case = carrier_error(.7*r, r, rate, start, frequencies)
    phase_wave = np.sum(ar * np.cos(2*np.pi*np.outer(n,frequencies)/rate + pr + .2),axis=1)
    angular_case = carrier_error(phase_wave, r, rate, start, frequencies)
    assert radial_case['angular_error_power'] <= 1e-12
    assert angular_case['radial_error_power'] <= 1e-12
    return dict(all_pass=True, signed_frequency_gram_max_error=gram_error,
        coefficient_max_error=coefficient_error, exact_known_carrier_identity=detail,
        radial_only=radial_case, angular_only=angular_case,
        no_candidate_DSP_or_reference_plugin_execution=True)

def main():
    plan = read(R/'PLAN-FREEZE.json')
    assert sha(__file__) == plan['runner_sha256']
    for p,h in plan['pins'].items(): assert sha(p)==h,p
    e = engineering(plan['carrier_frequencies_hz'])
    write('ENGINEERING.json',e)
    inv = read(M/'currentmain224-20261217/CANONICAL224-INVENTORY.json')
    by = {c['name']:c for c in inv['cases']}
    current = {c['name']:c for c in read(D/'12-bootstrap-history/E056/RUN.json')['candidate_cases']}
    temporal=[]; carrier=[]
    for name in plan['case_order']:
        c=by[name];saved=current[name];x=np.load(c['input'],allow_pickle=False)
        y=np.load(saved['output'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        assert x.shape==y.shape==ref.shape==(c['frames'],2)
        assert np.isfinite(x).all() and np.isfinite(y).all() and np.isfinite(ref).all()
        assert sha(saved['output'])==saved['output_sha256']
        full=metric(y,ref)
        for k in ['absolute_rms','relative_rms','peak_error']:
            assert abs(full[k]-saved['candidate'][k]) <= max(1e-12,abs(saved['candidate'][k])*1e-11),(name,k)
        clips={str(t):int(np.count_nonzero((np.abs(y.astype(float))>=t)&(np.abs(ref.astype(float))<.9))) for t in [.989999,.99]}
        if name in plan['temporal_cases']:
            windows={}
            for label,seconds in plan['temporal_windows_seconds'].items():
                arrays_y=[];arrays_r=[];bounds=[]
                for a,z in seconds:
                    aa,zz=round(a*c['rate']),round(z*c['rate'])
                    arrays_y.append(y[aa:zz]);arrays_r.append(ref[aa:zz]);bounds.append([aa,zz])
                windows[label]=dict(bounds=bounds,**metric(np.concatenate(arrays_y),np.concatenate(arrays_r)))
            tr,st=windows['transition100ms'],windows['interior']
            ratio=tr['relative_rms']/st['relative_rms'] if st['relative_rms'] else None
            share=tr['error_energy']/full['error_energy'] if full['error_energy'] else None
            temporal.append(dict(case=name,rate=c['rate'],full=full,unexpected_clipping=clips,
                windows=windows,transition_interior_RR_ratio=ratio,
                transition_fraction_of_full_error_energy=share,
                supports_transition_dominance=bool(ratio is not None and share is not None and ratio>=2 and share>=.5)))
        else:
            a,z=[round(t*c['rate']) for t in plan['late_active_seconds']]
            yy,rr,xx=y[a:z].astype(float),ref[a:z].astype(float),x[a:z].astype(float)
            details={};input_check={}
            for channel,label in enumerate(['L','R']):
                details[label]=carrier_error(yy[:,channel],rr[:,channel],c['rate'],a,plan['carrier_frequencies_hz'])
                xi=components(xx[:,channel],c['rate'],a,plan['carrier_frequencies_hz'])
                known_power=.5*float(np.sum(np.abs(xi)**2));total=float(np.mean(xx[:,channel]**2))
                input_check[label]=dict(total_power=total,declared_carrier_power=known_power,
                    residual_fraction=(total-known_power)/total if total else None)
                assert abs(total-known_power)<=max(1e-14,total*1e-6)
            total_power=sum(v['raw_error_power'] for v in details.values())
            cpower=sum(v['carrier_error_power'] for v in details.values())
            rpower=sum(v['radial_error_power'] for v in details.values())
            apower=sum(v['angular_error_power'] for v in details.values())
            carrier.append(dict(case=name,full=full,unexpected_clipping=clips,bounds=[a,z],
                late_active=metric(yy,rr),input_declared_subspace_validation=input_check,
                carrier_fraction_of_raw_error=cpower/total_power if total_power else None,
                radial_fraction_of_carrier_error=rpower/cpower if cpower else None,
                angular_fraction_of_carrier_error=apower/cpower if cpower else None,
                residual_outside_declared_carriers_power=total_power-cpower,channels=details))
        del x,y,ref
    supported=all(r['supports_transition_dominance'] for r in temporal)
    result=dict(complete=True,worker='W003',experiment_count=1,
        hypothesis=plan['primary_hypothesis'],hypothesis_supported=supported,
        verdict='SUPPORTED_FIXED_DIAGNOSTIC' if supported else 'FALSIFIED_TRANSITION_DOMINANCE',
        engineering=e['all_pass'],current_source_only=True,baseline='Accepted currentmain E056',
        cases=len(temporal)+len(carrier),temporal_cases=temporal,carrier_cases=carrier,
        no_new_waveform_renders_or_reference_calls=True,no_source_candidate_tested=True,
        all_original_full_frames_scored=True,no_audio_files_created=True,
        causal_limit='Temporal/carrier-domain error decomposition cannot uniquely identify a DSP cause; gain/profile errors can alter minimum-phase synthesis phase. No waveform is fitted, rescaled, shifted, rephased or excluded from full metrics.',
        promotion_eligible=False,fresh_acceptance=False,audible_identity_established=False)
    for p,h in plan['pins'].items(): assert sha(p)==h,p
    write('RESULT.json',result)
    print(json.dumps(dict(verdict=result['verdict'],temporal=[dict(case=r['case'],ratio=r['transition_interior_RR_ratio'],share=r['transition_fraction_of_full_error_energy']) for r in temporal],carrier=[dict(case=r['case'],RR=r['late_active']['relative_rms'],radial=r['radial_fraction_of_carrier_error'],angular=r['angular_fraction_of_carrier_error'],carrier_share=r['carrier_fraction_of_raw_error']) for r in carrier]),allow_nan=False))

if __name__=='__main__':main()
