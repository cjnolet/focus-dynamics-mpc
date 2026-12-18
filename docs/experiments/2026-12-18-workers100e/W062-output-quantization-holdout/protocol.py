"""W062 independent prospective reducer. Never loads a vendor plugin."""
from pathlib import Path
import ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
OLD = W/'W059-output-quantization'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

G = module(M/'parallel20d/06-headroom-gain-oracle/common.py', '_w062_schema')

def native(x):
    if isinstance(x, dict): return {str(k): native(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [native(v) for v in x]
    if isinstance(x, np.generic): return native(x.item())
    return x

def dump(path, obj):
    with Path(path).open('x') as f:
        f.write(json.dumps(native(obj), indent=2, allow_nan=False)+'\n')

def verify():
    plan = read(R/'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    return plan

def cases():
    return read(OLD/'HOLDOUT-PROPOSAL.json')['cases']

def generate(c):
    # Independent form of the predeclared exact alternating pure-SIDE signal.
    y = np.empty((c['frames'], 2), np.float32)
    y[0::2, 0], y[1::2, 0] = 2.**-7, -2.**-7
    y[:, 1] = -y[:, 0]
    return y

def quantize(db):
    db = float(np.float32(min(24., max(-30., float(np.float32(db))))))
    return np.float32(math.copysign(math.floor(abs(db)*10.+.5)*.1, db))

def amplitude(db):
    # Source formula, independently transcribed; no W059 target/reducer imports.
    db = float(np.float32(db))
    if db == 0.: return 1.
    position = (min(60., max(-120., db))+120.)*200.
    index = math.floor(position)
    values = [float(np.float32(10.**((-120.+.005*i)/20.))) for i in (index, index+1)]
    return float(np.float32(values[0]+(position-index)*(values[1]-values[0])))

def target(p, mode):
    assert p['auto_gain'] == 'Manual ' and p['threshold'] == 0.
    assert mode in ('output_quantized', 'continuous', 'combined_quantized_diagnostic')
    db = np.float32(p['output'])
    if mode != 'continuous': db = quantize(db)
    return amplitude(db)

def predict(c, mode):
    gain, alpha = 1., -math.expm1(-1./(.020*c['rate']))
    # Use the source's exact 1-exp arithmetic in the operative recurrence.
    alpha = 1.-math.exp(-1./(.020*c['rate']))
    y = generate(c)
    events = []
    for i, (a, z, p) in enumerate(zip(c['bounds'], c['bounds'][1:], c['actual_exposed_core_controls'])):
        start = gain
        t = target(p, mode)
        for n in range(a, z):
            gain += alpha*(t-gain)
            y[n, 0] = np.float32(float(y[n, 0])*gain)
            y[n, 1] = -y[n, 0]
        events.append(dict(segment=i, frame=a, actual_output=p['output'],
            quantized_output=float(quantize(p['output'])), source_target=t,
            previous_gain=start, first_gain=start+alpha*(t-start), last_gain=gain,
            exact_public_tie=abs(float(np.float32(p['output'])))*10.%1. == .5))
    return y, events

def metric(y, ref):
    y, ref = np.asarray(y, np.float64), np.asarray(ref, np.float64)
    e = y-ref
    energy, error = float(np.sum(ref*ref)), float(np.sum(e*e))
    rr = math.sqrt(error/max(energy, 1e-40))
    peak = float(np.max(np.abs(e)))
    return dict(absolute_rms=math.sqrt(error/e.size), relative_rms=rr, peak_error=peak,
        reference_zero_energy=energy == 0., relative_rms_defined=energy != 0.,
        strict=rr <= 1e-4 and peak <= 1e-6)

def score(c, y, reference):
    rows = []
    for label, (a, z) in c['windows'].items():
        for quantity in ('stereo', 'mid', 'side'):
            def project(v):
                v = v[a:z].astype(np.float64)
                return v if quantity == 'stereo' else .5*(v[:, 0]+(1 if quantity == 'mid' else -1)*v[:, 1])
            rows.append(dict(label=label, bounds=[a, z], quantity=quantity,
                **metric(project(y), project(reference))))
    return dict(records=rows, full=rows[0],
        all_stereo_strict=all(row['strict'] for row in rows if row['quantity'] == 'stereo'),
        all_quantities_strict=all(row['strict'] for row in rows),
        prediction_peak=float(np.max(np.abs(y))), reference_peak=float(np.max(np.abs(reference))),
        headroom_pass=max(float(np.max(np.abs(y))), float(np.max(np.abs(reference)))) < .9,
        clipping={str(t): {name: int(np.count_nonzero(abs(v.astype(float)) >= t))
            for name, v in [('prediction', y), ('reference', reference)]} for t in (.989999, .99)})

def analyze(manifest_path, output):
    verify()
    m = read(manifest_path)
    for key in ('root_serialized_capture', 'cached_validation_uint32_exact', 'component_pins_verified',
                'all_control_readbacks_exact', 'all_API_latencies_zero', 'once_only_no_retry'):
        assert m[key] is True, key
    assert m['new_reference_streams'] == 2 and m['cached_validation_streams'] == 1
    assert [v['name'] for v in m['cases']] == [c['name'] for c in cases()]
    results = []
    for c, record in zip(cases(), m['cases']):
        assert sha(record['reference_raw']) == record['reference_raw_sha256']
        assert record['actual_process_controls'] == c['actual_exposed_core_controls']
        ref = np.fromfile(record['reference_raw'], np.float32).reshape(-1, 2)
        assert ref.shape == (c['frames'], 2) and np.isfinite(ref).all()
        assert record['input_raw_sha256'] == hashlib.sha256(generate(c).tobytes()).hexdigest()
        models, events = {}, {}
        for mode in ('output_quantized', 'continuous', 'combined_quantized_diagnostic'):
            y, event = predict(c, mode)
            models[mode] = score(c, y, ref)
            events[mode] = event
            del y
        primary, negative = models['output_quantized'], models['continuous']
        results.append(dict(name=c['name'], rate=c['rate'], models=models, events=events,
            first_input_nonzero_frame=0,
            first_reference_nonzero_frame=int(np.flatnonzero(np.any(ref != 0., axis=1))[0]),
            continuous_negative_detected=negative['full']['relative_rms'] > 1e-4 and
                negative['full']['relative_rms'] >= 10.*primary['full']['relative_rms'],
            combined_diagnostic_identical_by_zero_makeup=models['combined_quantized_diagnostic'] == primary))
        del ref
    primary_pass = all(r['models']['output_quantized']['all_stereo_strict'] and
        r['models']['output_quantized']['headroom_pass'] and r['first_reference_nonzero_frame'] == 0 for r in results)
    negative_detected = all(r['continuous_negative_detected'] for r in results)
    result = dict(complete=True, worker='W062', experiment_count=1,
        acquisition_manifest=str(Path(manifest_path).resolve()), acquisition_sha256=sha(manifest_path),
        cases=results, decision=dict(prospective_neutral_output_quantization_supported=primary_pass and negative_detected,
            all_original_primary_guards_pass=primary_pass, continuous_negative_detected=negative_detected,
            production_acceptance=False, pre_vs_post_makeup_identified=False,
            startup_failures_if_any_retained=True, original_W055_verdict_unchanged=True),
        coverage=dict(fresh_streams=2, rates=[48000, 96000], segments_per_stream=23,
            windows_per_stream=47, stereo_primary_records=94, total_model_records=846,
            worker_reference_loads=0, saved_candidate_audio=0),
        limits=['Neutral threshold0/manual/pureSIDE only; zero makeup makes combined-target alternative observationally identical.',
            'No AG/active compression/Mix/limiter or full248 acceptance; no native387/ARM/state/UI/listening/device qualification.',
            'No audio FIFO, delay, alignment, gain/time/phase fit or reference-selected parameter.'])
    dump(output, result)
    return result

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    for f in (R/'protocol.py', R/'root_acquire.py'):
        ast.parse(f.read_text())
    json.dumps(native(dict(zero=np.float32(0), integer=np.int64(1), null=None)), allow_nan=False)
    old_request = read(OLD/'ROOT-READY-REQUEST.json')
    for path, digest in old_request['pins'].items(): assert sha(path) == digest, path
    paths = [R/'protocol.py', R/'root_acquire.py', W/'CHARTER.md', W/'DISPATCH-NOTES.md',
        OLD/'ROOT-READY-REQUEST.json', OLD/'HOLDOUT-PROPOSAL.json', OLD/'HOLDOUT-PREFLIGHT.json',
        OLD/'PLAN-FREEZE.json', OLD/'REPORT.md', OLD/'RESULT.json',
        M/'parallel20d/06-headroom-gain-oracle/common.py',
        W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json',
        W/'oracle07-autogain-routing/validation/capture-plan.json']
    old = read(W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json')
    paths += [Path(old['host']), Path(old['validation_original_reference_f32'])]
    paths += sorted((SOURCE/'include/focus').glob('*.hpp'))+[SOURCE/'tools/core_stream.cpp']
    dump(R/'PLAN-FREEZE.json', dict(complete=True, worker='W062', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_fresh_outputs_before_freeze=False,
        question='Independent prospective two-rate test of fixed W059 manual Output Q0.1 law, actual float32 public inverse/ties and event-sample20ms recurrence.',
        law='Q(v)=float32(copysign(floor(abs(double(float32(clamp(v,-30,24))))*10+.5)/10,v)); before existing float32 makeup. No tolerance snapping.',
        prediction='Source amplitude table; double unity-reset gain += (target-gain)*(1-exp(-1/(rate*.020))) before current sample; float32(gain*exact alternating SIDE1/128). No staging/delay/FIFO.',
        cases=[dict(name=c['name'], rate=c['rate'], frames=c['frames'], bounds=c['bounds']) for c in cases()],
        original_gates='Every94 full/level_all/level_settled stereo record RR<=1e-4 ANDpeak<=1e-6; all frames finite,headroom<.9,exact public readbacks/component pins,API0,first reference sample nonzero0. No retries/gate relaxation.',
        negative='Continuous unrounded table target retained; both fullRR>1e-4 and>=10x primaryRR required for useful discrimination.',
        diagnostics='MID/SIDE all windows; combined Q(Output+makeup) frozen diagnostic only, necessarily identical because makeup0. It cannot test makeup ordering.',
        engineering='Independent public inverse/ties/input/schema check; exact private single-law core vs independent reducer both rates raw128, block1/37/512 prefix/reset check; maxerror<=1e-8,API0/onset0. No audio retained.',
        no_sweep=True, worker_plugin_loads=0, root_fresh_budget=2, root_cached_validation_budget=1,
        production_candidate=False, full248_required=False,
        original_W055_failure_unchanged=True, pins={str(p):sha(p) for p in paths}))

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--freeze', action='store_true')
    p.add_argument('--manifest', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    if a.freeze: freeze()
    else: analyze(a.manifest, a.output)
