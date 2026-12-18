from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,math,os,shutil,subprocess,traceback
import numpy as np
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
from prepare import COMPILER,compile_it
sha,read,dump=C.sha,C.read,C.dump
HOST=Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
def execute_binary(binary,label):
    env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';env['PYTHONDONTWRITEBYTECODE']='1'
    p=subprocess.run([str(binary)],capture_output=True,text=True,env=env,timeout=240)
    (R/(label+'.stdout')).write_text(p.stdout);(R/(label+'.stderr')).write_text(p.stderr)
    try:result=json.loads(p.stdout)
    except Exception:result=None
    return dict(binary=str(binary),binary_sha256=sha(binary),returncode=p.returncode,passed=p.returncode==0,result=result)
def preflight(plan,H,b):
    checks=[]
    for label in ['branch-engineering','branch-engineering-sanitized','contract-endpoint1','contract-endpoint1-sanitized']:
        checks.append(execute_binary(R/label,label+'-v2'))
    ok=all(c['passed'] for c in checks)
    dump(R/'BRANCH-PREFLIGHT-V2.json',dict(complete=True,passed=ok,checks=checks,scientific_renders_so_far=0))
    if not ok:return False
    endpoint=plan['endpoints'][0];by={c['name']:c for c in b['cases']};rows=[]
    for n in dict.fromkeys(plan['training_names']+plan['reserved_panel']):
        c=by[n];x=np.load(c['input'],allow_pickle=False);y,lat=C.render(H.Core,endpoint['library'],c,x)
        output=hashlib.sha256(y.tobytes()).hexdigest();cached=np.load(c['baseline_output'],allow_pickle=False);expected=hashlib.sha256(cached.tobytes()).hexdigest();same=np.array_equal(y.view(np.uint32),cached.view(np.uint32));del cached
        rows.append(dict(case=n,output_raw_sha256=output,expected=expected,bitexact=same,latencies=lat))
        del x,y
    exact=all(r['bitexact'] for r in rows)
    dump(R/'ALPHA0-E056-PARITY-V2.json',dict(complete=True,passed=exact,cases=rows,audio_arrays_saved=0))
    assert exact,'alpha0 must preserve immutable current baseline'
    return True

