"""W028 fixed W026 counterfactual-past versus future-window diagnostic."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import ctypes as ct
import datetime
import hashlib
import importlib.util
import json
import math
import platform
import shutil
import subprocess
import tempfile
import traceback
import numpy as np

R = Path(__file__).resolve().parent
B = R.parent
W26 = B/'W026-qm-clipped-counterfactual-bank'
W23 = B/'W023-quickmatch-limiting-witness'
F = ct.POINTER(ct.c_float)
D = ct.POINTER(ct.c_double)
U = ct.POINTER(ct.c_uint64)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def dump(path, value):
    with Path(path).open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False)+'\n')


def verify(pins):
    for path, expected in pins.items():
        assert sha(path) == expected, path


def strong_module():
    spec = importlib.util.spec_from_file_location('w028_readonly_w023', W23/'run.py')
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    # Reuse the original W026 scope shim, without copying or modifying it.
    result.R = W26
    return result


def prepare():
    ast.parse(Path(__file__).read_text())
    json.dumps(dict(fixture=True, scalar=1., tagged_undefined=None), allow_nan=False)
    sdk = 'SDKROOT'
    argv = ['clang++', '-std=c++17', '-O3', '-dynamiclib', '-isysroot', sdk,
            '-isystem', sdk+'/usr/include/c++/v1', '-I'+str(W26/'candidate/include'),
            str(R/'observer.cpp'), '-o', str(R/'observer.dylib')]
    result = subprocess.run(argv, capture_output=True, text=True)
    (R/'compile.stdout').write_text(result.stdout)
    (R/'compile.stderr').write_text(result.stderr)
    dump(R/'BUILD.json', dict(argv=argv, returncode=result.returncode,
                              before_any_processing=True))
    assert result.returncode == 0, result.stderr


def freeze():
    plan26 = read(W26/'PLAN-FREEZE.json')
    verify(plan26['pins'])
    assert read(W26/'INDEPENDENT-SCALAR-AUDIT.json')['all_pass']
    cases = []
    for case in plan26['initial_cases']['strong']:
        rowpath = W26/'functional-cases'/(case['id']+'.json')
        row = read(rowpath)
        model = row['models']['W026_bank']
        assert len(model['clicks']) == 3 and row['endpoint_bracketed']
        clicks = []
        for action, future in zip(model['clicks'], model['future_windows']):
            assert action['bank_before']['authority'] == 2
            reconstructed = 10.*math.log10(future['output_sum_squares']/future['input_sum_squares'])
            assert abs(reconstructed-future['output_minus_input_db']) < 1e-13
            assert action['frame'] == (3+2*action['click'])*case['rate']
            clicks.append(dict(click=action['click'], frame=action['frame'],
                selected_output_db=action['controls_after'][3],
                original_future_window=future, original_bank=action['bank_before'],
                original_statistics=action['statistics_before']))
        cases.append(case | dict(original_case_file=str(rowpath),
            original_case_sha256=sha(rowpath), original_input=row['input'], clicks=clicks))
    assert len(cases) == 8 and sum(len(case['clicks']) for case in cases) == 24
    model = plan26['models']['W026_bank']
    assert sha(model['library']) == model['library_sha256']
    paths = [Path(__file__), R/'observer.cpp', R/'observer.dylib', R/'BUILD.json',
        B/'CHARTER.md', B.parent/'parallel20d/CHARTER.md',
        B.parent/'parallel20d/HARNESS-PREFLIGHT.md', W23/'run.py',
        W26/'PLAN-FREEZE.json', W26/'RESULT.json', W26/'FUNCTIONAL-RESULT.json',
        W26/'INDEPENDENT-SCALAR-AUDIT.json', W26/'REPORT.md', W26/'host.cpp',
        W26/'scope.cpp', W26/'scope.dylib', Path(model['library'])]
    paths += sorted((W26/'candidate/include').rglob('*.hpp'))
    paths += [Path(case['original_case_file']) for case in cases]
    pins = {str(path.resolve()): sha(path) for path in paths}
    plan = dict(complete=True, worker='W028',
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        before_any_W028_audio_or_synthetic_processing=True,
        experiment='Fixed W026 bank interpolation versus counterfactual recent EMA and future windows',
        hypothesis='Every one of24 constant-selected-Output counterfactual past EMAs is within0.1dB; future residuals are reported separately and never promised.',
        exact_model=model, model_changes=0, cases=cases,
        equations=dict(alpha='1-exp(-1/(sampleRate*0.300)); all EMA states reset0',
            input='i_n=(float32(xL)^2+float32(xR)^2)/2 in binary64; Pi_n=Pi_previous+alpha*(i_n-Pi_previous)',
            output='o_n=(actual raw float32(yL)^2+actual raw float32(yR)^2)/2 in binary64; Po_n=Po_previous+alpha*(o_n-Po_previous)',
            recent_error_db='E=10log10(Po_at_click/Pi_at_click), no fitted gain or alignment',
            bank='Original first upward bracket j of inputPower in P_j..P_j+1. Reconstruct f=(10^(selected_float32_Output/20)-10^(G_j/20))/(10^(G_j+1/20)-10^(G_j/20)), Pbank=P_j+f*(P_j+1-P_j). Bank prediction10log10(Pbank/Pinput). All33original nodes unchanged.',
            interpolation_residual='E minus reconstructed bank prediction in dB; exact core unrounded outputPower and independently metered rawfloat outputPower both reported',
            future_residual='D=F-E; F is original full one-second future pooled-stereo RMS dB, verified from saved sum squares. D includes meter weighting, later content/dynamics and any original command-path history; no pure-cause identity or future guarantee.',
            clipping='Actual raw absY>=0.989999 counts and energy, no omission; legacyabsY>=0.99 count also retained. EMA clipped-outputenergy and outputclipfraction; no claim to know exact unobserved preclip lostenergy.',
            burst='absinput>=1 channel fraction and share of input energy; recent EMA, past1s and originalfuture1s; crest and framepower variation retained.'),
        protocol=dict(order='Original8case order, three fresh core streams percase in original5/7/9s click order. Each stops immediately before its click. No actual QuickMatch call.',
            controls='Original AG/Threshold/Mix/allother controls; manualOutput replaced by exact selectedW026float32 command CONSTANT from frame0; gainreset1,20mssmoother; no priming or extrareset.',
            processing='Exact alreadybuiltW026 focus_core_new/process/free CAPI; raw128 shortened ONLY at original5/7/9s boundaries, stop at frozenprefixendpoint. FZonlyaroundCAPIprocess, restored everycall.',
            independent_meter='Lane-local C++meter consumes actual input/output rawfloat buffers and owns separate recurrence; no core state used. IndependentPythonmath.fsum weighted-sum synthetic clipped fixture before cases.',
            readonly_observer='Separate observer.dylib includes exactW026headers with private access only, reads input/output/wet/cross/gain/blend; audio processor/header/library untouched. Every output uint32 compared against originalW026review_process API replay on its ownfreshcore.',
            storage='One generated input case in ownedTemporaryDirectory; delete casewise on success/failure. Two128-frame output buffers only; retain scalarJSON/source/libs/hashes, no outputaudio.',
            reused='Only existing8W026strongoutcomes and auditedbankpowers/commands; originalfuturewindows verified independently from saved power sums and regeneratedinput.'),
        gates=dict(complete8cases24streams=True, every_exact_recent_EMA_abs_db_le_0p1=True,
            source_and_library_pins_unchanged=True, every_raw_output_uint32_matches_original_API=True,
            all_independent_input_EMAs_match_core_and_original_within='1e-12absolute+1e-12relative',
            raw_vs_core_output_EMA_absolute_le=1e-7,
            synthetic_fsum_absolute_le=5e-15, API_latency_samples=0,
            all_FP_scopes_restored=True, all_audio_finite=True, all_transient_inputs_removed=True),
        no_tuning_scan_bisection=True, no_Waves_or_new_reference=True,
        no_Git_device_production_edits=True, waveform_or_vendor_button_acceptance=False,
        synthetic_fixture=dict(rate=48000, first5frames=[2.,-2.], last7frames=[.5,-.5],
            output='float32 clip each channel to[-0.99,+0.99]',
            independently_known_clipped_channel_samples=10,
            check='Compare independent rawmeter Pi/Po/clipEMA to binary64math.fsum(alpha*(1-alpha)^(N-1-n)*knownframepower[n]); also directPythonrecurrence.'),
        pins=pins)
    json.dumps(plan, allow_nan=False)
    dump(R/'PLAN-FREEZE.json', plan)


class Observer:
    def __init__(self):
        self.lib = lib = ct.CDLL(str(R/'observer.dylib'))
        lib.w028_process.argtypes = [ct.c_void_p, ct.c_void_p, F, F, ct.c_size_t, F, U]
        lib.w028_process.restype = None
        lib.w028_statistics.argtypes = [ct.c_void_p, D]
        lib.w028_statistics.restype = None
        lib.w028_meter.argtypes = [F, F, ct.c_size_t, ct.c_double, D, U]
        lib.w028_meter.restype = None

    def statistics(self, handle):
        values = np.empty(6, np.float64)
        self.lib.w028_statistics(handle, values.ctypes.data_as(D))
        return dict(zip(['Pdry', 'Poutput', 'Pwet', 'Cross', 'blend', 'gain'], values.tolist()))

    def meter(self, x, y, alpha, state, counts):
        self.lib.w028_meter(x.ctypes.data_as(F), y.ctypes.data_as(F), len(x), alpha,
                            state.ctypes.data_as(D), counts.ctypes.data_as(U))


def synthetic(observer):
    x = np.asarray([[2., -2.]]*5+[[.5, -.5]]*7, np.float32)
    y = np.asarray(np.clip(x, -.99, .99), np.float32)
    alpha = 1.-math.exp(-1./(48000*.3))
    state, counts = np.zeros(12, np.float64), np.zeros(3, np.uint64)
    observer.meter(x, y, alpha, state, counts)
    p99 = float(np.float32(.99))**2
    powers = [[4.]*5+[.25]*7, [p99]*5+[.25]*7, [p99]*5+[0.]*7]
    fsum = [math.fsum(alpha*(1.-alpha)**(11-n)*value for n, value in enumerate(series))
            for series in powers]
    direct = []
    for series in powers:
        result = 0.
        for value in series:
            result += alpha*(value-result)
        direct.append(result)
    errors = [abs(float(state[j])-fsum[j]) for j in range(3)]
    energy_error = abs(float(state[10])-10*p99)
    passed = counts.tolist() == [24, 10, 10] and max(errors) <= 5e-15 and energy_error <= 5e-15
    assert passed
    return dict(complete=True, all_pass=passed, counts=counts.tolist(),
        independent_meter=state[:3].tolist(), math_fsum=fsum, direct_python=direct,
        max_absolute_error=max(errors), clipped_output_energy_known=10*p99,
        clipped_output_energy_observed=float(state[10]),
        clipped_energy_absolute_error=energy_error, audio_retained=False)


def input_window(audio, rate, start, end):
    xx = audio[int(start):int(end)].astype(np.float64)
    squares = xx*xx
    mask = np.abs(xx) >= 1.
    power = float(np.mean(squares))
    framepower = np.mean(squares, axis=1)
    mean4 = float(np.mean(framepower*framepower))
    result = dict(bounds_frames=[int(start), int(end)], channel_samples=int(xx.size),
        sum_squares=float(np.sum(squares)), rms=math.sqrt(power),
        peak=float(np.max(np.abs(xx))), abs_ge1_channel_samples=int(np.count_nonzero(mask)),
        abs_ge1_fraction=float(np.mean(mask)), abs_ge1_energy=float(np.sum(squares[mask])),
        abs_ge1_energy_fraction=float(np.sum(squares[mask]))/float(np.sum(squares)),
        framepower_coefficient_of_variation=math.sqrt(max(0., mean4-power*power))/power)
    result['crest_factor'] = result['peak']/result['rms']
    return result


def bank_prediction(action):
    bank = action['original_bank']
    pi = action['original_statistics']['Pdry']
    powers = bank['clipped_power']
    bracket = next(j for j in range(32) if powers[j] <= pi <= powers[j+1]
                   and powers[j+1] > powers[j])
    low_db, high_db = -30.+54.*bracket/32., -30.+54.*(bracket+1)/32.
    low_gain, high_gain = 10.**(low_db/20.), 10.**(high_db/20.)
    fraction = (10.**(action['selected_output_db']/20.)-low_gain)/(high_gain-low_gain)
    power = powers[bracket]+fraction*(powers[bracket+1]-powers[bracket])
    return dict(bracket_indices=[bracket, bracket+1], node_output_db=[low_db, high_db],
        node_clipped_powers=powers[bracket:bracket+2], selected_gain_fraction=fraction,
        predicted_power=power, predicted_minus_input_db=10.*math.log10(power/pi),
        node_clip_loss_EMAs=bank['clip_loss'][bracket:bracket+2],
        interpolated_clip_loss_EMA_diagnostic=bank['clip_loss'][bracket]
            +fraction*(bank['clip_loss'][bracket+1]-bank['clip_loss'][bracket]))


def replay(observer, strong, model, case, action, audio):
    lib = ct.CDLL(model['library'])
    for name, args, result in [
        ('focus_core_new', [ct.c_float], ct.c_void_p),
        ('focus_core_free', [ct.c_void_p], None),
        ('focus_core_process', [ct.c_void_p, F, F, ct.c_size_t, F], None),
        ('focus_core_latency', [ct.c_void_p], ct.c_int)]:
        function = getattr(lib, name)
        function.argtypes, function.restype = args, result
    controls = np.asarray(case['controls'], np.float32)
    controls[3] = np.float32(action['selected_output_db'])
    original_controls = controls.copy()
    handle = lib.focus_core_new(case['rate'])
    assert handle
    parity = strong.Host(model['library'], case['rate'], controls)
    left, right, pl, pr = [np.empty(128, np.float32) for _ in range(4)]
    output, px = [np.empty((128, 2), np.float32) for _ in range(2)]
    state, counts = np.zeros(12, np.float64), np.zeros(3, np.uint64)
    alpha = 1.-math.exp(-1./(case['rate']*.3))
    rawhash = hashlib.sha256()
    scopes = set()
    blocks = legacy = 0
    peak = 0.
    bounds = [0]+[time*case['rate'] for time in [5, 7, 9] if time*case['rate'] <= action['frame']]
    try:
        for begin, end in zip(bounds, bounds[1:]):
            for at in range(begin, end, 128):
                stop = min(at+128, end)
                n = stop-at
                chunk = audio[at:stop]
                left[:n], right[:n] = chunk[:, 0], chunk[:, 1]
                pl[:n], pr[:n] = left[:n], right[:n]
                fp = (ct.c_uint64*3)()
                observer.lib.w028_process(ct.cast(lib.focus_core_process, ct.c_void_p), handle,
                    left.ctypes.data_as(F), right.ctypes.data_as(F), n,
                    controls.ctypes.data_as(F), fp)
                observed = tuple(int(value) for value in fp)
                assert observed[0] == observed[2] and observed[1] == (observed[0] | (1 << 24))
                scopes.add(observed)
                parity.process(pl, pr, n)
                output[:n, 0], output[:n, 1] = left[:n], right[:n]
                px[:n, 0], px[:n, 1] = pl[:n], pr[:n]
                yy = output[:n]
                assert np.isfinite(yy).all()
                assert np.array_equal(yy.view(np.uint32), px[:n].view(np.uint32)), (case['id'], at)
                rawhash.update(yy.tobytes())
                observer.meter(chunk, yy, alpha, state, counts)
                legacy += int(np.count_nonzero(np.abs(yy.astype(np.float64)) >= .99))
                peak = max(peak, float(np.max(np.abs(yy))))
                blocks += 1
        stats = observer.statistics(handle)
        assert stats == observer.statistics(handle), 'read-only observer changed core'
        parity_stats = parity.statistics()
        assert stats == parity_stats
        assert np.array_equal(parity.controls().view(np.uint32), original_controls.view(np.uint32))
        assert lib.focus_core_latency(handle) == 0
        pi, po = float(state[0]), float(state[1])
        original_pi = action['original_statistics']['Pdry']
        input_ok = (abs(pi-stats['Pdry']) <= 1e-12+1e-12*abs(stats['Pdry'])
            and abs(pi-original_pi) <= 1e-12+1e-12*abs(original_pi))
        rounding_error = abs(po-stats['Poutput'])
        assert input_ok and rounding_error <= 1e-7
        recent = 10.*math.log10(po/pi)
        core_recent = 10.*math.log10(stats['Poutput']/stats['Pdry'])
        future = action['original_future_window']
        future_input = input_window(audio, case['rate'], *future['bounds_frames'])
        assert abs(future_input['sum_squares']-future['input_sum_squares']) <= 1e-9+1e-12*future['input_sum_squares']
        past_input = input_window(audio, case['rate'], action['frame']-case['rate'], action['frame'])
        prediction = bank_prediction(action)
        record = dict(click=action['click'], frame=action['frame'], selected_output_db=float(controls[3]),
            controls_constant_from_frame0=controls.tolist(), QuickMatch_calls=0,
            exact_past_EMA=dict(alpha=alpha, input_power=pi, raw_output_power=po,
                raw_output_minus_input_db=recent, within_0p1_db=abs(recent) <= .1,
                core_unrounded_statistics=stats, core_unrounded_output_minus_input_db=core_recent,
                raw_vs_unrounded_output_power_error=rounding_error,
                input_ema_matches_core_and_original=input_ok,
                clipped_output_energy_EMA=float(state[2]),
                clipped_output_energy_share=float(state[2]/po),
                output_clip_fraction_EMA=float(state[7]),
                input_abs_ge1_fraction_EMA=float(state[3]),
                input_abs_ge1_energy_EMA=float(state[4]),
                input_abs_ge1_energy_share_EMA=float(state[4]/pi),
                input_framepower_coefficient_of_variation_EMA=math.sqrt(max(0., float(state[5])-pi*pi))/pi,
                input_energy_at_output_clips_EMA=float(state[6])),
            bank_prediction=prediction,
            recent_minus_bank_predicted_db=recent-prediction['predicted_minus_input_db'],
            original_future_window=future,
            future_minus_recent_db=future['output_minus_input_db']-recent,
            input_past1s=past_input, input_future1s=future_input,
            input_future_power_minus_recent_EMA_db=10.*math.log10((future_input['rms']**2)/pi),
            input_future_power_minus_past1s_db=20.*math.log10(future_input['rms']/past_input['rms']),
            prefix_clipping=dict(channel_samples=int(counts[0]),
                clipped_ge_0p989999=int(counts[1]), clipped_ge_0p99=legacy,
                clipped_output_energy=float(state[10]), full_output_energy=float(state[9]),
                clipped_output_energy_fraction=float(state[10]/state[9]),
                input_abs_ge1_count=int(counts[2]), input_abs_ge1_energy=float(state[11]), peak=peak),
            raw_output_sha256=rawhash.hexdigest(), raw_output_uint32_parity=True,
            compared_channel_samples=int(counts[0]), raw128_calls=blocks,
            FP_states=[list(value) for value in sorted(scopes)], FP_restored=True,
            API_latency_samples=0, all_audio_finite=True, audio_retained=False)
        return record
    finally:
        parity.close()
        lib.focus_core_free(handle)


def main():
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    assert platform.machine() == 'arm64'
    assert shutil.disk_usage(R).free >= 4*1024**3
    dump(R/'EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(R/'PLAN-FREEZE.json'), before_any_processing=True))
    observer, strong = Observer(), strong_module()
    syn = synthetic(observer)
    dump(R/'SYNTHETIC-RESULT.json', syn)
    rows, cleanups = [], []
    (R/'cases').mkdir()
    for case in plan['cases']:
        assert shutil.disk_usage(R).free >= 4*1024**3
        with tempfile.TemporaryDirectory(prefix='w028-case-') as scratch:
            path = Path(scratch)
            audio, info = strong.generate(case, scratch)
            assert info == case['original_input']
            records = []
            for action in case['clicks']:
                record = replay(observer, strong, plan['exact_model'], case, action, audio)
                records.append(record)
                print(case['id'], action['click'], 'recent', record['exact_past_EMA']['raw_output_minus_input_db'],
                      'future', record['original_future_window']['output_minus_input_db'], flush=True)
            del audio
        cleaned = not path.exists()
        assert cleaned
        row = dict(id=case['id'], rate=case['rate'], signal=case['signal'], input=info,
                   clicks=records, temporary_audio_cleaned=cleaned)
        rows.append(row)
        cleanups.append(dict(case=case['id'], removed=cleaned))
        dump(R/'cases'/(case['id']+'.json'), row)
    records = [record for row in rows for record in row['clicks']]
    fails = [dict(case=row['id'], click=record['click'],
                  recent_db=record['exact_past_EMA']['raw_output_minus_input_db'])
             for row in rows for record in row['clicks'] if not record['exact_past_EMA']['within_0p1_db']]
    summary = []
    for click in [1, 2, 3]:
        panel = [record for record in records if record['click'] == click]
        summary.append(dict(click=click, cases=len(panel),
            recent_within_0p1_db=sum(record['exact_past_EMA']['within_0p1_db'] for record in panel),
            recent_max_abs_db=max(abs(record['exact_past_EMA']['raw_output_minus_input_db']) for record in panel),
            recent_mean_abs_db=math.fsum(abs(record['exact_past_EMA']['raw_output_minus_input_db']) for record in panel)/len(panel),
            original_future_within_0p1_db=sum(record['original_future_window']['within_0p1_db'] for record in panel),
            future_minus_recent_min_db=min(record['future_minus_recent_db'] for record in panel),
            future_minus_recent_max_db=max(record['future_minus_recent_db'] for record in panel)))
    verify(plan['pins'])
    gates = dict(complete_8_cases_24_streams=len(rows) == 8 and len(records) == 24,
        every_exact_recent_EMA_abs_db_le_0p1=not fails,
        all_output_uint32_parity=all(record['raw_output_uint32_parity'] for record in records),
        all_input_EMAs_match=all(record['exact_past_EMA']['input_ema_matches_core_and_original'] for record in records),
        raw_unrounded_output_EMA_error_le_1e_7=all(record['exact_past_EMA']['raw_vs_unrounded_output_power_error'] <= 1e-7 for record in records),
        all_FP_restored=all(record['FP_restored'] for record in records),
        all_API_latency_zero=all(record['API_latency_samples'] == 0 for record in records),
        all_audio_finite=all(record['all_audio_finite'] for record in records),
        all_temporary_inputs_removed=all(cleanup['removed'] for cleanup in cleanups),
        synthetic_fsum_pass=syn['all_pass'], all_frozen_pins_unchanged=True)
    result = dict(complete=True, worker='W028',
        verdict='PAST_BANK_INTERPOLATION_ADEQUATE_ON_FIXED24_FUTURE_ERRORS_REMAIN' if all(gates.values()) else 'FIXED_PAST_BANK_INTERPOLATION_OR_ENGINEERING_GATE_FAILED',
        diagnostic_only=True, model_changes=0, scientific_failure=bool(fails), setup_failure=False,
        partial_coverage=False, development_eligible=False, true_acceptance=False,
        gates=gates, exact_recent_failures=fails, per_click_summary=summary,
        coverage=dict(cases=len(rows), fresh_constantOutput_core_streams=len(records),
            independent_API_parity_streams=len(records),
            compared_channel_samples=sum(record['compared_channel_samples'] for record in records)),
        maximum_raw_unrounded_output_EMA_difference=max(record['exact_past_EMA']['raw_vs_unrounded_output_power_error'] for record in records),
        maximum_abs_recent_minus_bank_prediction_db=max(abs(record['recent_minus_bank_predicted_db']) for record in records),
        original_future_failures_retained=[dict(case=row['id'], click=record['click'],
            recent_db=record['exact_past_EMA']['raw_output_minus_input_db'],
            future_db=record['original_future_window']['output_minus_input_db'],
            future_minus_recent_db=record['future_minus_recent_db']) for row in rows for record in row['clicks']
            if not record['original_future_window']['within_0p1_db']],
        no_future_guarantee=True, no_waveform_vendor_button_or_fresh_acceptance_claim=True,
        no_tuning_scan_bisection=True, new_reference_calls=0, retained_audio_arrays=0,
        Git_production_device_changes=0, added_latency=0)
    dump(R/'TEMPORARY-CLEANUP.json', dict(complete=True, cases=cleanups, all_removed=True))
    dump(R/'RESULT.json', result)
    print(result['verdict'], flush=True)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--prepare']:
            prepare()
        elif sys.argv[1:] == ['--freeze']:
            freeze()
        else:
            assert not sys.argv[1:]
            main()
    except BaseException as error:
        path = R/'EXECUTION-ERROR.json'
        if not path.exists():
            dump(path, dict(error=repr(error), traceback=traceback.format_exc()))
        raise
