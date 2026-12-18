from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes, datetime, decimal, difflib, hashlib, json, math, os, shutil, subprocess, traceback
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
sha, read, dump = C.sha, C.read, C.dump
COMPILER = ['clang++', '-std=c++17', '-isysroot',
    'SDKROOT', '-isystem',
    'SDKROOT/usr/include/c++/v1']
RELEASE = 'releaseTable[b][k]=float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(timeFactor[b]))));'
ATTACK = 'attackTable[b][k]=float(1.-std::exp(-1./(double(sr)*ms*.001*double(timeFactor[b]))));'


def compile_program(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, (str(prefix), p.stderr)


def build_trial(index, alpha, baseline):
    folder = R / 'trials' / f'T{index:02d}'
    folder.mkdir(parents=True)
    shutil.copytree(R / 'prototype/include', folder / 'include')
    header = folder / 'include/focus/dynamics.hpp'
    text = header.read_text()
    assert text.count(ATTACK) == text.count(RELEASE) == 1
    if alpha != 1.:
        replacement = ATTACK.replace('double(timeFactor[b])',
                                      'double(timeFactor[b])*' + format(alpha, '.17g'))
        text = text.replace(ATTACK, replacement)
        text = text.replace(RELEASE, RELEASE.replace('double(timeFactor[b])', 'double(timeFactor[b])*' + format(alpha, '.17g')))
        header.write_text(text)
    lib = folder / 'libtrial.dylib'
    argv = None
    if alpha == 1.:
        shutil.copy2(baseline['library'], lib)
        assert sha(lib) == baseline['library_sha256']
    else:
        argv = COMPILER + ['-O3', '-dynamiclib', '-I' + str(folder / 'include'),
                           str(C.SOURCE / 'tools/core_stream.cpp'), '-o', str(lib)]
        compile_program(argv, folder / 'library')
    dump(folder / 'SOURCE.json', dict(alpha=alpha, header_sha256=sha(header),
        library_sha256=sha(lib), compiler_argv=argv,
        baseline1_reuses_exact_original_source_and_library=alpha == 1.))
    return folder, lib


def training(plan, baseline, H):
    trace = []
    def evaluate(alpha):
        index = len(trace)
        assert index < 16
        assert shutil.disk_usage(R).free >= 4 * 1024**3
        folder, lib = build_trial(index, float(alpha), baseline)
        rows, losses = [], []
        for c in plan['training_cases']:
            assert sha(c['input']) == c['input_sha256']
            reference_key = 'reference_raw' if c['reference_format'] == 'raw_float32' else 'reference'
            assert sha(c[reference_key]) == c[reference_key + '_sha256']
            x = np.load(c['input'], allow_pickle=False)
            ref = (np.fromfile(c[reference_key], dtype=np.float32).reshape(c['frames'], 2)
                   if reference_key == 'reference_raw' else np.load(c[reference_key], allow_pickle=False))
            y, lat = C.render(H.Core, lib, c, x)
            finite = bool(np.isfinite(y).all())
            error_energy = float(np.sum((y.astype(float)-ref.astype(float))**2)) if finite else None
            reference_energy = float(np.sum(ref.astype(float)**2))
            assert reference_energy > 0.
            loss = error_energy / reference_energy if finite else None
            mse = error_energy / ref.size if finite else None
            original_exact = None
            if alpha == 1.:
                score_case = (dict(c, windows=[dict(kind='named', label=k, bounds=v, quantity='stereo')
                    for k, v in c['windows'].items()]) if c['reference_format'] == 'raw_float32' else c)
                scored = C.score(y, ref, score_case)
                original_exact = scored == c['original_baseline_score']
                assert original_exact, c['name']
            rows.append(dict(case=c['name'], finite=finite, relative_mean_squared_error=loss, mean_squared_error=mse, error_energy=error_energy, reference_energy=reference_energy,
                exact_original_baseline_scalar_score=original_exact,
                output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), latency=lat))
            losses.append(loss)
            del x, ref, y
        valid = all(v is not None for v in losses)
        objective = math.fsum(losses) / len(losses) if valid else None
        record = dict(trial=index, alpha=float(alpha), objective=objective, finite=valid,
            source=str(folder), library=str(lib), library_sha256=sha(lib), cases=rows)
        trace.append(record)
        dump(folder / 'TRAINING.json', record)
        print('TRAIN', index, format(alpha, '.17g'), objective, flush=True)
        return float('inf') if objective is None else objective

    evaluate(1.)
    evaluate(.5)
    evaluate(4.)
    a, b = .5, 4.
    phi = (math.sqrt(5.) - 1.) / 2.
    c, d = b-phi*(b-a), a+phi*(b-a)
    fc, fd = evaluate(c), evaluate(d)
    for _ in range(11):
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b-phi*(b-a)
            fc = evaluate(c)
        else:
            a, c, fc = c, d, fd
            d = a+phi*(b-a)
            fd = evaluate(d)
    assert len(trace) == 16
    valid = [r for r in trace if r['finite']]
    assert valid
    best = min(valid, key=lambda r: (r['objective'], abs(r['alpha']-1.), r['trial']))
    spread = (max(r['objective'] for r in valid)-min(r['objective'] for r in valid)) / max(trace[0]['objective'], 1e-30)
    result = dict(complete=True, evaluations=len(trace), training_trace=trace,
        selected_trial=best['trial'], selected_alpha=best['alpha'],
        baseline_objective=trace[0]['objective'], selected_objective=best['objective'],
        loss_range_fraction=spread, weak_identifiability=spread < 1e-5,
        reserved_output_renders=0, candidate_audio_arrays_saved=0)
    dump(R / 'TRAINING-RESULT.json', result)
    return result, best


