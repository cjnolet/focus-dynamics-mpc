from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, os, shutil, subprocess, traceback
import numpy as np
R=Path(__file__).resolve().parent
ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump
ORIGINAL='timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'
COMPILER=['clang++','-std=c++17','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1']

def compile_program(argv,prefix):
    p=subprocess.run(argv,capture_output=True,text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode==0,(str(prefix),p.stderr)

def pivot_value(coordinate, exact=None):
    requested = float(2.**coordinate) if exact is None else float(exact)
    pivot = float(np.float32(requested))
    return requested, pivot, pivot.hex()+'f', int(np.asarray(pivot,dtype=np.float32).view(np.uint32))

def build_trial(index,coordinate,baseline,exact=None):
    requested,pivot,literal,bits=pivot_value(coordinate,exact)
    folder=R/'trials'/f'T{index:02d}';folder.mkdir(parents=True)
    shutil.copytree(R/'prototype/include',folder/'include')
    header=folder/'include/focus/dynamics.hpp';text=header.read_text();assert text.count(ORIGINAL)==1
    if pivot!=500.:
        text=text.replace(ORIGINAL,'timeFactor[b]=std::max(1.f,std::sqrt('+literal+'/frequency[b]));')
        header.write_text(text)
    lib=folder/'libtrial.dylib';argv=None
    if pivot==500.:
        shutil.copy2(baseline['library'],lib);assert sha(lib)==baseline['library_sha256']
    else:
        argv=COMPILER+['-O3','-dynamiclib','-I'+str(folder/'include'),str(C.SOURCE/'tools/core_stream.cpp'),'-o',str(lib)]
        compile_program(argv,folder/'library')
    dump(folder/'SOURCE.json',dict(log2_coordinate=coordinate,requested_pivot_hz=requested,pivot_hz=pivot,pivot_binary32_bits=bits,cpp_literal=literal,header_sha256=sha(header),library_sha256=sha(lib),compiler_argv=argv,baseline_500_exact_original_source_and_library=pivot==500.))
    return folder,lib,dict(log2_coordinate=coordinate,requested_pivot_hz=requested,pivot_hz=pivot,pivot_binary32_bits=bits,cpp_literal=literal)

def training(plan,baseline,H):
    trace=[]
    def evaluate(coordinate,exact=None):
        index=len(trace);assert index<16 and shutil.disk_usage(R).free>=4*1024**3
        folder,lib,value=build_trial(index,float(coordinate),baseline,exact);rows=[];losses=[]
        for c in plan['training_cases']:
            assert sha(c['input'])==c['input_sha256']
            key='reference_raw' if c['reference_format']=='raw_float32' else 'reference'
            assert sha(c[key])==c[key+'_sha256']
            x=np.load(c['input'],allow_pickle=False)
            ref=np.fromfile(c[key],dtype=np.float32).reshape(c['frames'],2) if key=='reference_raw' else np.load(c[key],allow_pickle=False)
            y,lat=C.render(H.Core,lib,c,x);finite=bool(np.isfinite(y).all())
            ee=float(np.sum((y.astype(float)-ref.astype(float))**2)) if finite else None
            re=float(np.sum(ref.astype(float)**2));assert re>0
            loss=ee/re if finite else None;original_exact=None
            if value['pivot_hz']==500.:
                score_case=dict(c,windows=[dict(kind='named',label=k,bounds=v,quantity='stereo') for k,v in c['windows'].items()]) if c['reference_format']=='raw_float32' else c
                original_exact=C.score(y,ref,score_case)==c['original_baseline_score'];assert original_exact,c['name']
            rows.append(dict(case=c['name'],finite=finite,relative_mean_squared_error=loss,mean_squared_error=ee/ref.size if finite else None,error_energy=ee,reference_energy=re,exact_original_baseline_scalar_score=original_exact,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),latency=lat))
            losses.append(loss);del x,ref,y
        valid=all(v is not None for v in losses);objective=math.fsum(losses)/len(losses) if valid else None
        record=dict(trial=index,**value,objective=objective,finite=valid,source=str(folder),library=str(lib),library_sha256=sha(lib),cases=rows)
        trace.append(record);dump(folder/'TRAINING.json',record)
        print('TRAIN',index,value['pivot_hz'],objective,flush=True)
        return objective if objective is not None else float('inf')
    evaluate(math.log2(500.),500.);evaluate(math.log2(125.),125.);evaluate(math.log2(4000.),4000.)
    a,b=math.log2(125.),math.log2(4000.);phi=(math.sqrt(5.)-1.)/2.;c,d=b-phi*(b-a),a+phi*(b-a)
    fc,fd=evaluate(c),evaluate(d)
    for _ in range(11):
        if fc<=fd:b,d,fd=d,c,fc;c=b-phi*(b-a);fc=evaluate(c)
        else:a,c,fc=c,d,fd;d=a+phi*(b-a);fd=evaluate(d)
    assert len(trace)==16
    valid=[r for r in trace if r['finite']];assert valid
    best=min(valid,key=lambda r:(r['objective'],r['trial']))
    spread=(max(r['objective'] for r in valid)-min(r['objective'] for r in valid))/max(trace[0]['objective'],1e-30)
    result=dict(complete=True,evaluations=16,training_trace=trace,selected_trial=best['trial'],selected_pivot_hz=best['pivot_hz'],selected_log2_coordinate=best['log2_coordinate'],selected_pivot_binary32_bits=best['pivot_binary32_bits'],selected_cpp_literal=best['cpp_literal'],baseline_objective=trace[0]['objective'],selected_objective=best['objective'],loss_range_fraction=spread,weak_identifiability=spread<1e-5,reserved_output_renders=0,candidate_audio_arrays_saved=0)
    dump(R/'TRAINING-RESULT.json',result);return result,best

