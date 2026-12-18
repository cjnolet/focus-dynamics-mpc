"""W066 same-Output Manual Mix necessary relation. Never loads a vendor plugin."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W, M = R.parent, R.parent.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD = W/'oracle07-autogain-routing'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

A = module(W/'W060-mix-linearity/experiment.py', '_w066_w060')
E, G = A.E, A.G
score, verdict = A.score, A.verdict
generate = E.generate

def native(x):
    if isinstance(x, dict): return {str(k): native(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [native(v) for v in x]
    if isinstance(x, np.generic): return native(x.item())
    return x

def dump(path, obj):
    with Path(path).open('x') as f:
        f.write(json.dumps(native(obj), indent=2, allow_nan=False)+'\n')

def metadata():
    """No reference output samples are read; only metadata and input bytes."""
    plan = read(OLD/'reference/capture-plan.json')
    host = read(OLD/'reference/HOST-REPORT.json')
    manifest = read(W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT-MANIFEST.json')
    for key in ('root_serialized_capture', 'cached_validation_uint32_exact', 'component_pins_verified',
                'all_control_readbacks_exact', 'all_API_latencies_zero', 'once_only_no_retry'):
        assert manifest[key] is True, key
    pairs = []
    for rate in (48000, 96000):
        for knee in ('hard', 'soft'):
            name = f'w038-{knee}-manual-r{rate:06d}'
            c63 = next(c for c in plan['cases'] if c['name'] == name)
            h, n63, p63 = A.check_case(c63, host)
            assert p63['auto_gain'] == 'Manual ' and p63['mix'] == 63. and p63['output'] == -18.
            p = c63['controls'][0] | dict(mix=100.)
            n = G.normalized(p)
            actual = G.inverse(n, p)
            c100 = {k: v for k, v in c63.items() if k not in ('input', 'input_f32')}
            c100.update(name=f'w066-{knee}-manual-r{rate:06d}', controls=[p],
                expected_normalized_readbacks=[n], actual_exposed_core_controls=[actual])
            for left, right in ((c63['controls'][0], p), (n63, n), (p63, actual)):
                assert {k:v for k,v in left.items() if k != 'mix'} == {k:v for k,v in right.items() if k != 'mix'}
            assert actual['mix'] == 100. and actual['output'] == -18. and actual['auto_gain'] == 'Manual '
            x = generate(c63)
            digest = hashlib.sha256(x.tobytes()).hexdigest()
            assert digest == c63['input_f32_sha256'] == sha(c63['input_f32'])
            assert sha(c63['input']) == c63['input_sha256']
            del x
            record = next(v for v in manifest['cases'] if v['name'] == name)
            assert record['actual_process_controls'] == [p63]
            reference = OLD/'reference'/h['output']
            assert str(reference) == record['reference']
            pairs.append(dict(name=f'{knee}-r{rate:06d}', rate=rate, knee=knee,
                mix63_case=c63, mix100_case=c100, reference63=str(reference),
                reference63_sha256=record['reference_sha256'], input_raw_sha256=digest,
                input_and_all_nonmix_controls_equal=True, exact_grid_Output_minus18=True))
    return pairs

def cases():
    return read(R/'CAPTURE-PROPOSAL.json')['cases']

def verify():
    plan = read(R/'PLAN-FREEZE.json')
    for p, h in plan['pins'].items(): assert sha(p) == h, p
    return plan

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    for p in R.glob('*.py'): ast.parse(p.read_text())
    json.dumps(native(dict(x=np.float32(0), n=np.int64(1), b=np.bool_(True), null=None)), allow_nan=False)
    pairs = metadata()
    cs = [v['mix100_case'] for v in pairs]
    old = read(OLD/'ROOT-ORACLE-FREEZE.json')
    bundle = read(OLD/'reference/capture-plan.json')['reference_bundle']
    known = read(OLD/'validation/capture-plan.json')
    payload = dict(reference_component=old['component'], reference_bundle=bundle,
        reviewer_plan_sha256='METADATA_PREFLIGHT_ONLY', cases=[c|dict(input='ROOT-CASEWISE/input.npy', input_f32='ROOT-CASEWISE/input.f32') for c in cs])
    schema = G.validate(payload, known, load_inputs=False)
    assert schema['all_cases_valid'] and schema['cases'] == 4
    dump(R/'METADATA-PREFLIGHT.json', dict(complete=True, all_pass=True, output_audio_samples_read=0, pairs=pairs))
    dump(R/'SCHEMA-PREFLIGHT.json', schema)
    dump(R/'CAPTURE-PROPOSAL.json', dict(complete=True, worker='W066', reference_component=old['component'],
        reference_bundle=bundle, cases=cs, new_stream_budget=4, cached_validation_budget=1,
        root_only=True, casewise_transient_inputs=True))
    paths = list(R.glob('*.py'))+[R/'METADATA-PREFLIGHT.json', R/'SCHEMA-PREFLIGHT.json', R/'CAPTURE-PROPOSAL.json',
        W/'CHARTER.md', W/'DISPATCH-NOTES.md', W/'BASELINE.json', W/'libcurrent-main.dylib',
        W/'W038-autogain-scalar-mechanism/experiment.py', W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT-MANIFEST.json',
        W/'W038-autogain-scalar-mechanism/REFERENCE-REPORT.md',
        W/'W055-autogain-fullwet-equal-target/REPORT.md', W/'W055-autogain-fullwet-equal-target/root_acquire.py',
        W/'W060-mix-linearity/experiment.py', W/'W060-mix-linearity/PLAN-FREEZE.json',
        W/'W060-mix-linearity/RESULT.json', W/'W060-mix-linearity/ENGINEERING.json', W/'W060-mix-linearity/AUDIT.json',
        W/'W064-filter-gain-mix/REPORT-v2.md', OLD/'ROOT-ORACLE-FREEZE.json',
        OLD/'reference/capture-plan.json', OLD/'reference/HOST-REPORT.json', OLD/'validation/capture-plan.json',
        Path(old['host']), Path(old['validation_original_reference_f32']), HOST,
        M/'parallel20d/06-headroom-gain-oracle/common.py', M/'parallel20d/independent-denormal-review/scoped_core.py',
        M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']
    pins = {str(p):sha(p) for p in paths}
    baseline = read(W/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
        pins[p] = h
    assert sha(W/'libcurrent-main.dylib') == baseline['library_sha256']
    for pair in pairs:
        for p, h in ((pair['reference63'], pair['reference63_sha256']),
                     (pair['mix63_case']['input_f32'], pair['input_raw_sha256'])):
            assert sha(p) == h, p
            pins[p] = h
    for p, h in read(W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
        if '/Library/Audio/Plug-Ins/VST3/' in p:
            assert sha(p) == h, p
            pins[p] = h
    dump(R/'PLAN-FREEZE.json', dict(complete=True, worker='W066', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        question='Does the W060 shared-wet Mix failure persist with AutoGain OFF at the exact SAME grid Output -18? Generic Mix interaction versus dependence on AutoGain setting.',
        hypothesis='Manual y63=x+b(t)*(y100-x), all controls/source/reset/sample clock identical except Mix63/100.',
        relation='Unchanged W060 score: raw double prediction x+b*(ManualMix100-x); no makeup law, no Manual off-grid scaling, no gain/time/phase fit, alignment, resampling, clamp, delay or FIFO.',
        state='b reset1; before every sample b+=(.63-b)*(1-exp(-1/(rate*.020))); Mix100 stays1. No extra reset/prime/preroll/staging.',
        numerical_budget=read(W/'W060-mix-linearity/PLAN-FREEZE.json')['budget'],
        gates=read(W/'W060-mix-linearity/PLAN-FREEZE.json')['guards'],
        engineering='8 scoped fresh-core streams raw128 with actual exposed controls: every108 record within unchanged budget AND strictRR/peak1e-4; API0. Nonlinear shared-wet positive passes; active-only Mix-dependent filtered-profile negative rejected bothknees/rates; wrong readback rejected. W060 needed48/96k .63/1 binary32 state-bound checks pinned unchanged.',
        inference='Manual robust failure bothknees/rates plus prior Auto robust failure rejects an AutoGain-only explanation on this source, without unique architecture. Manual all108 withinbudget plus guards supports dependence on AG setting on this source, without proving compensation. Any partial/intermediate/guard failure remains expressly unresolved.',
        original_W038_W055_W060_W064_results_unchanged=True, order=[c['name'] for c in cs],
        coverage='4 newstreams +4 originalManualMix63;4pairs*9originalwindows*3quantities=108records; all raw4s frames, clipping and zero-energy flags retained.',
        acquisition='ROOTONLY:1 mandatorycachedfulluint32exact validation then4 newstreams once, freshpluginpercase, casewiseTemporaryDirectory inputcleanup; rootprivate references only.',
        no_candidate_DSP=True, worker_vendor_loads=0, new_reference_budget_root=4, cached_validation_budget_root=1,
        limits=['Fixed W038 source/controls at48/96k; necessary relation only, no unique internal routing/compensation identification.',
            'No production correction, full248, freshmodelacceptance, native387/ARM/state/UI/MPC/CPU/listening/sonicidentity claim.',
            'API0 is distinct from causal phase and host/hardware roundtrip latency.'], pins=pins))
    print('W066_FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)

def analyze(manifest_path, output):
    verify()
    assert read(R/'ENGINEERING.json')['all_pass']
    m = read(manifest_path)
    for key in ('root_serialized_capture', 'cached_validation_uint32_exact', 'component_pins_verified',
                'all_control_readbacks_exact', 'all_API_latencies_zero', 'once_only_no_retry'):
        assert m[key] is True, key
    assert m['new_reference_streams'] == 4 and m['cached_validation_streams'] == 1
    assert [v['name'] for v in m['cases']] == [c['name'] for c in cases()]
    pairs, rows = read(R/'METADATA-PREFLIGHT.json')['pairs'], {}
    for pair, record in zip(pairs, m['cases']):
        c63, c100 = pair['mix63_case'], pair['mix100_case']
        assert record['actual_process_controls'] == c100['actual_exposed_core_controls']
        assert record['input_raw_sha256'] == pair['input_raw_sha256']
        assert sha(record['reference_raw']) == record['reference_raw_sha256']
        cp, hp = Path(record['capture_plan']), Path(record['host_report'])
        capture = read(cp)['cases'][0]
        for key, value in c100.items(): assert capture[key] == value, key
        A.check_case(c100, read(hp))
        x = generate(c63)
        y63 = np.fromfile(pair['reference63'], np.float32).reshape(-1, 2)
        y100 = np.fromfile(record['reference_raw'], np.float32).reshape(-1, 2)
        rows[pair['name']] = score(y63, y100, x, c63)
        del x, y63, y100
    decision = verdict(rows)
    auto = read(W/'W060-mix-linearity/RESULT.json')['verdict']
    assert auto['status'] == 'REJECT_SHARED_WET_PARALLEL_MIX_BOTH_KNEES_RATES'
    status = decision['status']
    inference = ('MIX_FAILURE_NOT_RESTRICTED_TO_AUTOGAIN_ON' if status == 'REJECT_SHARED_WET_PARALLEL_MIX_BOTH_KNEES_RATES' else
        'AUTOGAIN_SETTING_DEPENDENCE_SUPPORTED_ON_FIXED_SOURCE' if status == 'NOT_REJECTED_WITHIN_REGISTERED_NUMERICS_CLASS' else
        'UNRESOLVED_MANUAL_MODE_DISCRIMINATOR')
    result = dict(complete=True, worker='W066', experiment_count=1, verdict=decision,
        cross_AutoGain_inference=inference, prior_AutoGain_ON_verdict=auto,
        unique_architecture_or_compensation_identified=False, pairs=rows, records=108,
        new_reference_streams_root=4, existing_Manual_reference_streams=4, worker_vendor_calls=0,
        acquisition_manifest=str(Path(manifest_path).resolve()), acquisition_sha256=sha(manifest_path),
        no_manual_offgrid_scaling=True, no_makeup_law=True, all_frames_windows_and_zero_flags_retained=True,
        candidate_patch=False, development_eligible=False, production_acceptance=False,
        saved_candidate_audio=0, plan_sha256=sha(R/'PLAN-FREEZE.json'), engineering_sha256=sha(R/'ENGINEERING.json'),
        limits=read(R/'PLAN-FREEZE.json')['limits'])
    verify()
    dump(output, result)
    print('W066_RESULT', status, inference, flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['freeze', 'analyze'])
    p.add_argument('--manifest', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    if a.command == 'freeze': freeze()
    else: analyze(a.manifest, a.output)
