"""W059 manual Output quantization identification. No vendor loads or saved audio."""
from pathlib import Path
import argparse, ast, ctypes, datetime, hashlib, importlib.util, json, math
import shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def module(p, name):
    spec = importlib.util.spec_from_file_location(name, p)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

P = module(W/'W055-autogain-fullwet-equal-target/protocol.py', '_w059_w055')
E, G = P.E, P.G

def builtin(x):
    if isinstance(x, dict): return {str(k): builtin(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [builtin(v) for v in x]
    if isinstance(x, np.generic): return x.item()
    return x

def dump(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(builtin(value), indent=2, allow_nan=False)+'\n')

def qdb(value, knob=True):
    v = float(np.float32(value))
    if knob: v = max(-30., min(24., v))
    return np.float32(math.copysign(math.floor(abs(v)*10.+.5)/10., v))

def table(db):
    f = np.float32
    db = f(db)
    if db == 0: return 1.
    pos = (float(np.clip(float(db), -120., 60.))+120.)*200.
    idx = int(pos)
    a = f(math.pow(10., (-120.+.005*idx)/20.))
    b = f(math.pow(10., (-120.+.005*(idx+1))/20.))
    return float(f(float(a)+(pos-idx)*(float(b)-float(a))))

def target(p, mode):
    f = np.float32
    output = f(np.clip(f(p['output']), -30., 24.))
    if mode == 'manual_output_quantized': output = qdb(output)
    db = f(output+P.makeup_db(p))
    if mode == 'combined_target_quantized_diagnostic': db = qdb(db, knob=False)
    assert mode in ('continuous_control', 'manual_output_quantized', 'combined_target_quantized_diagnostic')
    return table(db)

def states(c, mode):
    a = 1.-math.exp(-1./(c['rate']*.020))
    gain = blend = 1.
    gs, bs = np.empty(c['frames']), np.empty(c['frames'])
    for start, stop, p in zip(c['bounds'], c['bounds'][1:], c['actual_exposed_core_controls']):
        gt = target(p, mode)
        bt = float(np.float32(p['mix']))*.01
        assert p['bypass'] is False
        for n in range(start, stop):
            gain += (gt-gain)*a
            blend += (bt-blend)*a
            gs[n], bs[n] = gain, blend
    return gs, bs

def score(ym, ya, x, cm, ca, mode):
    gm, b = states(cm, mode)
    ga, ba = states(ca, mode)
    assert np.array_equal(b, ba)
    dry = (1.-b[:, None])*x.astype(float)
    raw = dry+(ga/gm)[:, None]*(ym.astype(float)-dry)
    pred = np.clip(raw, -.99, .99).astype(np.float32)
    rows = []
    for label, (start, stop) in cm['windows'].items():
        for quantity in ('stereo', 'mid', 'side'):
            def project(y):
                z = y[start:stop].astype(float)
                return z if quantity == 'stereo' else .5*(z[:, 0]+(1 if quantity == 'mid' else -1)*z[:, 1])
            rows.append(dict(label=label, bounds=[start, stop], quantity=quantity,
                             **E.metric(project(pred), project(ya))))
    prefix = next(z for z in rows if z['label'] == 'side_prefix' and z['quantity'] == 'stereo')
    settled = [3*cm['rate']//2, 2*cm['rate']]
    a, z = settled
    return dict(records=rows, full=rows[0], prefix=prefix,
                settled_prefix=dict(bounds=settled, **E.metric(pred[a:z], ya[a:z])),
                prefix_guard_pass=prefix['relative_rms'] <= 1e-4 and prefix['peak_error'] <= 1e-6,
                all_records_strict=all(z['strict'] for z in rows),
                headroom_pass=max(float(np.max(abs(y))) for y in (ym, ya, raw)) < .9,
                peaks={k: float(np.max(abs(y))) for k, y in [('manual', ym), ('auto', ya), ('preclamp_prediction', raw)]},
                clipping={str(t): {k: int(np.count_nonzero(abs(y.astype(float)) >= t))
                                   for k, y in [('manual', ym), ('auto', ya), ('prediction', pred)]}
                          for t in (.989999, .99)},
                targets={k: dict(output_control=p['output'], quantized_output=float(qdb(p['output'])),
                                 makeup_db=float(P.makeup_db(p)), linear_target=target(p, mode))
                         for k, p in [('manual', cm['actual_exposed_core_controls'][0]),
                                      ('auto', ca['actual_exposed_core_controls'][0])]},
                no_audio_gain_fit=True)

def panels():
    cs, pairs = P.cases()
    full = read(W/'oracle08-fullwet-equal-target-attempt2/ACQUISITION-RESULT.json')
    full_paths = {z['name']: z['reference_raw'] for z in full['cases']}
    old = read(W/'oracle07-autogain-routing/reference/capture-plan.json')
    old_host = read(W/'oracle07-autogain-routing/reference/HOST-REPORT.json')
    old_paths = {z['name']: str(W/'oracle07-autogain-routing/reference'/z['output']) for z in old_host['cases']}
    return [('W055_fullwet', cs, pairs, full_paths),
            ('W038_partialmix', old['cases'], read(W/'W038-autogain-scalar-mechanism/CAPTURE-PROPOSAL.json')['pairs'], old_paths)]

def holdout_cases():
    # Ordered before scientific outputs. Exact public inverse controls determine
    # realized ties; no tolerance-based snapping or reference-derived adjustment.
    levels = [-29.97, 23.97, -.25, .25, -1.25, 1.25, -8.25, 8.25,
              -6.0999, 6.0999, -6.1001, 6.1001, -6.1, 6.1,
              -.0499, .0499, -.0501, .0501, -.0001, .0001, 0.]
    out = []
    for rate in (48000, 96000):
        length = rate//4
        controls = [dict(bypass=False, threshold=0., auto_gain='Manual ', output=v,
                         speed=23., knee='Hard ', priority=0., tilt=0., mix=100.,
                         priority_freq=1000., priority_type='Bell ', priority_on_off='Off ')
                    for v in levels]
        n = [G.normalized(p) for p in controls]
        actual = [G.inverse(z, p) for z, p in zip(n, controls)]
        windows = {'full': [0, len(levels)*length]}
        for i in range(len(levels)):
            windows[f'level_{i:02d}_all'] = [i*length, (i+1)*length]
            windows[f'level_{i:02d}_settled'] = [i*length+rate//5, (i+1)*length]
        out.append(dict(name=f'w059-neutral-output-r{rate:06d}', rate=rate,
                        frames=len(levels)*length, controls=controls,
                        bounds=[i*length for i in range(len(levels)+1)], windows=windows,
                        expected_normalized_readbacks=n, actual_exposed_core_controls=actual,
                        input_generator='W059 experiment.generate_holdout(case)',
                        nominal_outputs=levels,
                        actual_tie_indices=[i for i, p in enumerate(actual)
                                            if abs(float(np.float32(p['output'])))*10.%1. == .5]))
    assert all(any(c['actual_exposed_core_controls'][i]['output'] < 0 for i in c['actual_tie_indices']) and
               any(c['actual_exposed_core_controls'][i]['output'] > 0 for i in c['actual_tie_indices']) for c in out)
    return out

def generate_holdout(c):
    n = np.arange(c['frames'], dtype=np.int64)
    side = np.where(n%2 == 0, 1./128., -1./128.).astype(np.float32)
    x = np.column_stack((side, -side))
    assert np.array_equal(x[:, 0], -x[:, 1]) and np.isfinite(x).all()
    return x

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    ast.parse(Path(__file__).read_text())
    json.dumps(builtin(dict(test=np.int64(2), zero=np.float32(0), undefined=None)), allow_nan=False)
    argv = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
            '-isystem', 'SDKROOT/usr/include/c++/v1',
            '-I'+str(SOURCE/'include'), '-dynamiclib', str(R/'probe.cpp'), '-o', str(R/'libprobe.dylib')]
    proc = subprocess.run(argv, capture_output=True, text=True)
    dump(R/'BUILD.json', dict(argv=argv, returncode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr))
    assert proc.returncode == 0
    paths = [Path(__file__).resolve(), R/'probe.cpp', R/'libprobe.dylib', R/'BUILD.json',
             W/'CHARTER.md', W/'DISPATCH-NOTES.md', W/'BASELINE.json', W/'libcurrent-main.dylib', HOST,
             W/'W055-autogain-fullwet-equal-target/protocol.py', W/'W055-autogain-fullwet-equal-target/PLAN-FREEZE.json',
             W/'W055-autogain-fullwet-equal-target/RESULT.json', W/'W055-autogain-fullwet-equal-target/REPORT.md',
             W/'W038-autogain-scalar-mechanism/experiment.py', W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT.json',
             W/'W038-autogain-scalar-mechanism/REFERENCE-REPORT.md', W/'W050-autogain-neutral-discriminator/REPORT.md',
             M/'parallel20d/06-headroom-gain-oracle/common.py',
             M/'parallel20d/independent-denormal-review/scoped_core.py', M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
             W/'oracle08-fullwet-equal-target-attempt2/ACQUISITION-RESULT.json',
             W/'oracle08-fullwet-equal-target-attempt2/REFERENCE-RESULT.json',
             W/'oracle07-autogain-routing/reference/capture-plan.json', W/'oracle07-autogain-routing/reference/HOST-REPORT.json']
    for _, _, _, raw_paths in panels(): paths += list(map(Path, raw_paths.values()))
    pins = {str(p): sha(p) for p in paths}
    pins.update(read(W/'BASELINE.json')['source_pins'])
    plan = dict(complete=True, worker='W059', experiment_count=1,
                created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
                identification_question='Does hidden 0.1dB manual Output-knob rounding explain W055 neutral-prefix errors despite continuous normalized readback?',
                primary_law='v=float32(clamp(Output,-30,24)); Q(v)=float32(copysign(floor(abs(double(v))*10+0.5)/10,v)); target=existingAmplitudeTable(float32(Q(v)+existingFloat32ThresholdKneeMakeup)). Apply to Output knob in both AG modes BEFORE makeup, not solely Manual AG mode.',
                smoothing='Existing unity reset, double 20ms one-pole before each sample; unchanged blend; exact actual exposed controls. No delay, alignment, resampling, extra reset, priming or gain fit.',
                no_fitted_parameters=True, hypothesis_origin='Root-specified 0.1dB control metadata hypothesis after W055 failures; coefficients and rounding fixed without fitting audio.',
                diagnostic_only_alternative='Quantize float32(Output+makeup) to0.1dB after addition, without Output-domain reclamp. Never selectable for promotion/fallback.',
                controls='Continuous-control predictor retained as descriptive negative comparator; W038 Output-18 grid means primary prediction must remain bitidentical to its original predictor.',
                order=[dict(panel=name, pairs=[z['name'] for z in pairs]) for name, _, pairs, _ in panels()],
                engineering='Small fixed independent Python/C++ Q/target audit across2knees*2AG*2thresholds*8Outputs; actual process target within4e-12. Shared-wet mathematical positive mock all108 W055 records strict; continuous negative predictor must miss W055prefix atbothknees/rates; fixed active waveform perturbation detected. No corpus/native/ARM builds.',
                primary_support='Engineering plus ALL4 W055 full neutral prefixes RR<=1e-4 ANDpeak<=1e-6 ANDheadroom<.9; report settled last0.5s separately. All4prefix RR must improve >=90% vs frozen continuous predictor. This supports only cached identification, not source promotion.',
                active_description='Retain all W055 108 records and W038108 records for each of3 fixed models, allfullframes/clipping/zero flags. Fullwet active scalar relation considered descriptively only with same original strong two-rate rule; original W055/W038 verdicts never changed.',
                prospective_holdout='Only if cached support, prepare additive ROOTONLY schema/request using frozen holdout_cases/generate_holdout; no capture proposal or new acquisition in initial cached phase. Allfull+level+settled stereo records primaryRR<=1e-4 ANDpeak<=1e-6; continuous diagnostic retained. Fresh architecture/production acceptance separate.',
                production_candidate=False, full248_required=False, root_only_capture=True,
                limits=['Seen cached W055/W038 only; no vendor loads or new reference by worker.',
                        'Manual-knob quantization can improve scalar prediction without explaining active waveform changes.',
                        'No production/Git/device/state/ARM/native387/listening/audible-identity acceptance.'], pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)

def verify():
    plan = read(R/'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items(): assert sha(path) == digest, path
    return plan

def engineering():
    verify()
    lib = ctypes.CDLL(str(R/'libprobe.dylib'))
    lib.w059_quantize.argtypes, lib.w059_quantize.restype = [ctypes.c_float], ctypes.c_float
    lib.w059_target.argtypes = [ctypes.c_float, ctypes.c_int, ctypes.c_float, ctypes.c_int, ctypes.c_int]
    lib.w059_target.restype = ctypes.c_float
    lib.w059_process_target.argtypes = [ctypes.c_float, ctypes.c_int, ctypes.c_float, ctypes.c_int]
    lib.w059_process_target.restype = ctypes.c_double
    thresholds = [-42., 0.]
    outputs = [-18., -8.95081901550293, -8.434783935546875, -.25, 0., .25, 6.0999, 6.1001]
    modes = ['continuous_control', 'manual_output_quantized', 'combined_target_quantized_diagnostic']
    audit = []
    for knee in ('Hard ', 'Soft '):
        for ag in ('Manual ', 'Auto '):
            for th in thresholds:
                for out in outputs:
                    p = dict(threshold=th, auto_gain=ag, output=out, knee=knee)
                    assert np.float32(lib.w059_quantize(out)).view(np.uint32) == qdb(out).view(np.uint32)
                    values = []
                    for mode_index, mode in enumerate(modes):
                        expected = target(p, mode)
                        actual = lib.w059_target(th, ag == 'Auto ', out, knee == 'Soft ', mode_index)
                        assert np.float32(actual).view(np.uint32) == np.float32(expected).view(np.uint32)
                        values.append(float(actual))
                    process = lib.w059_process_target(th, ag == 'Auto ', out, knee == 'Soft ')
                    assert abs(process-values[1]) <= 4e-12
                    audit.append(dict(controls=p, quantized_output=float(qdb(out)),
                                      targets=dict(zip(modes, values)), process_target_error=abs(process-values[1])))
    _, cs, pairs, _ = panels()[0]
    by = {c['name']: c for c in cs}
    core_rows = {}
    channel_samples = 0
    for pair in pairs:
        cm, ca = [by[pair[k]] for k in ('manual', 'auto')]
        x = E.generate(cm)
        wet = np.tanh(3*x.astype(float))*.23
        ys = []
        for c in (cm, ca):
            gain, blend = states(c, 'manual_output_quantized')
            y = ((1-blend[:, None])*x+blend[:, None]*gain[:, None]*wet).astype(np.float32)
            ys.append(y)
            channel_samples += y.size
        primary = score(ys[0], ys[1], x, cm, ca, 'manual_output_quantized')
        continuous = score(ys[0], ys[1], x, cm, ca, 'continuous_control')
        wrong = ys[1].copy()
        wrong[2*cm['rate']:, 0] *= np.float32(.96)
        negative = score(ys[0], wrong, x, cm, ca, 'manual_output_quantized')
        assert primary['all_records_strict'] and primary['prefix_guard_pass'] and primary['headroom_pass']
        assert continuous['prefix']['relative_rms'] > 1e-3
        assert next(z for z in negative['records'] if z['label'] == 'active_all' and z['quantity'] == 'stereo')['strong_disagreement']
        core_rows[pair['name']] = dict(primary=primary, continuous_negative=continuous, waveform_negative=negative)
        del x, ys, wrong, y
    verify()
    dump(R/'ENGINEERING.json', dict(complete=True, all_pass=True, target_programs=len(audit),
         target_bit_checks=len(audit)*3, target_audit=audit, process_error_max=max(z['process_target_error'] for z in audit),
         mock_streams=8, mock_channel_samples=channel_samples,
         mock_pairs=core_rows, actual_core_target_checked=True, full_core_streams=0,
         new_reference_calls=0, retained_generated_audio=0))
    print('ENGINEERING_PASS', len(audit), flush=True)

def analyze():
    verify()
    assert read(R/'ENGINEERING.json')['all_pass']
    result = {}
    modes = ('continuous_control', 'manual_output_quantized', 'combined_target_quantized_diagnostic')
    for name, cs, pairs, paths in panels():
        by = {c['name']: c for c in cs}
        pair_rows = {}
        for pair in pairs:
            cm, ca = [by[pair[k]] for k in ('manual', 'auto')]
            x = E.generate(cm)
            ym, ya = [np.fromfile(paths[c['name']], np.float32).reshape(-1, 2) for c in (cm, ca)]
            assert ym.shape == ya.shape == x.shape and np.isfinite(ym).all() and np.isfinite(ya).all()
            pair_rows[pair['name']] = {mode: score(ym, ya, x, cm, ca, mode) for mode in modes}
            if name == 'W038_partialmix':
                assert pair_rows[pair['name']]['continuous_control'] == pair_rows[pair['name']]['manual_output_quantized']
                old = E.pair_score(ym, ya, x, cm, ca, cm['actual_exposed_core_controls'], ca['actual_exposed_core_controls'])
                assert old['records'] == pair_rows[pair['name']]['continuous_control']['records']
            del x, ym, ya
        result[name] = pair_rows
    full = result['W055_fullwet']
    support = all(z['manual_output_quantized']['prefix_guard_pass'] and z['manual_output_quantized']['headroom_pass'] and
                  z['manual_output_quantized']['prefix']['relative_rms'] <= .1*z['continuous_control']['prefix']['relative_rms']
                  for z in full.values())
    decision = dict(cached_manual_quantization_supported=support,
                    status='CACHED_MANUAL_QUANTIZATION_SUPPORTED' if support else 'CACHED_MANUAL_QUANTIZATION_NOT_SUPPORTED',
                    original_W055_W038_verdicts_unchanged=True, production_development_eligible=False,
                    true_acceptance=False, no_gain_inferred_from_audio=True, unique_vendor_architecture_identified=False)
    verify()
    dump(R/'RESULT.json', dict(complete=True, worker='W059', experiment_count=1,
                              plan_sha256=sha(R/'PLAN-FREEZE.json'), decision=decision,
                              panels=result, records_per_model=216, models=3, total_records=648,
                              root_holdout_requested=support, new_reference_calls=0, generated_audio_saved=0,
                              production_edits=0, Git_mutations=0, device_actions=0))
    print(decision['status'], flush=True)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['freeze', 'engineering', 'analyze'])
    args = ap.parse_args()
    globals()[args.action]()
