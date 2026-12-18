from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes, datetime, difflib, hashlib, itertools, json, math, os, shutil, subprocess, traceback
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, dump, sha = C.read, C.dump, C.sha
BASE_T = 22.235610575870407
TOKEN = '22.235610575870407f'
COMPILER = ['clang++', '-std=c++17', '-isysroot',
    'SDKROOT', '-isystem',
    'SDKROOT/usr/include/c++/v1']


def literal(temperature):
    s = format(temperature, '.17g')
    return (s if '.' in s or 'e' in s else s + '.') + 'f'


def compile_program(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, (str(prefix), p.stderr)


def build_trial(index, temperature, baseline):
    folder = R / 'trials' / f'T{index:02d}'
    folder.mkdir(parents=True)
    shutil.copytree(R / 'prototype/include', folder / 'include')
    header = folder / 'include/focus/dynamics.hpp'
    text = header.read_text()
    assert text.count(TOKEN) == 3
    if temperature != BASE_T:
        text = text.replace(TOKEN, literal(temperature))
        header.write_text(text)
    lib = folder / 'libtrial.dylib'
    argv = None
    if temperature == BASE_T:
        shutil.copy2(baseline['library'], lib)
        assert sha(lib) == baseline['library_sha256']
    else:
        argv = COMPILER + ['-O3', '-dynamiclib', '-I' + str(folder / 'include'),
                           str(C.SOURCE / 'tools/core_stream.cpp'), '-o', str(lib)]
        compile_program(argv, folder / 'library')
    dump(folder / 'SOURCE.json', dict(temperature=temperature,
        represented_binary32_temperature=float(np.float32(temperature)),
        header_sha256=sha(header), library_sha256=sha(lib), compiler_argv=argv,
        exact_original_source_and_library=temperature == BASE_T))
    return folder, lib


def training(plan, baseline, H):
    trace = []
    def evaluate(temperature):
        index = len(trace)
        assert index < 16 and shutil.disk_usage(R).free >= 4 * 1024**3
        folder, lib = build_trial(index, temperature, baseline)
        rows, losses = [], []
        for c in plan['training_cases']:
            for k in ['input', 'reference']:
                assert sha(c[k]) == c[k + '_sha256']
            x = np.load(c['input'], allow_pickle=False)
            ref = np.load(c['reference'], allow_pickle=False)
            y, lat = C.render(H.Core, lib, c, x)
            finite = bool(np.isfinite(y).all())
            error_energy = float(np.sum((y.astype(float) - ref.astype(float))**2)) if finite else None
            reference_energy = float(np.sum(ref.astype(float)**2))
            assert reference_energy > 0.
            loss = error_energy / reference_energy if finite else None
            exact = None
            if temperature == BASE_T:
                exact = C.score(y, ref, c) == c['baseline']
                assert exact, c['name']
            rows.append(dict(case=c['name'], finite=finite, relative_mean_squared_error=loss,
                error_energy=error_energy, reference_energy=reference_energy,
                exact_original_baseline_scalar_score=exact,
                output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), latency=lat))
            losses.append(loss)
            del x, ref, y
        valid = all(v is not None for v in losses)
        objective = math.fsum(losses) / len(losses) if valid else None
        record = dict(trial=index, temperature=temperature,
            represented_binary32_temperature=float(np.float32(temperature)), objective=objective, finite=valid,
            source=str(folder), library=str(lib), library_sha256=sha(lib), cases=rows)
        trace.append(record)
        dump(folder / 'TRAINING.json', record)
        print('TRAIN', index, format(temperature, '.17g'), objective, flush=True)
        return objective if objective is not None else float('inf')

    evaluate(BASE_T)
    evaluate(10.)
    evaluate(40.)
    a, b = 10., 40.
    phi = (math.sqrt(5.) - 1.) / 2.
    c, d = b - phi * (b-a), a + phi * (b-a)
    fc, fd = evaluate(c), evaluate(d)
    for _ in range(11):
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - phi * (b-a)
            fc = evaluate(c)
        else:
            a, c, fc = c, d, fd
            d = a + phi * (b-a)
            fd = evaluate(d)
    assert len(trace) == 16
    valid = [r for r in trace if r['finite']]
    best = min(valid, key=lambda r: (r['objective'], abs(r['temperature']-BASE_T), r['trial']))
    spread = (max(r['objective'] for r in valid) - min(r['objective'] for r in valid)) / max(trace[0]['objective'], 1e-30)
    result = dict(complete=True, evaluations=len(trace), training_trace=trace,
        selected_trial=best['trial'], selected_temperature=best['temperature'],
        represented_binary32_temperature=best['represented_binary32_temperature'],
        baseline_objective=trace[0]['objective'], selected_objective=best['objective'],
        loss_range_fraction=spread, weak_identifiability=spread < 1e-5,
        reserved_output_renders=0, candidate_audio_arrays_saved=0)
    dump(R / 'TRAINING-RESULT.json', result)
    return result, best