def candidate(best):
    out=R/'candidate';out.mkdir();shutil.copytree(Path(best['source'])/'include',out/'include')
    lib=out/'libcandidate.dylib';shutil.copy2(best['library'],lib);assert sha(lib)==best['library_sha256']
    original=(C.SOURCE/'include/focus/dynamics.hpp').read_text();new=(out/'include/focus/dynamics.hpp').read_text()
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    (out/'selected_pivot.hpp').write_text('constexpr float selectedPivot='+best['cpp_literal']+';\n')
    binary=out/'minimal';compile_program(COMPILER+['-O3','-I'+str(out/'include'),'-I'+str(out),str(R/'minimal.cpp'),'-o',str(binary)],out/'minimal')
    pins={str(p):sha(p) for p in [R/'PLAN-FREEZE.json',R/'TRAINING-RESULT.json',R/'candidate.patch',lib,binary,out/'selected_pivot.hpp']}
    for p in (out/'include').rglob('*'):
        if p.is_file():pins[str(p)]=sha(p)
    dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),selected_trial=best['trial'],selected_pivot_hz=best['pivot_hz'],selected_pivot_binary32_bits=best['pivot_binary32_bits'],selected_cpp_literal=best['cpp_literal'],pins=pins,reserved_render_count_so_far=0,exact_selected_trial_source_and_library=True,no_after_failure_fallback=True))
    p=subprocess.run([str(binary)],capture_output=True,text=True,timeout=120)
    (out/'minimal.stdout').write_text(p.stdout);(out/'minimal.stderr').write_text(p.stderr)
    minimal=json.loads(p.stdout);assert p.returncode==0 and minimal['all_pass']
    dump(R/'MINIMAL-ENGINEERING-RESULT.json',dict(complete=True,passed=True,checks=minimal,static_domain=read(R/'PLAN-FREEZE.json')['model']['static_domain'],advanced_engineering_deferred_until_scientific_qualification=True))
    return lib

