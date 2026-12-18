from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, os, shutil, subprocess, traceback
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C

SOURCE = C.SOURCE
sha, read, dump = C.sha, C.read, C.dump
COMPILER = ['clang++', '-std=c++17', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1']

def build_trial(index, exponent):
    folder = R / 'trials' / f'T{index:02d}'
    folder.mkdir(parents=True)
    shutil.copytree(R / 'prototype/include', folder / 'include')
    header = folder / 'include/focus/dynamics.hpp'
    text = header.read_text()
    if exponent != 8.:
        needle = 'const double minimumGain=four*four;'
        assert text.count(needle) == 1
        text = text.replace(needle, 'const double minimumGain=std::pow(thresholdAmplitude,' + format(exponent, '.17g') + ');')
    header.write_text(text)
    lib = folder / 'libtrial.dylib'
    if exponent == 8.:
        shutil.copy2(R / 'libprototype.dylib', lib)
        argv = None
    else:
        argv = COMPILER + ['-O3', '-dynamiclib', '-I' + str(folder / 'include'),
                           str(SOURCE / 'tools/core_stream.cpp'), '-o', str(lib)]
        p = subprocess.run(argv, capture_output=True, text=True)
        (folder / 'compile.stdout').write_text(p.stdout)
        (folder / 'compile.stderr').write_text(p.stderr)
        assert p.returncode == 0, (index, p.stderr)
    dump(folder / 'SOURCE.json', dict(exponent=exponent, header_sha256=sha(header),
          library_sha256=sha(lib), compiler_argv=argv, p8_reuses_exact_unmodified_core=exponent == 8.))
    return folder, lib

def training(plan, baseline, host):
    cases = {c['name']: c for c in baseline['cases']}
    trace = []
    def evaluate(exponent):
        index = len(trace)
        assert index < 24
        folder, lib = build_trial(index, float(exponent))
        rows, losses = [], []
        for name in plan['training_cases']:
            c = cases[name]
            x = np.load(c['input'], allow_pickle=False)
            ref = np.load(c['reference'], allow_pickle=False)
            y, lat = C.render(host.Core, lib, c, x)
            finite = bool(np.isfinite(y).all())
            loss = float(np.mean((y.astype(float) - ref.astype(float))**2)) if finite else None
            exact_baseline = None
            if exponent == 8.:
                cached = np.load(c['baseline_output'], allow_pickle=False)
                exact_baseline = bool(np.array_equal(y.view(np.uint32), cached.view(np.uint32)))
                assert exact_baseline, name
            rows.append(dict(case=name, finite=finite, mean_squared_error=loss,
                             exact_p8_baseline=exact_baseline,
                             output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), latency=lat))
            losses.append(loss)
            del x, ref, y
        valid = all(v is not None for v in losses)
        loss = math.fsum(losses) / len(losses) if valid else None
        record = dict(trial=index, exponent=float(exponent), objective=loss, finite=valid,
                      source=str(folder), library=str(lib), library_sha256=sha(lib), cases=rows)
        trace.append(record)
        dump(folder / 'TRAINING.json', record)
        print('TRAIN', index, format(exponent, '.17g'), loss, flush=True)
        return float('inf') if loss is None else loss
    evaluate(8.)
    evaluate(1.)
    evaluate(16.)
    a, b = 1., 16.
    phi = (math.sqrt(5.) - 1.) / 2.
    c, d = b - phi * (b-a), a + phi * (b-a)
    fc, fd = evaluate(c), evaluate(d)
    for _ in range(19):
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - phi * (b-a)
            fc = evaluate(c)
        else:
            a, c, fc = c, d, fd
            d = a + phi * (b-a)
            fd = evaluate(d)
    assert len(trace) == 24
    valid = [r for r in trace if r['finite']]
    best = min(valid, key=lambda r: (r['objective'], abs(r['exponent']-8.)))
    if best['objective'] >= trace[0]['objective'] * (1.-1e-12):
        best = trace[0]
    spread = (max(r['objective'] for r in valid) - min(r['objective'] for r in valid)) / max(trace[0]['objective'], 1e-30)
    result = dict(complete=True, evaluations=24, training_trace=trace, selected_trial=best['trial'],
                  selected_exponent=best['exponent'], baseline_objective=trace[0]['objective'],
                  selected_objective=best['objective'], loss_range_fraction=spread,
                  weak_identifiability=spread < 1e-5,
                  no_reserved_data_used=True, candidate_audio_arrays_saved=0)
    dump(R / 'TRAINING-RESULT.json', result)
    return result, best

def prepare_candidate(best):
    candidate = R / 'candidate'
    candidate.mkdir()
    shutil.copytree(Path(best['source']) / 'include', candidate / 'include')
    lib = candidate / 'libcandidate.dylib'
    shutil.copy2(best['library'], lib)
    assert sha(lib) == best['library_sha256']
    original = (SOURCE / 'include/focus/dynamics.hpp').read_text()
    current = (candidate / 'include/focus/dynamics.hpp').read_text()
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), current.splitlines(True),
                fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    engineering = []
    tests = [('contract', R / 'engineering.cpp'),
             ('live-dynamics', SOURCE / 'tests/live_dynamics.cpp'),
             ('live-controls', SOURCE / 'tests/live_controls_observed.cpp'),
             ('live-stability', SOURCE / 'tests/live_stability.cpp')]
    for label, cpp in tests:
        for sanitized in [False, True]:
            name = label + ('-sanitized' if sanitized else '')
            binary = candidate / name
            options = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else ['-O3']
            argv = COMPILER + options + ['-I' + str(candidate / 'include'), str(cpp), '-o', str(binary)]
            p = subprocess.run(argv, capture_output=True, text=True)
            (candidate / (name + '-compile.stdout')).write_text(p.stdout)
            (candidate / (name + '-compile.stderr')).write_text(p.stderr)
            assert p.returncode == 0, (name, p.stderr)
            engineering.append(dict(name=name, binary=str(binary), binary_sha256=sha(binary),
                                    source=str(cpp), source_sha256=sha(cpp), argv=argv))
    return candidate, lib, engineering