def freeze_candidate(best):
    folder = R / 'candidate'
    folder.mkdir()
    shutil.copytree(Path(best['source']) / 'include', folder / 'include')
    lib = folder / 'libcandidate.dylib'
    shutil.copy2(best['library'], lib)
    assert sha(lib) == best['library_sha256']
    original = (C.SOURCE / 'include/focus/dynamics.hpp').read_text()
    current = (folder / 'include/focus/dynamics.hpp').read_text()
    expected = original if best['temperature'] == BASE_T else original.replace(TOKEN, literal(best['temperature']))
    assert current == expected
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), current.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    probes = {}
    for name, include in [('baseline', R / 'prototype/include'), ('candidate', folder / 'include')]:
        probe = folder / ('libprobe-' + name + '.dylib')
        argv = COMPILER + ['-O3', '-dynamiclib', '-I' + str(include), str(R / 'probe.cpp'), '-o', str(probe)]
        compile_program(argv, folder / ('probe-' + name))
        probes[name] = str(probe)
    pins = {str(p): sha(p) for p in [R / 'PLAN-FREEZE.json', R / 'TRAINING-RESULT.json', R / 'candidate.patch', lib]}
    pins.update({p: sha(p) for p in probes.values()})
    for p in (folder / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        selected_trial=best['trial'], temperature=best['temperature'],
        represented_binary32_temperature=best['represented_binary32_temperature'],
        library=str(lib), probes=probes, pins=pins, reserved_output_renders=0,
        exact_selected_trial_source_and_library=True, no_after_failure_fallback=True))
    return folder, lib, probes


def open_probe(path):
    p = ctypes.CDLL(str(path))
    p.w027_new.argtypes = [ctypes.c_float]
    p.w027_new.restype = ctypes.c_void_p
    p.w027_free.argtypes = [ctypes.c_void_p]
    p.w027_curve.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
        ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.POINTER(ctypes.c_float)]
    return p


def curve(p, handle, row):
    out = (ctypes.c_float * 16)()
    p.w027_curve(handle, *row, out)
    return np.ctypeslib.as_array(out).copy()