def build_trial(index,alpha,plan):
    folder=R/'trials'/f'T{index:02d}';folder.mkdir(parents=True)
    if alpha in [0.,1.]:
        endpoint=plan['endpoints'][int(alpha)]
        shutil.copytree(Path(endpoint['source'])/'include',folder/'include');lib=folder/'libtrial.dylib'
        shutil.copy2(endpoint['library'],lib);argv=None
    else:
        shutil.copytree(R/'prototype/include',folder/'include')
        (folder/'include/focus/homotopy_alpha.hpp').write_text('#pragma once\nnamespace focus {inline constexpr double homotopyAlpha='+format(alpha,'.17g')+';}\n')
        lib=folder/'libtrial.dylib';argv=COMPILER+['-O3','-dynamiclib','-I'+str(folder/'include'),str(R/'prototype/core_stream.cpp'),'-o',str(lib)]
        compile_it(argv,folder/'library')
    pins={str(p):sha(p) for p in (folder/'include').rglob('*') if p.is_file()};pins[str(lib)]=sha(lib)
    dump(folder/'SOURCE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),alpha=alpha,before_training_outputs=True,library=str(lib),compiler_argv=argv,pins=pins))
    return folder,lib

def train(plan,H,b):
    trace=[];by={c['name']:c for c in b['cases']}
    def evaluate(alpha):
        assert len(trace)<14;assert shutil.disk_usage(R).free>=4*1024**3
        index=len(trace);folder,lib=build_trial(index,float(alpha),plan);rows=[];loss=[]
        for name in plan['training_names']:
            c=by[name]
            for key in ['input','reference']:assert sha(c[key])==c[key+'_sha256']
            x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
            y,lat=C.render(H.Core,lib,c,x);finite=bool(np.isfinite(y).all());mse=float(np.mean((y.astype(float)-ref.astype(float))**2)) if finite else None
            score=C.score(y,ref,c) if finite else None
            if alpha==0.:
                cached=np.load(c['baseline_output'],allow_pickle=False);assert score==c['baseline'] and np.array_equal(y.view(np.uint32),cached.view(np.uint32));del cached
            rows.append(dict(case=name,finite=finite,mean_squared_error=mse,full_score=score,latencies=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest()))
            loss.append(mse);del x,ref,y
        valid=all(v is not None for v in loss);objective=math.fsum(loss)/len(loss) if valid else None
        row=dict(trial=index,alpha=alpha,finite=valid,objective=objective,cases=rows,source=str(folder),library=str(lib),library_sha256=sha(lib))
        trace.append(row);dump(folder/'TRAINING.json',row);print('TRAIN',index,format(alpha,'.17g'),objective,flush=True)
        return objective if valid else float('inf')
    evaluate(0.);evaluate(1.);a,bound=0.,1.;phi=(math.sqrt(5.)-1.)/2.
    c,d=bound-phi*(bound-a),a+phi*(bound-a);fc,fd=evaluate(c),evaluate(d)
    for _ in range(10):
        if fc<=fd:bound,d,fd=d,c,fc;c=bound-phi*(bound-a);fc=evaluate(c)
        else:a,c,fc=c,d,fd;d=a+phi*(bound-a);fd=evaluate(d)
    assert len(trace)==14;valid=[r for r in trace if r['finite']]
    best=min(valid,key=lambda r:(r['objective'],r['alpha'],r['trial']))
    spread=(max(r['objective'] for r in valid)-min(r['objective'] for r in valid))/max(trace[0]['objective'],1e-30)
    result=dict(complete=True,evaluations=len(trace),training_trace=trace,selected_trial=best['trial'],selected_alpha=best['alpha'],baseline_objective=trace[0]['objective'],selected_objective=best['objective'],loss_range_fraction=spread,weak_identifiability=spread<1e-5,heldout_renders_so_far=0,candidate_audio_arrays_saved=0)
    dump(R/'TRAINING-RESULT.json',result);return result,best

def candidate(plan,best):
    folder=R/'candidate';folder.mkdir();shutil.copytree(Path(best['source'])/'include',folder/'include');lib=folder/'libcandidate.dylib';shutil.copy2(best['library'],lib)
    patch=[]
    for p in sorted((folder/'include/focus').glob('*.hpp')):
        original=C.SOURCE/'include/focus'/p.name
        a=original.read_text() if original.exists() else ''
        if a!=p.read_text():patch.extend(difflib.unified_diff(a.splitlines(True),p.read_text().splitlines(True),fromfile='a/include/focus/'+p.name,tofile='b/include/focus/'+p.name))
    (R/'candidate.patch').write_text(''.join(patch));engineering=[]
    for label,cpp in [('contract',R/'contract.cpp'),('live-dynamics',C.SOURCE/'tests/live_dynamics.cpp'),('live-controls',C.SOURCE/'tests/live_controls_observed.cpp'),('live-stability',C.SOURCE/'tests/live_stability.cpp')]:
        for sanitized in [False,True]:
            name=label+('-sanitized' if sanitized else '');binary=folder/name
            flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
            cmd=COMPILER+flags+['-I'+str(folder/'include'),str(cpp),'-o',str(binary)]
            compile_it(cmd,folder/name);engineering.append(dict(name=name,binary=str(binary),sha256=sha(binary),source=str(cpp),source_sha256=sha(cpp),argv=cmd))
    pins={str(p):sha(p) for p in folder.rglob('*') if p.is_file()};pins[str(R/'candidate.patch')]=sha(R/'candidate.patch');pins[str(R/'TRAINING-RESULT.json')]=sha(R/'TRAINING-RESULT.json')
    dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),selected_trial=best['trial'],selected_alpha=best['alpha'],exact_selected_trial_library=sha(lib)==best['library_sha256'],before_reserved_outputs=True,engineering=engineering,pins=pins))
    rows=[execute_binary(Path(e['binary']),'selected-'+e['name']) for e in engineering]
    result=dict(complete=True,passed=all(r['passed'] for r in rows),checks=rows)
    dump(R/'ENGINEERING-RESULT.json',result);return lib,result

