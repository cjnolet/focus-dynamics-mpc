from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, os, shutil, struct, subprocess, traceback
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
COMPILER = ['clang++','-std=c++17','-isysroot','SDKROOT',
            '-isystem','SDKROOT/usr/include/c++/v1']
TIME = 'timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'
RELEASE = 'releaseTable[b][k]=float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(timeFactor[b]))));'


def literal(value):
    text = format(value, '.17g')
    return text if '.' in text or 'e' in text else text+'.'


def bits(value):
    return struct.unpack('Q',struct.pack('d',value))[0]


def halton(index, base):
    value, denominator = 0., 1.
    while index:
        denominator *= base
        index, digit = divmod(index, base)
        value += digit/denominator
    return value


def model_source(original, beta, gamma):
    assert original.count(TIME) == original.count(RELEASE) == 1
    text = original
    if beta != .5:
        text = text.replace(TIME, 'timeFactor[b]=std::min(std::sqrt(500.f/frequency[0]),std::max(1.f,float(std::pow(500.f/frequency[b],'+literal(beta)+'))));')
    if gamma != 1.:
        text = text.replace(RELEASE, RELEASE.replace('double(timeFactor[b])', 'double(timeFactor[b])*'+literal(gamma)))
    return text


def write_params(folder, beta, gamma):
    (folder/'selected_params.hpp').write_text('constexpr double selectedBeta='+literal(beta)+';\nconstexpr double selectedGamma='+literal(gamma)+';\n')


def check_pins(pins):
    for path, digest in pins.items():
        assert sha(path) == digest, path