def fallback_panel(plan, baseline, host, lib):
    cases = {c['name']: c for c in baseline['cases']}
    folder = R / 'engineering-veto-panel';folder.mkdir();(folder / 'cases').mkdir()
    rows = {};strict=[];material=[];clips=[];invalid=[]
    for name in plan['reserved_panel']:
        c=cases[name]
        x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        y,lat=C.render(host.Core,lib,c,x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name,nonfinite_samples=int(np.count_nonzero(~np.isfinite(y)))));break
        new=C.score(y,ref,c);old=c['baseline'];checks=C.compare(old,new,name)
        strict.extend(checks['strict_losses']);material.extend(checks['material_regressions']);clips.extend(checks['clipping_count_increases'])
        row=dict(case=name,baseline=old,candidate=new,checks=checks,latency=lat,
                 output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),candidate_audio_discarded=True)
        rows[name]=row;dump(folder/'cases'/(name+'.json'),row)
        del x,ref,y
    target=C.means(rows,plan['reserved_target_cases']) if set(plan['reserved_target_cases'])<=set(rows) else None
    target_pass=bool(target and target['candidate']['absolute_rms']<=.99*target['baseline']['absolute_rms'] and
                     target['candidate']['relative_rms']<=.99*target['baseline']['relative_rms']+1e-10 and
                     target['candidate']['peak_error']<=target['baseline']['peak_error']+1e-8)
    result=dict(complete=True,verdict='REJECT_ENGINEERING_VETO',development_eligible=False,
                full248_evaluated=False,coverage=dict(full=len(rows),original_named=sum(len(r['candidate']['records'])-1 for r in rows.values())),
                target_means=target,primary_target_pass=target_pass,
                strict_losses=strict,material_regressions=material,clipping_count_increases=clips,
                invalid_cases=invalid,candidate_audio_arrays_saved=0)
    dump(folder/'RESULT.json',result)
    return result

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    baseline=read(ROOT/'BASELINE.json')
    H=C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w006_host')
    trained,best=training(plan,baseline,H)
    candidate,lib,engineering=prepare_candidate(best)
    pins={str(p):sha(p) for p in [R/'PLAN-FREEZE.json',R/'TRAINING-RESULT.json',R/'candidate.patch',lib]}
    for p in (candidate/'include').rglob('*'):
        if p.is_file():pins[str(p)]=sha(p)
    for e in engineering:pins[e['binary']]=e['binary_sha256']
    dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         selected_trial=best['trial'],selected_exponent=best['exponent'],engineering=engineering,pins=pins,
         exact_selected_trial_source_and_library=True,reserved_render_count_so_far=0,no_after_failure_fallback=True))
    eng=[];env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';env['PYTHONDONTWRITEBYTECODE']='1'
    for e in engineering:
        p=subprocess.run([e['binary']],capture_output=True,text=True,env=env,timeout=120)
        (candidate/(e['name']+'.stdout')).write_text(p.stdout)
        (candidate/(e['name']+'.stderr')).write_text(p.stderr)
        eng.append(dict(name=e['name'],returncode=p.returncode,passed=p.returncode==0))
    engineering_pass=all(e['passed'] for e in eng)
    dump(R/'ENGINEERING-RESULT.json',dict(complete=True,all_pass=engineering_pass,runs=eng,
         static_floor_bounds='Analytic: A∈[0,1],p∈[1,16] implies0<=A^p<=1; Threshold0 A1 givesfloor1 exactly. No new state/FIFO.',
         raw_reports_retained=True))
    if engineering_pass:
        score_plan=dict(out=str(R/'reserved-validation'),library=str(lib),panel=plan['reserved_panel'],
                        target_cases=plan['reserved_target_cases'],target=plan['prospective_target'],
                        pins={str(R/'CANDIDATE-FREEZE.json'):sha(R/'CANDIDATE-FREEZE.json')})
        dump(R/'SCORER-PLAN.json',score_plan)
        with (R/'validation.stdout').open('x') as out,(R/'validation.stderr').open('x') as err:
            p=subprocess.run([sys.executable,str(ROOT/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],stdout=out,stderr=err,timeout=300)
        assert p.returncode==0,'Reserved shared scorer execution failure'
        result=read(R/'reserved-validation/RESULT.json')
    else:
        result=fallback_panel(plan,baseline,H,lib)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    for p,h in pins.items():assert sha(p)==h,p
    dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W006',experiment_count=1,
         selected_exponent=best['exponent'],selected_trial=best['trial'],training=trained,
         engineering_all_pass=engineering_pass,validation=result,
         production_edits=0,new_reference_queries=0,device_actions=0,candidate_audio_arrays_saved=0,
         root_fresh_native_acceptance_not_performed=True))
    print('W006_COMPLETE',best['exponent'],result['verdict'],flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:main()
    except BaseException as e:
        p=R/'EXECUTION-ERROR.json'
        if not p.exists():dump(p,dict(error=repr(e),traceback=traceback.format_exc()))
        raise