def prepare_candidate(best):
    candidate = R / 'candidate'
    candidate.mkdir()
    shutil.copytree(Path(best['source']) / 'include', candidate / 'include')
    lib = candidate / 'libcandidate.dylib'
    shutil.copy2(best['library'], lib)
    assert sha(lib) == best['library_sha256']
    original = (C.SOURCE / 'include/focus/dynamics.hpp').read_text()
    current = (candidate / 'include/focus/dynamics.hpp').read_text()
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), current.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    (candidate / 'selected_alpha.hpp').write_text('constexpr double selectedAlpha=' + format(best['alpha'], '.17g') + ';\n')
    engineering = []
    tests = [('contract', R / 'engineering.cpp'),
             ('live-dynamics', C.SOURCE / 'tests/live_dynamics.cpp'),
             ('live-controls', C.SOURCE / 'tests/live_controls_observed.cpp'),
             ('live-stability', C.SOURCE / 'tests/live_stability.cpp')]
    for label, cpp in tests:
        for sanitized in [False, True]:
            name = label + ('-sanitized' if sanitized else '')
            binary = candidate / name
            options = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else ['-O3']
            argv = COMPILER + options + ['-I' + str(candidate / 'include'), '-I' + str(candidate), str(cpp), '-o', str(binary)]
            compile_program(argv, candidate / name)
            engineering.append(dict(name=name, binary=str(binary), binary_sha256=sha(binary),
                source=str(cpp), source_sha256=sha(cpp), argv=argv))
    probe = candidate / 'libcoefficient-probe.dylib'
    argv = COMPILER + ['-O3', '-dynamiclib', '-I' + str(candidate / 'include'),
                       str(R / 'coefficient_probe.cpp'), '-o', str(probe)]
    compile_program(argv, candidate / 'coefficient-probe')
    return candidate, lib, engineering, probe