def compile_program(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, (str(prefix), p.stderr)


def build_trial(position, baseline):
    index, beta, gamma = position['trial'], position['beta'], position['gamma']
    folder = R/'trials'/f'T{index:02d}'
    folder.mkdir(parents=True)
    shutil.copytree(R/'prototype/include', folder/'include')
    header = folder/'include/focus/dynamics.hpp'
    header.write_text(model_source(header.read_text(), beta, gamma))
    lib = folder/'libtrial.dylib'
    argv = None
    if beta == .5 and gamma == 1.:
        shutil.copy2(baseline['library'], lib)
        assert sha(lib) == baseline['library_sha256']
        assert header.read_bytes() == (R/'prototype/include/focus/dynamics.hpp').read_bytes()
    else:
        argv = COMPILER+['-O3','-dynamiclib','-I'+str(folder/'include'),str(C.SOURCE/'tools/core_stream.cpp'),'-o',str(lib)]
        compile_program(argv, folder/'library')
    source = dict(position, beta_bits=bits(beta), gamma_bits=bits(gamma),
                  header_sha256=sha(header), library_sha256=sha(lib), compiler_argv=argv,
                  exact_baseline_source_library=(beta == .5 and gamma == 1.))
    dump(folder/'SOURCE.json', source)
    return folder, lib


def score_case(c):
    if c['reference_format'] == 'raw_float32':
        return dict(c, windows=[dict(kind='named', label=k, bounds=v, quantity='stereo') for k,v in c['windows'].items()])
    return c


def training(plan, baseline, H):
    trace = []
    for position in plan['design']:
        assert shutil.disk_usage(R).free >= 4*1024**3
        folder, lib = build_trial(position, baseline)
        rows, losses = {}, []
        strict, material, clips, invalid = [], [], [], []
        for c in plan['training_cases']:
            assert sha(c['input']) == c['input_sha256']
            key = 'reference_raw' if c['reference_format'] == 'raw_float32' else 'reference'
            assert sha(c[key]) == c[key+'_sha256']
            x = np.load(c['input'], allow_pickle=False)
            ref = np.fromfile(c[key], dtype=np.float32).reshape(c['frames'],2) if key == 'reference_raw' else np.load(c[key], allow_pickle=False)
            y, lat = C.render(H.Core, lib, c, x)
            finite = bool(np.isfinite(y).all())
            reference_energy = float(np.sum(ref.astype(float)**2))
            assert reference_energy > 0.
            ee = float(np.sum((y.astype(float)-ref.astype(float))**2)) if finite else None
            loss = ee/reference_energy if finite else None
            losses.append(loss)
            if not finite:
                invalid.append(dict(case=c['name'], nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))))
                rows[c['name']] = dict(case=c['name'], finite=False, relative_mean_squared_error=None)
            else:
                old = c['original_baseline_score']
                new = C.score(y, ref, score_case(c))
                checks = C.compare(old, new, c['name'])
                strict += checks['strict_losses']
                material += checks['material_regressions']
                clips += checks['clipping_count_increases']
                exact = new == old if position['trial'] == 0 else None
                if position['trial'] == 0:
                    assert exact, c['name']
                rows[c['name']] = dict(case=c['name'], finite=True, baseline=old, candidate=new,
                    relative_mean_squared_error=loss, mean_squared_error=ee/ref.size,
                    error_energy=ee, reference_energy=reference_energy,
                    checks=checks, exact_original_baseline_scalar_score=exact,
                    output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), latency_readbacks=lat,
                    all_candidate_audio_discarded=True)
            del x, ref, y
        finite = all(v is not None for v in losses)
        objective = math.fsum(losses)/len(losses) if finite else None
        names = [c['name'] for c in plan['training_cases']]
        means = C.means(rows, names) if finite else None
        mean_failures = [] if not finite else [dict(metric=k, baseline=means['baseline'][k], candidate=means['candidate'][k], tolerance=t)
            for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]
            if means['candidate'][k] > means['baseline'][k]+t]
        feasible = bool(finite and not (strict or material or clips or mean_failures))
        canonical_names = [n for n in names if n in {c['name'] for c in baseline['cases']}]
        record = dict(position, beta_bits=bits(position['beta']), gamma_bits=bits(position['gamma']),
            objective=objective, finite=finite, feasible=feasible,
            infeasible_reasons=dict(invalid_cases=invalid, strict_losses=strict, material_regressions=material,
                                    clipping_count_increases=clips, mean_protection_failures=mean_failures),
            primary_means=means, canonical3_training_means_diagnostic=C.means(rows, canonical_names) if finite else None,
            source=str(folder), library=str(lib), library_sha256=sha(lib), cases=rows)
        trace.append(record)
        dump(folder/'TRAINING.json', record)
        print('TRAIN',position['trial'],format(position['beta'],'.17g'),format(position['gamma'],'.17g'),
              objective,'feasible',feasible,'strict',len(strict),'material',len(material),'clips',len(clips),'means',len(mean_failures),flush=True)
    assert len(trace) == 33 and trace[0]['feasible']
    eligible = [r for r in trace if r['feasible']]
    best = min(eligible, key=lambda r:(r['objective'],r['trial']))
    summary = dict(complete=True, evaluations=len(trace), training_case_count=5,
        feasible_trials=[r['trial'] for r in eligible], infeasible_trials=[r['trial'] for r in trace if not r['feasible']],
        selected_trial=best['trial'], selected_beta=best['beta'], selected_gamma=best['gamma'],
        selected_objective=best['objective'], baseline_objective=trace[0]['objective'],
        baseline_winner=best['trial'] == 0,
        objective_improvement_fraction=1.-best['objective']/trace[0]['objective'],
        training_trace=trace, reserved_output_renders=0, candidate_audio_arrays_saved=0)
    dump(R/'TRAINING-RESULT.json', summary)
    return summary, best


def candidate(best):
    out = R/'candidate'
    out.mkdir()
    shutil.copytree(Path(best['source'])/'include', out/'include')
    lib = out/'libcandidate.dylib'
    shutil.copy2(best['library'], lib)
    assert sha(lib) == best['library_sha256']
    original = (R/'prototype/include/focus/dynamics.hpp').read_text()
    new = (out/'include/focus/dynamics.hpp').read_text()
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    write_params(out, best['beta'], best['gamma'])
    binary = out/'minimal'
    compile_program(COMPILER+['-O3','-I'+str(out/'include'),'-I'+str(out),str(R/'minimal.cpp'),'-o',str(binary)],out/'minimal')
    pins = {str(p):sha(p) for p in [R/'PLAN-FREEZE.json',R/'TRAINING-RESULT.json',R/'candidate.patch',lib,binary,out/'selected_params.hpp']}
    pins.update({str(p):sha(p) for p in (out/'include').rglob('*') if p.is_file()})
    dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        selected_trial=best['trial'],selected_beta=best['beta'],selected_gamma=best['gamma'],
        beta_bits=best['beta_bits'],gamma_bits=best['gamma_bits'],pins=pins,
        reserved_render_count_so_far=0,exact_selected_trial_source_library=True,no_after_failure_fallback=True))
    p = subprocess.run([str(binary)],capture_output=True,text=True,timeout=120)
    (out/'minimal.stdout').write_text(p.stdout)
    (out/'minimal.stderr').write_text(p.stderr)
    checks = json.loads(p.stdout)
    assert p.returncode == 0 and checks['all_pass']
    dump(R/'MINIMAL-ENGINEERING-RESULT.json',dict(complete=True,passed=True,checks=checks))
    return lib


