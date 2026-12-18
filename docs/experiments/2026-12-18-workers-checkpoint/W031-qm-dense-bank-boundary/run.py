"""W031: one frozen65-node dimensional variant of exactW026; scalar-only."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes as ct, datetime, hashlib, importlib.util, json, math, os
import shutil, subprocess, traceback
import numpy as np
from scipy.signal import lfilter

R = Path(__file__).resolve().parent
B = R.parent
W26 = B/'W026-qm-clipped-counterfactual-bank'
W28 = B/'W028-qm-bank-error-decomposition'
F, D, U = ct.POINTER(ct.c_float), ct.POINTER(ct.c_double), ct.POINTER(ct.c_uint64)
PYTHON = Path('PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(path, value):
    with Path(path).open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def verify(pins):
    for path, expected in pins.items():
        assert sha(path) == expected, path

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

w26 = module(W26/'run.py', 'w031_readonly_w026')
w28 = module(W28/'run.py', 'w031_readonly_w028')
BaseHost = w26.Host

class Host(BaseHost):
    def __init__(self, library, rate, controls):
        super().__init__(library, rate, controls)
        self.nodes = 65 if Path(library).resolve() == (R/'candidate/library.dylib').resolve() else 33

    def bank(self):
        n = self.nodes
        values = np.empty(4*n, np.float64)
        self.lib.review_bank(self.h, values.ctypes.data_as(D))
        return dict(authority=int(self.lib.review_authority(self.h)),
            virtual_gain=values[:n].tolist(), clipped_power=values[n:2*n].tolist(),
            clip_loss=values[2*n:3*n].tolist(), gain_target=values[3*n:].tolist())

w26.Host = Host

class Observer(w28.Observer):
    def __init__(self, path):
        self.lib = lib = ct.CDLL(str(path))
        lib.w028_process.argtypes = [ct.c_void_p, ct.c_void_p, F, F, ct.c_size_t, F, U]
        lib.w028_process.restype = None
        lib.w028_statistics.argtypes = [ct.c_void_p, D]
        lib.w028_statistics.restype = None
        lib.w028_meter.argtypes = [F, F, ct.c_size_t, ct.c_double, D, U]
        lib.w028_meter.restype = None

def bank_prediction(action):
    bank, pi = action['original_bank'], action['original_statistics']['Pdry']
    powers, nodes = bank['clipped_power'], len(bank['clipped_power'])
    bracket = next((j for j in range(nodes-1) if powers[j] <= pi <= powers[j+1]
                    and powers[j+1] > powers[j]), None)
    if bracket is None:
        endpoint = 0 if abs(powers[0]-pi) <= abs(powers[-1]-pi) else nodes-1
        return dict(bracket_indices=None, node_output_db=[-30. if endpoint == 0 else 24.],
            predicted_power=powers[endpoint], predicted_minus_input_db=10.*math.log10(powers[endpoint]/pi),
            endpoint_fallback=True)
    low_db, high_db = [-30.+54.*j/(nodes-1) for j in [bracket, bracket+1]]
    low, high = 10.**(low_db/20.), 10.**(high_db/20.)
    fraction = (10.**(action['selected_output_db']/20.)-low)/(high-low)
    power = powers[bracket]+fraction*(powers[bracket+1]-powers[bracket])
    return dict(bracket_indices=[bracket, bracket+1], node_output_db=[low_db, high_db],
        node_clipped_powers=powers[bracket:bracket+2], selected_gain_fraction=fraction,
        predicted_power=power, predicted_minus_input_db=10.*math.log10(power/pi),
        node_clip_loss_EMAs=bank['clip_loss'][bracket:bracket+2],
        endpoint_fallback=False)

w28.bank_prediction = bank_prediction

def generate(case):
    rate, frames = case['rate'], case['frames']
    if case['signal'] == 'constant_stereo_mid_DC':
        audio = np.full((frames, 2), case['level'], np.float32)
        return audio, dict(raw_sha256=hashlib.sha256(audio.tobytes()).hexdigest(),
            frames=frames, channels=2, dtype='float32', level=float(np.float32(case['level'])),
            generated_in_memory=True, audio_files_written=0)
    # Exact W023 generator equations/draw order; no np.save or temporary audio.
    count = frames+2*rate
    rng = np.random.Generator(np.random.PCG64(case['seed']))
    gaussian = rng.standard_normal((count, 2))
    if case['signal'] == 'colored_gaussian':
        values = .56*lfilter([np.sqrt(1-.72**2)], [1., -.72], gaussian, axis=0)
    else:
        uniforms = rng.random((count, 2))
        amplitudes = rng.standard_normal((count, 2))
        events = (uniforms < .015)*amplitudes
        burst = lfilter([1.], [1., -.90], events, axis=0)
        values = .25*gaussian+1.7*burst
    audio = np.asarray(values[2*rate:], np.float32, order='C')
    original = read(W26/'functional-cases'/(case['id']+'.json'))['input']
    raw = hashlib.sha256(audio.tobytes()).hexdigest()
    assert raw == original['raw_sha256'], case['id']
    return audio, original | dict(generated_in_memory=True, audio_files_written=0)

def exact_past(model, case, stream, audio):
    observer = Observer(model['observer'])
    records = []
    for action, future in zip(stream['clicks'], stream['future_windows']):
        selected = dict(click=action['click'], frame=action['frame'],
            selected_output_db=action['controls_after'][3], original_future_window=future,
            original_bank=action['bank_before'], original_statistics=action['statistics_before'])
        record = w28.replay(observer, w26.strong, model, case, selected, audio)
        records.append(record)
    return records

def process_case(case, group, plan, use_saved33=False, recent=True):
    assert shutil.disk_usage(R).free >= 4*1024**3
    if group == 'known40':
        assert sha(case['input']) == case['input_sha256']
        audio = np.load(case['input'], mmap_mode='r', allow_pickle=False)
        info = dict(input_path=case['input'], input_sha256=case['input_sha256'], read_only=True)
    else:
        audio, info = generate(case)
    try:
        models = {}
        for name, model in plan['models'].items():
            if use_saved33 and name == 'W026_33':
                stream = read(W26/'functional-cases'/(case['id']+'.json'))['models']['W026_bank']
                reused = True
            else:
                stream, reused = w26.render(model, case, audio), False
            past = exact_past(model, case, stream, audio) if recent else []
            models[name] = dict(stream=stream, exact_past=past, original33_future_stream_reused=reused)
        paired = models['W026_33']['stream']['preclick_raw_sha256'] == models['W031_65']['stream']['preclick_raw_sha256']
        row = dict(id=case['id'], group=group, case=case, input=info, models=models,
            paired_preclick_bitexact=paired, input_discarded_casewise=True,
            audio_files_written=0, output_audio_retained=False)
    finally:
        del audio
    dump(R/'cases'/(case['id']+'.json'), row)
    print('CASE', group, case['id'],
        {name:[r['exact_past_EMA']['raw_output_minus_input_db'] for r in value['exact_past']]
         for name, value in models.items()}, flush=True)
    return row

def summary(rows):
    result = {}
    for name in ['W026_33', 'W031_65']:
        clicks = []
        for j in range(3):
            future = [row['models'][name]['stream']['future_windows'][j] for row in rows]
            past = [row['models'][name]['exact_past'][j]['exact_past_EMA'] for row in rows
                    if row['models'][name]['exact_past']]
            clicks.append(dict(click=j+1, cases=len(rows),
                recent_cases=len(past), recent_passes=sum(r['within_0p1_db'] for r in past),
                recent_max_abs_db=max((abs(r['raw_output_minus_input_db']) for r in past), default=None),
                recent_mean_abs_db=math.fsum(abs(r['raw_output_minus_input_db']) for r in past)/len(past) if past else None,
                future_passes=sum(r['within_0p1_db'] for r in future),
                future_max_abs_db=max(abs(r['output_minus_input_db']) for r in future),
                future_mean_abs_db=math.fsum(abs(r['output_minus_input_db']) for r in future)/len(future),
                future_clipped_ge_0p989999=sum(r['clipped_ge_0p989999'] for r in future),
                future_clipped_ge_0p99=sum(r['clipped_ge_0p99'] for r in future)))
        result[name] = clicks
    return result

def recent_failures(rows, model):
    return [dict(case=row['id'], click=j+1,
        recent_db=row['models'][model]['exact_past'][j]['exact_past_EMA']['raw_output_minus_input_db'])
        for row in rows for j in [0, 2]
        if not row['models'][model]['exact_past'][j]['exact_past_EMA']['within_0p1_db']]

def future_failures(rows, model):
    return [dict(case=row['id'], click=j+1,
        future_db=record['output_minus_input_db'])
        for row in rows for j, record in enumerate(row['models'][model]['stream']['future_windows'])
        if not record['within_0p1_db']]

def conditional(plan):
    engineering = {}
    for name in ['engineering', 'engineering-sanitized']:
        env = os.environ.copy()
        env['ASAN_OPTIONS'] = 'detect_leaks=0'
        proc = subprocess.run([str(R/name), str(W26/'decimal-fixtures.txt')], capture_output=True, text=True, env=env)
        (R/(name+'.stdout')).write_text(proc.stdout)
        (R/(name+'.stderr')).write_text(proc.stderr)
        value = json.loads(proc.stdout) if proc.stdout else dict(all_pass=False)
        engineering[name] = value | dict(returncode=proc.returncode)
        print('ENGINEERING', name, proc.returncode, flush=True)
    dump(R/'ENGINEERING-RESULT.json', engineering)
    proc = subprocess.run([str(PYTHON), str(B/'SCORER.py'), '--plan', str(R/'NONCLICK-PLAN.json')], capture_output=True, text=True)
    (R/'nonclick.stdout').write_text(proc.stdout)
    (R/'nonclick.stderr').write_text(proc.stderr)
    assert proc.returncode == 0, proc.stderr
    scored = read(R/'nonclick248/RESULT.json')
    checks = []
    for case in read(B/'BASELINE.json')['cases']:
        saved = read(scored['cases'][case['name']]['path'])
        baseline = np.load(case['baseline_output'], mmap_mode='r', allow_pickle=False)
        expected = hashlib.sha256(baseline.tobytes()).hexdigest()
        checks.append(dict(case=case['name'], bitexact=expected == saved['output_raw_sha256'],
            baseline=expected, candidate=saved['output_raw_sha256']))
        del baseline
    unused = dict(cases=len(checks), all248_bitexact=len(checks) == 248 and all(c['bitexact'] for c in checks), checks=checks)
    dump(R/'NONCLICK-RESULT.json', unused)
    return dict(run=True, engineering=engineering, unused248=unused['all248_bitexact'],
        all_pass=all(v['all_pass'] and v['returncode'] == 0 for v in engineering.values()) and unused['all248_bitexact'])

def main():
    ast.parse(Path(__file__).read_text())
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    dump(R/'EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(R/'PLAN-FREEZE.json'), before_any_scientific_processing=True))
    # W028's independent closed-form synthetic fixture validates the shared meter.
    synthetic = w28.synthetic(Observer(plan['models']['W031_65']['observer']))
    dump(R/'SYNTHETIC-RESULT.json', synthetic)
    (R/'cases').mkdir()
    kink = [process_case(case, 'kink16', plan) for case in plan['cases']['kink16']]
    failures33, failures65 = recent_failures(kink, 'W026_33'), recent_failures(kink, 'W031_65')
    corrected = [entry for entry in failures33 if not any(entry['case'] == other['case'] and entry['click'] == other['click'] for other in failures65)]
    kink_gate = not failures65 and bool(corrected)
    dump(R/'KINK16-RESULT.json', dict(complete=True, summary=summary(kink),
        failures33=failures33, failures65=failures65, corrected33_failures=corrected,
        primary_gate_pass=kink_gate))
    strong, known = [], []
    if kink_gate:
        strong = [process_case(case, 'strong8', plan, use_saved33=True) for case in plan['cases']['strong8']]
        known = [process_case(case, 'known40', plan, use_saved33=True, recent=False) for case in plan['cases']['known40']]
    strong_fails = recent_failures(strong, 'W031_65')
    quiet_loss, quiet_degrade = [], []
    for row in known:
        if row['case']['category'] != 'stationary_primary':
            continue
        for j in [0, 2]:
            old = row['models']['W026_33']['stream']['future_windows'][j]
            new = row['models']['W031_65']['stream']['future_windows'][j]
            detail = dict(case=row['id'], click=j+1, old_db=old['output_minus_input_db'], new_db=new['output_minus_input_db'])
            if old['within_0p1_db'] and not new['within_0p1_db']:
                quiet_loss.append(detail)
            if abs(new['output_minus_input_db'])-abs(old['output_minus_input_db']) > .02:
                quiet_degrade.append(detail)
    rows = kink+strong+known
    records = [r for row in rows for m in row['models'].values() for r in m['exact_past']]
    streams = [m['stream'] for row in rows for m in row['models'].values()]
    actions = [a for stream in streams for a in stream['clicks']]
    gates = dict(kink16_recent_and_corrected=kink_gate,
        strong8_recent=len(strong) == 8 and not strong_fails,
        known40_complete=len(known) == 40,
        quiet_first_third_passes_preserved=not quiet_loss,
        quiet_no_degradation_gt0p02_db=not quiet_degrade,
        paired_preclick_exact=all(row['paired_preclick_bitexact'] for row in rows),
        only_Output_mutated=all(a['only_output_changed'] for a in actions),
        all_controls_legal_finite=all(a['output_finite_and_legal'] and a['return_matches_stored'] for a in actions),
        all_audio_finite=all(s['all_audio_finite'] for s in streams),
        all_API_latency_zero=all(s['api_latencies'] == [0] for s in streams) and all(r['API_latency_samples'] == 0 for r in records),
        exact_past_input_EMAs_match=all(r['exact_past_EMA']['input_ema_matches_core_and_original'] for r in records),
        exact_past_raw_unrounded_EMA_error_le1e7=all(r['exact_past_EMA']['raw_vs_unrounded_output_power_error'] <= 1e-7 for r in records),
        exact_past_raw_API_bitparity=all(r['raw_output_uint32_parity'] for r in records),
        all_FP_restored=all(r['FP_restored'] for r in records), synthetic_fsum=synthetic['all_pass'])
    function_pass = all(gates.values())
    extra = conditional(plan) if function_pass else dict(run=False,
        reason='Prospectively frozen recent-level or quiet-regression gate failed; no248/engineering/CPU extension.')
    verify(plan['pins'])
    eligible = function_pass and extra.get('all_pass', False)
    old_w026 = read(W26/'RESULT.json')
    result = dict(complete=True, worker='W031', new_model_count=1,
        verdict='RECENT_OBJECTIVE_DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_FIXED65_RECENT_LEVEL_OR_REGRESSION_GATE',
        scientific_failure=not function_pass, setup_failure=False, partial_coverage=False,
        development_eligible_recent_objective=eligible, development_eligible=False, true_acceptance=False,
        requires_root_new_functional_acceptance_phase=True, no_original_future_gate_waiver=True,
        gates=gates, coverage=dict(kink_cases=len(kink), strong_cases=len(strong), known_cases=len(known),
            future_streams_fresh=sum(not m['original33_future_stream_reused'] for row in rows for m in row['models'].values()),
            future33_reused=sum(m['original33_future_stream_reused'] for row in rows for m in row['models'].values()),
            exact_past_fresh_CAPI_streams=len(records), independent_reviewAPI_parity_streams=len(records),
            raw_output_compared_channel_samples=sum(r['compared_channel_samples'] for r in records)),
        kink16=dict(summary=summary(kink), failures33=failures33, failures65=failures65, corrected=corrected),
        strong8=dict(summary=summary(strong) if strong else {}, recent_failures65=strong_fails,
            future_failures33=future_failures(strong, 'W026_33'), future_failures65=future_failures(strong, 'W031_65')),
        quiet_stationary32=dict(summary=summary([r for r in known if r['case']['category'] == 'stationary_primary']) if known else {},
            lost_passes=quiet_loss, degradation_gt0p02=quiet_degrade),
        diagnostic8=dict(summary=summary([r for r in known if r['case']['category'] != 'stationary_primary']) if known else {}),
        original_W026_future_rejection=dict(verdict=old_w026['verdict'],
            stationary_failures=old_w026['functional']['stationary_failures'], unchanged=True),
        conditional=extra, all_frozen_pins_unchanged=True, no_retuning=True,
        retained_audio_arrays=0, audio_files_written=0, new_reference_calls=0,
        production_Git_UI_device_changes=0, source_promotion=False,
        no_vendor_button_algorithm_or_audible_identity_claim=True)
    dump(R/'RESULT.json', result)
    print(result['verdict'], flush=True)

if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json', dict(error=repr(error), traceback=traceback.format_exc()))
        raise