def decimal_probe(probe, alpha):
    lib = ctypes.CDLL(str(probe))
    lib.w025_timefactor.argtypes = [ctypes.c_int]
    lib.w025_timefactor.restype = ctypes.c_double
    lib.w025_table.argtypes = [ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.w025_table.restype = ctypes.c_float
    decimal.getcontext().prec = 80
    D = decimal.Decimal
    maximum = 0.; max_ulp = 0.; checks = 0; failed = 0
    rates = [8000, 44100, 48000, 88200, 96000, 192000]
    indices = [0, 1, 2, 9, 24, 36, 399]
    for sr in rates:
        for b in range(16):
            tf = D.from_float(lib.w025_timefactor(b))
            for k in indices:
                for release in [0, 1]:
                    ms = D(max(10, 2*(k+1)) if release else k+1)
                    scale = D.from_float(alpha)
                    exact = D(1)-(-D(1)/(D(sr)*ms*D('.001')*tf*scale)).exp()
                    actual = lib.w025_table(sr, b, k, release)
                    error = abs(D.from_float(actual)-exact)
                    # Spacing at the coefficient value; formula references real .001,
                    # while C++ binary64 .001 rounding is included in this tolerance.
                    f = np.float32(actual)
                    ulp = float(np.nextafter(f, np.float32(np.inf), dtype=np.float32)-f)
                    maximum = max(maximum, float(error))
                    max_ulp = max(max_ulp, float(error)/ulp)
                    failed += error > D.from_float(.501*ulp+1e-15)
                    checks += 1
    return dict(complete=True, passed=failed == 0, checks=checks, failures=failed,
        decimal_precision=80, maximum_absolute_error=maximum, maximum_float_ulp_error=max_ulp,
        tolerance='.501 coefficient floatULP +1e-15; independently evaluated real formula at stored float timeFactor.',
        both_physical_time_constants_scaled=True, candidate_audio_arrays_saved=0)


def diagnostic_panel(plan, baseline, H, lib):
    # Engineering failure still completes the registered scientific panel, without248.
    folder = R / 'engineering-veto-panel'
    folder.mkdir();(folder / 'cases').mkdir()
    cases = {c['name']: c for c in baseline['cases']}
    rows = {};strict=[];material=[];clips=[];invalid=[]
    for name in plan['reserved_panel']:
        c = cases[name]
        for k in ['input', 'reference']:
            assert sha(c[k]) == c[k+'_sha256']
        x = np.load(c['input'], allow_pickle=False)
        ref = np.load(c['reference'], allow_pickle=False)
        y, lat = C.render(H.Core, lib, c, x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name, nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))))
            break
        new = C.score(y, ref, c);old = c['baseline'];checks = C.compare(old, new, name)
        strict.extend(checks['strict_losses']);material.extend(checks['material_regressions']);clips.extend(checks['clipping_count_increases'])
        row = dict(case=name, baseline=old, candidate=new, checks=checks, latency_readbacks=lat,
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), all_candidate_audio_discarded=True)
        rows[name] = row;dump(folder / 'cases' / (name+'.json'), row)
        del x, ref, y
    means = C.means(rows, plan['reserved_panel']) if len(rows) == len(plan['reserved_panel']) else None
    target = C.means(rows, plan['reserved_target_cases']) if set(plan['reserved_target_cases']) <= set(rows) else None
    target_pass = bool(target and target['candidate']['absolute_rms'] <= .99*target['baseline']['absolute_rms']
        and target['candidate']['relative_rms'] <= .99*target['baseline']['relative_rms']+1e-10
        and target['candidate']['peak_error'] <= target['baseline']['peak_error']+1e-8)
    result = dict(complete=True, verdict='REJECT_ENGINEERING_VETO', development_eligible=False,
        full248_evaluated=False, coverage=dict(full=len(rows),
            original_named=sum(sum(r['kind'] != 'supplemental_alias' for r in z['candidate']['records'])-1 for z in rows.values()),
            supplemental_prefix_aliases=sum(sum(r['kind'] == 'supplemental_alias' for r in z['candidate']['records']) for z in rows.values())),
        target_means=target, panel_means=means, primary_target_pass=target_pass,
        panel_regression_gates_pass=bool(means and C.means_pass(means) and not(strict or material or clips or invalid)),
        strict_losses=strict, material_regressions=material, clipping_count_increases=clips,
        invalid_cases=invalid, candidate_audio_arrays_saved=0)
    dump(folder / 'RESULT.json', result)
    return result, folder