def reserved_panel(plan, baseline, H, lib):
    folder = R/'reserved-validation'
    folder.mkdir();(folder/'cases').mkdir()
    cases = {c['name']:c for c in baseline['cases']}
    rows = {};strict=[];material=[];clips=[];invalid=[];positive=[]
    for name in plan['reserved_panel']:
        assert shutil.disk_usage(R).free >= 4*1024**3
        c = cases[name]
        for k in ['input','reference']:
            assert sha(c[k]) == c[k+'_sha256']
        x = np.load(c['input'],allow_pickle=False);ref = np.load(c['reference'],allow_pickle=False)
        y,lat = C.render(H.Core,lib,c,x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name,nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))))
            break
        old,new = c['baseline'],C.score(y,ref,c)
        checks = C.compare(old,new,name)
        strict += checks['strict_losses'];material += checks['material_regressions'];clips += checks['clipping_count_increases']
        for ix,(a,z) in enumerate(zip(old['records'],new['records'])):
            deltas = {k:z[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error']}
            if any(v>0 for v in deltas.values()):
                positive.append(dict(case=name,record=ix,window={k:a.get(k) for k in ['kind','label','bounds','quantity']},deltas=deltas))
        row = dict(case=name,group=c['group'],rate=c['rate'],baseline=old,candidate=new,checks=checks,
                   latency_readbacks=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[name] = row;dump(folder/'cases'/(name+'.json'),row)
        del x,ref,y
        print('RESERVED',len(rows),name,flush=True)
    pm = C.means(rows,plan['reserved_panel']) if len(rows) == len(plan['reserved_panel']) else None
    tm = C.means(rows,plan['reserved_target_cases']) if set(plan['reserved_target_cases']) <= set(rows) else None
    target = bool(tm and tm['candidate']['absolute_rms'] <= .99*tm['baseline']['absolute_rms']
                  and tm['candidate']['relative_rms'] <= .99*tm['baseline']['relative_rms']+1e-10
                  and tm['candidate']['peak_error'] <= tm['baseline']['peak_error']+1e-8)
    regression = bool(pm and C.means_pass(pm) and not(strict or material or clips or invalid))
    result = dict(complete=True, verdict='PANEL_QUALIFIES_REQUIRES_ENGINEERING_AND248' if target and regression else ('REJECT_NONFINITE' if invalid else 'REJECT_PROSPECTIVE_TEST'),
        development_eligible=False, full248_evaluated=False,
        coverage=dict(full=len(rows),original_named=sum(sum(r['kind']!='supplemental_alias' for r in row['candidate']['records'])-1 for row in rows.values()),
                      supplemental_prefix_aliases=sum(sum(r['kind']=='supplemental_alias' for r in row['candidate']['records']) for row in rows.values())),
        target_means=tm,panel_means=pm,primary_target_pass=target,panel_regression_gates_pass=regression,
        strict_losses=strict,material_regressions=material,clipping_count_increases=clips,invalid_cases=invalid,
        positive_delta_records=positive,positive_delta_record_count=len(positive),
        cases={n:dict(path=str(folder/'cases'/(n+'.json')),sha256=sha(folder/'cases'/(n+'.json'))) for n in rows},
        candidate_audio_arrays_saved=0)
    dump(folder/'RESULT.json',result)
    return result


def advanced_engineering():
    runs=[];out=R/'candidate';env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
    for label,cpp in [('contract',R/'engineering.cpp'),('live-dynamics',C.SOURCE/'tests/live_dynamics.cpp'),
                      ('live-controls',C.SOURCE/'tests/live_controls_observed.cpp'),('live-stability',C.SOURCE/'tests/live_stability.cpp')]:
        for sanitized in [False,True]:
            name=label+('-sanitized' if sanitized else '');binary=out/name
            options=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
            compile_program(COMPILER+options+['-I'+str(out/'include'),'-I'+str(out),str(cpp),'-o',str(binary)],out/name)
            p=subprocess.run([str(binary)],capture_output=True,text=True,env=env,timeout=180)
            (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr)
            runs.append(dict(name=name,passed=p.returncode==0,returncode=p.returncode,binary_sha256=sha(binary),
                             detail=json.loads(p.stdout) if label=='contract' and p.stdout.strip() else None))
    result=dict(complete=True,all_pass=all(r['passed'] for r in runs),runs=runs)
    dump(R/'ENGINEERING-RESULT.json',result)
    return result['all_pass']


def main():
    plan=read(R/'PLAN-FREEZE.json');check_pins(plan['pins'])
    baseline=read(ROOT/'BASELINE.json')
    H=C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w041_host')
    trained,best=training(plan,baseline,H)
    lib=candidate(best)
    validation=reserved_panel(plan,baseline,H,lib)
    useful=best['trial']!=0 and best['objective']<trained['baseline_objective']
    qualifies=bool(useful and validation['primary_target_pass'] and validation['panel_regression_gates_pass'])
    engineering=None;full=None
    if qualifies:
        engineering=advanced_engineering()
        if engineering:
            score_plan=dict(out=str(R/'full-validation'),library=str(lib),panel=plan['reserved_panel'],
                target_cases=plan['reserved_target_cases'],target=plan['prospective_target'],
                pins={str(R/'CANDIDATE-FREEZE.json'):sha(R/'CANDIDATE-FREEZE.json'),str(R/'ENGINEERING-RESULT.json'):sha(R/'ENGINEERING-RESULT.json')})
            dump(R/'SCORER-PLAN.json',score_plan)
            with (R/'full-validation.stdout').open('x') as out,(R/'full-validation.stderr').open('x') as err:
                p=subprocess.run([sys.executable,str(ROOT/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],stdout=out,stderr=err,timeout=1200)
            assert p.returncode==0,'Sharedscorer executionfailed'
            full=read(R/'full-validation/RESULT.json')
    eligible=bool(full and full['development_eligible'])
    verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else ('NO_USEFUL_IMPROVEMENT_BASELINE_WINNER' if trained['baseline_winner'] else ('REJECT_NONFINITE' if validation['invalid_cases'] else 'REJECT_PROSPECTIVE_TEST'))
    check_pins(plan['pins']);check_pins(read(R/'CANDIDATE-FREEZE.json')['pins'])
    result=dict(complete=True,worker='W041',experiment_count=1,verdict=verdict,scientific_failure=not eligible,
        setup_failure=False,partial_coverage=not bool(full),development_eligible=eligible,true_acceptance=False,
        baseline_commit=baseline['main_commit'],selected_trial=best['trial'],selected_beta=best['beta'],selected_gamma=best['gamma'],
        training=dict(path=str(R/'TRAINING-RESULT.json'),sha256=sha(R/'TRAINING-RESULT.json'),
                      feasible_trials=trained['feasible_trials'],infeasible_trials=trained['infeasible_trials'],
                      baseline_objective=trained['baseline_objective'],selected_objective=trained['selected_objective'],
                      objective_improvement_fraction=trained['objective_improvement_fraction'],baseline_winner=trained['baseline_winner']),
        validation=validation,full_validation=full,minimal_engineering_pass=True,advanced_engineering_evaluated=qualifies,
        advanced_engineering_pass=engineering,full248_evaluated=bool(full),
        coverage=dict(training_trial_streams=33*5,training_unique_streams=5,reserved_unique_streams=validation['coverage']['full']),
        production_edits=0,native_wrapper_edits=0,new_reference_queries=0,device_actions=0,git_actions=0,
        candidate_audio_arrays_saved=0,root_fresh_native_acceptance_not_performed=True,limits=plan['limits'])
    dump(R/'MEASURED-RESULT.json',result)
    print('W041_COMPLETE',best['trial'],best['beta'],best['gamma'],verdict,flush=True)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json',dict(error=repr(error),traceback=traceback.format_exc()))
        raise