def basic_engineering(plan, baseline, H, lib, probes):
    a, b = open_probe(probes['baseline']), open_probe(probes['candidate'])
    grid = plan['engineering']['grid']
    rows = unchanged = amplitudes = failed = 0
    maximum = 0.
    for rate in grid['rates']:
        ah, bh = a.w027_new(rate), b.w027_new(rate)
        try:
            for row in itertools.product(grid['types'], grid['on'], grid['priority'], grid['tilt'], grid['frequency']):
                old, new = curve(a, ah, row), curve(b, bh, row)
                rows += 1
                amplitudes += len(new)
                failed += not bool(np.isfinite(new).all() and (new > 0.).all())
                maximum = max(maximum, float(np.max(new)))
                if row[0] != 0 or row[1] == 0 or row[2] == 0.:
                    unchanged += 1
                    failed += not np.array_equal(old.view(np.uint32), new.view(np.uint32))
        finally:
            a.w027_free(ah)
            b.w027_free(bh)
    onsets = []
    for rate in grid['rates']:
        x = np.zeros((4096, 2), np.float32)
        x[31] = [.125, -.09375]
        control = dict(threshold=-42., auto_gain='Manual ', knee='Hard ', priority=12., tilt=6., priority_freq=1700.)
        c = dict(rate=rate, bounds=[0, len(x)], process_controls=[control])
        old, oldlat = C.render(H.Core, baseline['library'], c, x)
        new, lat = C.render(H.Core, lib, c, x)
        first_old = int(np.flatnonzero(np.any(old != 0., axis=1))[0])
        first_new = int(np.flatnonzero(np.any(new != 0., axis=1))[0])
        good = bool(np.isfinite(new).all() and first_new == first_old == 31)
        failed += not good
        onsets.append(dict(rate=rate, input_onset=31, baseline_onset=first_old,
            candidate_onset=first_new, finite=bool(np.isfinite(new).all()), latency_readbacks=lat,
            baseline_latency_readbacks=oldlat, passed=good))
        del x, old, new
    result = dict(complete=True, passed=failed == 0, failures=failed, curve_rows=rows,
        curve_amplitude_values=amplitudes, unchanged_curve_rows_bitexact=unchanged,
        maximum_curve_amplitude=maximum, onsets=onsets, source_scope_exact_three_literals=True,
        static_domain_proof=plan['static_domain'], phase_statement='Only a scalar profile normalization changes. Filter/detector coefficients, state, process ordering and signal path unchanged; causal frequency-dependent phase may differ through changed gain distribution. No audioFIFO or calibrated delay.',
        full_engineering_conditional_on_scientific_qualification=True)
    dump(R / 'BASIC-ENGINEERING.json', result)
    return result