def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    baseline = read(ROOT / 'BASELINE.json')
    H = C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w025_host')
    trained, best = training(plan, baseline, H)
    candidate, lib, engineering, probe = prepare_candidate(best)
    pins = {str(p): sha(p) for p in [R / 'PLAN-FREEZE.json', R / 'TRAINING-RESULT.json',
        R / 'candidate.patch', lib, probe, candidate / 'selected_alpha.hpp']}
    for p in (candidate / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    for e in engineering:
        pins[e['binary']] = e['binary_sha256']
    dump(R / 'CANDIDATE-FREEZE.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        selected_trial=best['trial'], selected_alpha=best['alpha'], engineering=engineering,
        pins=pins, exact_selected_trial_source_and_library=True,
        reserved_render_count_so_far=0, no_after_failure_fallback=True))
    eng=[];env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';env['PYTHONDONTWRITEBYTECODE']='1'
    for e in engineering:
        p = subprocess.run([e['binary']], capture_output=True, text=True, env=env, timeout=180)
        (candidate / (e['name']+'.stdout')).write_text(p.stdout)
        (candidate / (e['name']+'.stderr')).write_text(p.stderr)
        detail = json.loads(p.stdout) if e['name'].startswith('contract') and p.stdout.strip() else None
        eng.append(dict(name=e['name'], returncode=p.returncode, passed=p.returncode == 0, detail=detail))
        print('ENGINEERING', e['name'], p.returncode, flush=True)
    dp = decimal_probe(probe, best['alpha'])
    dump(R / 'DECIMAL-COEFFICIENT-RESULT.json', dp)
    engineering_pass = all(e['passed'] for e in eng) and dp['passed']
    dump(R / 'ENGINEERING-RESULT.json', dict(complete=True, all_pass=engineering_pass, runs=eng,
        decimal=dp, static_domain_proof=plan['engineering']['static_domain'],
        only_attack_and_release_preparation_expressions_changed=True, interpolation_source_unchanged=True))
    if engineering_pass:
        score_plan = dict(out=str(R / 'reserved-validation'), library=str(lib),
            panel=plan['reserved_panel'], target_cases=plan['reserved_target_cases'], target=plan['prospective_target'],
            pins={str(R / 'CANDIDATE-FREEZE.json'): sha(R / 'CANDIDATE-FREEZE.json')})
        dump(R / 'SCORER-PLAN.json', score_plan)
        with (R / 'validation.stdout').open('x') as out, (R / 'validation.stderr').open('x') as err:
            p = subprocess.run([sys.executable, str(ROOT / 'SCORER.py'), '--plan', str(R / 'SCORER-PLAN.json')],
                               stdout=out, stderr=err, timeout=900)
        assert p.returncode == 0, 'Shared scorer setup/execution failure'
        folder = R / 'reserved-validation'
        result = read(folder / 'RESULT.json')
    else:
        result, folder = diagnostic_panel(plan, baseline, H, lib)
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    for p, h in pins.items():
        assert sha(p) == h, p
    dump(R / 'MEASURED-RESULT.json', dict(complete=True, worker='W025', experiment_count=1,
        selected_alpha=best['alpha'], selected_trial=best['trial'], training=trained,
        engineering_all_pass=engineering_pass, validation=result, validation_folder=str(folder),
        production_edits=0, native_wrapper_edits=0, new_reference_queries=0, device_actions=0, git_actions=0,
        candidate_audio_arrays_saved=0, new_data_seen_mechanism=True,
        root_fresh_native_acceptance_not_performed=True))
    print('W025_COMPLETE', best['alpha'], result['verdict'], flush=True)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as e:
        p = R / 'EXECUTION-ERROR.json'
        if not p.exists():
            dump(p, dict(error=repr(e), traceback=traceback.format_exc()))
        raise