def panel(plan,baseline,H,lib):
    folder=R/'reserved-validation';folder.mkdir();(folder/'cases').mkdir()
    cases={c['name']:c for c in baseline['cases']};rows={};strict=[];material=[];clips=[];invalid=[]
    for name in plan['reserved_panel']:
        c=cases[name]
        for k in ['input','reference']:assert sha(c[k])==c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        y,lat=C.render(H.Core,lib,c,x)
        if not np.isfinite(y).all():invalid.append(dict(case=name,nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))));break
        new=C.score(y,ref,c);old=c['baseline'];checks=C.compare(old,new,name)
        strict+=checks['strict_losses'];material+=checks['material_regressions'];clips+=checks['clipping_count_increases']
        row=dict(case=name,group=c['group'],rate=c['rate'],baseline=old,candidate=new,checks=checks,latency_readbacks=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[name]=row;dump(folder/'cases'/(name+'.json'),row);del x,ref,y
        print('RESERVED',len(rows),name,flush=True)
    pm=C.means(rows,plan['reserved_panel']) if len(rows)==len(plan['reserved_panel']) else None
    tm=C.means(rows,plan['reserved_target_cases']) if set(plan['reserved_target_cases'])<=set(rows) else None
    target=bool(tm and tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8)
    nested={k:C.means(rows,ns) for k,ns in baseline['groups'].items() if set(ns)<=set(rows)}
    regression=bool(pm and C.means_pass(pm) and all(C.means_pass(v) for v in nested.values()) and not(strict or material or clips or invalid))
    result=dict(complete=True,verdict='PANEL_QUALIFIES_REQUIRES_ENGINEERING_AND248' if target and regression else ('REJECT_NONFINITE' if invalid else 'REJECT_PROSPECTIVE_TEST'),development_eligible=False,full248_evaluated=False,
        coverage=dict(full=len(rows),original_named=sum(sum(r['kind']!='supplemental_alias' for r in z['candidate']['records'])-1 for z in rows.values()),supplemental_prefix_aliases=sum(sum(r['kind']=='supplemental_alias' for r in z['candidate']['records']) for z in rows.values())),
        target_means=tm,panel_means=pm,nested_means=nested,unevaluated_groups=[k for k in baseline['groups'] if k not in nested],primary_target_pass=target,panel_regression_gates_pass=regression,strict_losses=strict,material_regressions=material,clipping_count_increases=clips,invalid_cases=invalid,cases={n:dict(path=str(folder/'cases'/(n+'.json')),sha256=sha(folder/'cases'/(n+'.json'))) for n in rows},candidate_audio_arrays_saved=0)
    dump(folder/'RESULT.json',result);return result

def qualified_engineering(best):
    out=R/'candidate';runs=[];env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
    for label,cpp in [('contract',R/'engineering.cpp'),('live-dynamics',C.SOURCE/'tests/live_dynamics.cpp'),('live-controls',C.SOURCE/'tests/live_controls_observed.cpp'),('live-stability',C.SOURCE/'tests/live_stability.cpp')]:
        for san in [False,True]:
            name=label+('-sanitized' if san else '');binary=out/name
            options=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else ['-O3']
            compile_program(COMPILER+options+['-I'+str(out/'include'),'-I'+str(out),str(cpp),'-o',str(binary)],out/name)
            p=subprocess.run([str(binary)],capture_output=True,text=True,env=env,timeout=180)
            (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr)
            runs.append(dict(name=name,passed=p.returncode==0,returncode=p.returncode,binary_sha256=sha(binary),detail=json.loads(p.stdout) if label=='contract' and p.stdout.strip() else None))
    result=dict(complete=True,all_pass=all(r['passed'] for r in runs),runs=runs)
    dump(R/'ENGINEERING-RESULT.json',result);return result['all_pass']

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    baseline=read(ROOT/'BASELINE.json')
    H=C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w034_host')
    trained,best=training(plan,baseline,H);lib=candidate(best);validation=panel(plan,baseline,H,lib)
    qualified=validation['primary_target_pass'] and validation['panel_regression_gates_pass']
    advanced=False;full=None
    if qualified:
        advanced=qualified_engineering(best)
        if advanced:
            score_plan=dict(out=str(R/'full-validation'),library=str(lib),panel=plan['reserved_panel'],target_cases=plan['reserved_target_cases'],target=plan['prospective_target'],pins={str(R/'CANDIDATE-FREEZE.json'):sha(R/'CANDIDATE-FREEZE.json'),str(R/'ENGINEERING-RESULT.json'):sha(R/'ENGINEERING-RESULT.json')})
            dump(R/'SCORER-PLAN.json',score_plan)
            with (R/'validation.stdout').open('x') as out,(R/'validation.stderr').open('x') as err:p=subprocess.run([sys.executable,str(ROOT/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],stdout=out,stderr=err,timeout=1200)
            assert p.returncode==0;full=read(R/'full-validation/RESULT.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    for p,h in read(R/'CANDIDATE-FREEZE.json')['pins'].items():assert sha(p)==h,p
    dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W034',experiment_count=1,selected_pivot_hz=best['pivot_hz'],selected_pivot_binary32_bits=best['pivot_binary32_bits'],selected_cpp_literal=best['cpp_literal'],selected_trial=best['trial'],training=trained,minimal_engineering_pass=True,advanced_engineering_evaluated=qualified,advanced_engineering_pass=advanced if qualified else None,validation=validation,full_validation=full,production_edits=0,native_wrapper_edits=0,new_reference_queries=0,device_actions=0,git_actions=0,candidate_audio_arrays_saved=0,new_data_seen_mechanism=True,root_fresh_native_acceptance_not_performed=True))
    print('W034_COMPLETE',best['pivot_hz'],validation['verdict'],flush=True)
if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:main()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR.json').exists():dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
        raise