def conditional_engineering(plan, H, lib, probes, best):
    # Qualifier-only independent math oracle; compare direct real analytic curve,
    # allowing the frozen original float/LUT approximation at engineering scale.
    p = open_probe(probes['candidate'])
    h = p.w027_new(48000.)
    checked = failed = 0
    max_error = 0.
    T = best['represented_binary32_temperature']
    try:
        for on, priority, tilt, freq in itertools.product([0,1], [-18.,0.,8.1,18.], [-12.,0.,4.7,12.], [20.,700.,1700.,20000.]):
            actual = curve(p, h, (0,on,priority,tilt,freq)).astype(float)
            frequencies = [float(np.float32(801.8715932750625 * 2.**((b-7.)*.5760075835274948))) for b in range(16)]
            shape = [(float(np.float32(priority)) if on else 0.) * float(np.float32(.9741608787921046)) * math.exp(-.5*((math.log2(f/float(np.float32(freq)))-float(np.float32(-.618470812487771)))/1.0758604549990405)**2) for f in frequencies]
            tilts = [float(np.float32(tilt))*min(1.,max(-1.,math.log2(f/1000.)*float(np.float32(.2274437799520002)))) for f in frequencies]
            norm = T*math.log10(math.fsum(10.**((s+t)/T) for s,t in zip(shape,tilts))/math.fsum(10.**(t/T) for t in tilts)) + float(np.float32(.45191603584026113))*10.*math.log10(math.fsum(10.**(t/10.) for t in tilts)/16.)
            expected = np.asarray([10.**((s+t-norm)/20.) for s,t in zip(shape,tilts)])
            errors = abs(actual-expected)
            max_error = max(max_error,float(np.max(errors)))
            failed += int(np.count_nonzero(errors > .0005 + .0005*abs(expected)))
            checked += 16
    finally:
        p.w027_free(h)
    partition = []
    for rate in [44100,48000,96000,192000]:
        n = np.arange(4096,dtype=float)
        x = np.stack([.15*np.sin(2*np.pi*719*n/rate),.12*np.sin(2*np.pi*1403*n/rate)],axis=1).astype(np.float32)
        controls = [dict(threshold=-42.,priority=12.,tilt=6.,knee='Hard '),
                    dict(threshold=-24.,priority=-9.,tilt=-3.,knee='Soft '),
                    dict(threshold=0.,priority=0.,tilt=0.,knee='Hard ')]
        c = dict(rate=rate,bounds=[0,1703,3001,4096],process_controls=controls)
        primary,_ = C.render(H.Core,lib,c,x,128)
        for block in [1,37,128,521]:
            y,_ = C.render(H.Core,lib,c,x,block)
            good = bool(np.array_equal(y.view(np.uint32),primary.view(np.uint32)))
            failed += not good
            partition.append(dict(rate=rate,block=block,bitexact=good))
    runs = []
    env = os.environ.copy()
    env['ASAN_OPTIONS'] = 'detect_leaks=0'
    for test in ['live_dynamics.cpp','live_controls_observed.cpp','live_stability.cpp']:
        for sanitized in [False,True]:
            name = test.removesuffix('.cpp') + ('-sanitized' if sanitized else '')
            binary = R / 'candidate' / name
            flags = ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
            argv = COMPILER + flags + ['-I'+str(R/'candidate/include'),str(C.SOURCE/'tests'/test),'-o',str(binary)]
            compile_program(argv,R/'candidate'/name)
            run = subprocess.run([str(binary)],env=env,capture_output=True,text=True,timeout=180)
            (R/'candidate'/(name+'.stdout')).write_text(run.stdout)
            (R/'candidate'/(name+'.stderr')).write_text(run.stderr)
            runs.append(dict(name=name,returncode=run.returncode,passed=run.returncode==0))
            failed += run.returncode != 0
    result = dict(complete=True,passed=failed==0,failures=failed,
        independent_analytic_curve_checks=checked,maximum_analytic_absolute_error=max_error,
        analytic_tolerance='.0005+.0005*abs(referenceAmplitude); approximation engineering only, not audio acceptance.',
        partition_and_fresh_reset=partition,original_tests=runs)
    dump(R/'CONDITIONAL-ENGINEERING.json',result)
    return result


def main():
    plan = read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    baseline = read(ROOT/'BASELINE.json')
    H = C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w027_host')
    trained,best = training(plan,baseline,H)
    folder,lib,probes = freeze_candidate(best)
    basic = basic_engineering(plan,baseline,H,lib,probes)
    score_plan = dict(out=str(R/'reserved-validation'),library=str(lib),
        panel=plan['reserved_panel'],target_cases=plan['reserved_target_cases'],target=plan['prospective_target'],
        pins={str(R/'CANDIDATE-FREEZE.json'):sha(R/'CANDIDATE-FREEZE.json')})
    dump(R/'SCORER-PLAN.json',score_plan)
    with (R/'validation.stdout').open('x') as out,(R/'validation.stderr').open('x') as err:
        p = subprocess.run([sys.executable,str(ROOT/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],stdout=out,stderr=err,timeout=1800)
    assert p.returncode==0,'Shared scorer setup/execution failure'
    validation = read(R/'reserved-validation/RESULT.json')
    extended = conditional_engineering(plan,H,lib,probes,best) if validation['development_eligible'] and basic['passed'] else None
    for pins in [plan['pins'],read(R/'CANDIDATE-FREEZE.json')['pins']]:
        for path,h in pins.items():
            assert sha(path)==h,path
    dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W027',experiment_count=1,
        training=trained,basic_engineering=basic,conditional_engineering=extended,
        validation=validation,validation_folder=str(R/'reserved-validation'),
        candidate_audio_arrays_saved=0,production_edits=0,git_actions=0,device_actions=0,
        new_reference_queries=0,true_acceptance=False))
    print('W027_COMPLETE',best['temperature'],validation['verdict'],flush=True)


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
        raise