def validate(plan,H,b,lib,engineering):
    folder=R/'reserved-validation';folder.mkdir();(folder/'cases').mkdir();rows={};strict=[];material=[];clips=[];invalid=[];positive=[]
    by={c['name']:c for c in b['cases']};panel=plan['reserved_panel'];targets=plan['reserved_target_cases'];order=panel+[n for n in by if n not in panel]
    panel_pass=False;target_pass=False;pm=tm=None
    for ix,n in enumerate(order):
        c=by[n]
        for k in ['input','reference']:assert sha(c[k])==c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False);y,lat=C.render(H.Core,lib,c,x)
        if not np.isfinite(y).all():invalid.append(dict(case=n,nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))));del x,r,y;break
        new=C.score(y,r,c);old=c['baseline'];checks=C.compare(old,new,n)
        strict.extend(checks['strict_losses']);material.extend(checks['material_regressions']);clips.extend(checks['clipping_count_increases'])
        for j,(a,z) in enumerate(zip(old['records'],new['records'])):
            delta={k:z[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error']}
            if any(v>0 for v in delta.values()):positive.append(dict(case=n,record=j,label=a['label'],deltas=delta))
        row=dict(case=n,rate=c['rate'],group=c['group'],baseline=old,candidate=new,checks=checks,latencies=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[n]=row;dump(folder/'cases'/(n+'.json'),row);del x,r,y
        print('SCORE',ix+1,n,flush=True)
        if ix+1==len(panel):
            pm=C.means(rows,panel);tm=C.means(rows,targets)
            target_pass=bool(tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8)
            panel_pass=not(strict or material or clips or invalid) and C.means_pass(pm)
            dump(folder/'PANEL.json',dict(complete=True,panel_means=pm,target_means=tm,regression_gates_pass=panel_pass,primary_target_pass=target_pass,strict_losses=strict,material_regressions=material,clipping_count_increases=clips))
            if not(engineering['passed'] and panel_pass and target_pass):break
    groups={k:ns for k,ns in b['groups'].items() if set(ns)<=set(rows)};nested={k:C.means(rows,ns) for k,ns in groups.items()};full=len(rows)==248
    eligible=bool(full and engineering['passed'] and not(strict or material or clips or invalid) and target_pass and all(C.means_pass(m) for m in nested.values()))
    aliases=sum(sum(z['kind']=='supplemental_alias' for z in v['candidate']['records']) for v in rows.values())
    result=dict(complete=True,verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else ('REJECT_NONFINITE' if invalid else 'REJECT_PROSPECTIVE_TEST'),development_eligible=eligible,panel_regression_gates_pass=panel_pass,primary_target_pass=target_pass,full248_evaluated=full,
      coverage=dict(full=len(rows),original_named=sum(len(v['candidate']['records'])-1 for v in rows.values())-aliases,supplemental_prefix_aliases=aliases),panel_means=pm,target_means=tm,nested_means=nested,unevaluated_groups=[k for k in b['groups'] if k not in groups],
      strict_losses=strict,material_regressions=material,clipping_count_increases=clips,invalid_cases=invalid,all_positive_delta_records=positive,
      cases={n:dict(path=str(folder/'cases'/(n+'.json')),sha256=sha(folder/'cases'/(n+'.json'))) for n in rows},candidate_audio_saved=0,new_reference_calls=0)
    dump(folder/'RESULT.json',result);return result

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    b=read(ROOT/'BASELINE.json');H=C.module(HOST,'_w022_host')
    if not preflight(plan,H,b):
        dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W022',experiment_count=1,verdict='REJECT_BRANCH_ENGINEERING',training_evaluated=False,development_eligible=False,candidate_audio_saved=0));return
    training,best=train(plan,H,b);lib,engineering=candidate(plan,best);validation=validate(plan,H,b,lib,engineering)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    cf=read(R/'CANDIDATE-FREEZE.json')
    for p,h in cf['pins'].items():assert sha(p)==h,p
    dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W022',experiment_count=1,selected_alpha=best['alpha'],selected_trial=best['trial'],training=training,engineering_all_pass=engineering['passed'],validation=validation,
      real_resource_cost=plan['resource_cost'],new_reference_calls=0,production_edits=0,git_actions=0,device_actions=0,candidate_audio_saved=0,fresh_reference_native387_arm_state_ui_cpu_listening_not_tested=True))
    print('W022_COMPLETE',best['alpha'],validation['verdict'],flush=True)
if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:main()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR-V2.json').exists():dump(R/'EXECUTION-ERROR-V2.json',dict(error=repr(e),traceback=traceback.format_exc()))
        raise
