from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, os, shutil, subprocess, traceback
import numpy as np
R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
W045 = ROOT / 'W045-detector-envelope-ripple-filter'
FLAGS = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT',
         '-isystem', 'SDKROOT/usr/include/c++/v1']
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
COEFFICIENT = 'energyRippleCoeff[b]=1.-std::exp(-6.283185307179586476925286766559*double(frequency[b])/double(sr));'

def compile_program(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, (str(prefix), p.stderr)

def prepare():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    b = read(ROOT / 'BASELINE.json')
    for p, h in b['source_pins'].items(): assert sha(p) == h, p
    assert sha(b['library']) == b['library_sha256']
    w = read(W045 / 'PLAN-FREEZE.json')
    for p, h in w['pins'].items(): assert sha(p) == h, p
    original = (C.SOURCE / 'include/focus/dynamics.hpp').read_text()
    filtered = (W045 / 'candidate/include/focus/dynamics.hpp').read_text()
    assert filtered.count(COEFFICIENT) == 1
    trials = []
    for j in range(17):
        alpha = j/16
        folder = R / 'trials' / f'T{j:02d}'
        (folder / 'include/focus').mkdir(parents=True)
        for source in (C.SOURCE / 'include/focus').glob('*.hpp'):
            shutil.copyfile(source, folder / 'include/focus' / source.name)
        text = original if j == 0 else filtered
        if j not in [0, 16]:
            text = text.replace(COEFFICIENT, COEFFICIENT.replace('/double(sr)', '/(double(sr)*' + format(alpha, '.17g') + ')'))
        (folder / 'include/focus/dynamics.hpp').write_text(text)
        (folder / 'selected_alpha.hpp').write_text('constexpr double selectedAlpha=' + format(alpha, '.17g') + ';\n#define W047_ALPHA_ZERO ' + str(int(j == 0)) + '\n')
        lib = folder / 'libtrial.dylib'
        reused = b['library'] if j == 0 else (str(W045 / 'libcandidate.dylib') if j == 16 else None)
        if reused: shutil.copyfile(reused, lib)
        else: compile_program(FLAGS + ['-O3', '-dynamiclib', '-I'+str(folder/'include'), str(C.SOURCE/'tools/core_stream.cpp'), '-o', str(lib)], folder/'library')
        compile_program(FLAGS + ['-O3', '-I'+str(folder/'include'), '-I'+str(folder), str(R/'minimal.cpp'), '-o', str(folder/'minimal')], folder/'minimal')
        assert j != 0 or (text == original and sha(lib) == b['library_sha256'])
        assert j != 16 or (text == filtered and sha(lib) == sha(W045/'libcandidate.dylib'))
        trials.append(dict(trial=j, alpha=alpha, folder=str(folder), library=str(lib),
            library_sha256=sha(lib), header_sha256=sha(folder/'include/focus/dynamics.hpp'), reused_library=reused))
    old = read(ROOT / 'W025-common-envelope-time-scale/PLAN-FREEZE.json')
    training = old['training_cases']
    by = {c['name']: c for c in b['cases']}
    extras = ['guard-auto-hard-r088200', 'new-reset08-strong-limiting-mix-output-r96000']
    training = training + [by[n] | dict(reference_format='npy', original_baseline_score=by[n]['baseline']) for n in extras]
    assert len(training) == 6
    analogues = ['live-active-bus-hard-fast-r'+str(sr) for sr in [44100,48000,96000]]
    union = list(dict.fromkeys(b['default_panel']+analogues))
    names = [c['name'] for c in training]
    panel = [n for n in union if n not in names]
    targets = [analogues[0],analogues[2]]
    assert len(union) == 21 and len(panel) == 17 and len(set(names)&set(union)) == 4
    assert set(targets) <= set(panel) and not set(panel)&set(names)
    pins = {str(p):sha(p) for p in [R/'run.py',R/'minimal.cpp',R/'engineering.cpp',R/'finalize.py',
        ROOT/'CHARTER.md',ROOT/'common.py',ROOT/'BASELINE.json',ROOT/'SCORER.py',HOST,
        W045/'PLAN-FREEZE.json',W045/'REPORT.md',W045/'RESULT.json',W045/'candidate.patch',
        ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json', ROOT/'W025-common-envelope-time-scale/REPORT.md',
        ROOT.parent/'parallel20d/CHARTER.md',ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md']}
    pins.update(b['source_pins'])
    pins[str(Path(b['library']))] = b['library_sha256']
    for t in trials:
        for p in Path(t['folder']).rglob('*'):
            if p.is_file(): pins[str(p)] = sha(p)
    for c in training + [by[n] for n in panel]:
        for k in ['input', 'reference_raw' if c.get('reference_format') == 'raw_float32' else 'reference']:
            assert sha(c[k]) == c[k+'_sha256'], c['name']
            pins[c[k]] = c[k+'_sha256']
    for p in [R/'run.py',R/'finalize.py',ROOT/'common.py']:
        ast.parse(p.read_text())
    json.dumps(dict(zero=0., finite=True, undefined=None), allow_nan=False)
    plan = dict(complete=True, worker='W047', experiment_count=1, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=b['main_commit'],
        hypothesis='Reduce the causal pole lag of W045 by calibrating one global physical energy-postfilter strength under hard original training constraints.',
        model=dict(parameter='alpha=j/16,j=0..16, same global scalar for all bands/rates/controls/signals', bounds=[0.,1.],
            equation='tau_b=alpha/(2*pi*f_b); c_b=1-exp(-2*pi*f_b/(sr*alpha)); z += (rawEnergy-z)*c_b; z used in original hard/soft/reciprocal gain terms',
            alpha0='Explicit original source and exact E056 library bypass, with no filtered state or added arithmetic',
            alpha1='Exact W045 dynamics source and library, no extra multiplication',
            reset='z=0; raw asymmetric energy update/getter unchanged',
            other_DSP='All original curves, controls, tables, gain law, shelves, master, routing and transport unchanged. No new audio FIFO, smoothing of controls, unity snap or allocation.'),
        novelty='A prospective constrained strength calibration of rejected fixed W045; unlike W025, raw attack/release coefficients and original detector recurrence remain unchanged. One calibration experiment, not17workers.',
        training_cases=training, training_objective='Equal-case arithmetic mean of six full stereo relative MSE values; sum((y-ref)^2)/sum(ref^2), full original frames/channels, binary64 reductions, math.fsum across cases.',
        optimizer=dict(method='EXACT fixed uniform grid', trials=trials, evaluations=17, trial_order=[j/16 for j in range(17)],
            feasibility='Finite, no original training strict loss, no material RR/peak record, no clipping-count increase under both thresholds, and nonincreasing six-stream primary ABS/RR/peak means with standard tolerances.',
            selection='Earliest feasible argmin of full relative-MSE objective. Baseline winner means NO_USEFUL_IMPROVEMENT, never scientific pass. No adaptive grid, refinement, fallback or post-heldout selection.'),
        reserved_panel=panel, reserved_targets=targets, panel_union=union, removed_training_overlap=[n for n in union if n in names],
        target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease_tolerance=1e-8),
        gates=dict(strict='Every baseline RR AND peak<=1e-4 record remains strict', material='Per-record RR/peak delta <= max(.001,.05baseline)+1e-10RR/1e-8peak',
            clipping='Per-case absY>=.989999 AND absRef<.9 count must not increase; retain .99 convention', means='Primary full ABS/RR/peak means nonincrease within1e-10/1e-10/1e-8; reserved panel and all complete nested groups',
            q2='Preserve ordinary strict/material/clipping/means protections; E056 burst fix receives no credit'),
        engineering=dict(minimal_before_trial_science='For ALL17 strengths, independent expm1 coefficients, affine recurrence/domain/direct gain law, raw getter, zero reset, neutral+active onset/API0 at8/44.1/48/88.2/96/192k; alpha0 exact baseline source+library+procedural CAPI output identity, alpha1 exactW045 source+library.',
            full_conditional='Only if selected nonbaseline candidate meets reserved17 regression gates and44.1/96fast>=1%ABS/RR+nonincreasing peak: block/reset identity and original3Live tests normal+ASan/UBSan; then conditional all248 with all original nested means. Full source candidate frozen before reserved outputs.'),
        protocol='Fresh core per stream, raw128 shortened only at original control bounds; fixed original windows/projections. No gain/time/phase fitting, alignment, resampling, extra reset/preroll or clipped omission. Same unscoped FP baseline context; native ScopedDenormalsOff separate.',
        storage='One case in memory at a time, output discarded after scalar scoring; no audio/dense array output files or corpus.',
        acceptance='Seen cached development only; root fresh/native387/ARM/state/UI/hardware/listening acceptance separate.',
        permissions=dict(Waves_calls=0,reference_calls=0,Git_actions=0,device_actions=0,production_edits=0,UI_edits=0),pins=pins)
    dump(R/'PLAN-FREEZE.json',plan)
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

def load_case(c):
    for k in ['input','reference_raw' if c.get('reference_format')=='raw_float32' else 'reference']:
        assert sha(c[k]) == c[k+'_sha256']
    x = np.load(c['input'],allow_pickle=False)
    raw = c.get('reference_format') == 'raw_float32'
    ref = np.fromfile(c['reference_raw'],np.float32).reshape(c['frames'],2) if raw else np.load(c['reference'],allow_pickle=False)
    score_case = dict(c,windows=[dict(kind='named',label=k,bounds=v,quantity='stereo') for k,v in c['windows'].items()]) if raw else c
    return x,ref,score_case

def minimal(plan,H,b):
    runs=[]
    for t in plan['optimizer']['trials']:
        f=Path(t['folder']);p=subprocess.run([str(f/'minimal')],capture_output=True,text=True)
        (f/'minimal.stdout').write_text(p.stdout);(f/'minimal.stderr').write_text(p.stderr)
        detail=json.loads(p.stdout);assert p.returncode==0 and detail['all_pass'],detail
        runs.append(detail)
    identities=[]
    for rate in [8000,44100,48000,88200,96000,192000]:
        n=np.arange(4096,dtype=np.float64);x=np.column_stack((.2*np.sin(2*np.pi*997*n/rate),.17*np.sin(2*np.pi*301*n/rate))).astype(np.float32)
        controls=[]
        for i in range(4):
            controls.append(dict(threshold=-42.+i*5.,speed=[1.,25.,71.37,400.][i],knee=['Hard ','Soft '][i%2],auto_gain=['Manual ','Auto '][i%2],output=-12.+i*4.,mix=100.-i*17.,priority=i*4.,tilt=-i*2.,priority_freq=100.+i*899.,priority_type=['Bell ','Lo-Shelf ','Hi-Shelf '][i%3],priority_on_off='On ',bypass=False))
        # Controls use the exact same transport in both original libraries.
        c=dict(rate=rate,bounds=[0,1024,2048,3072,4096],process_controls=controls)
        a,_=C.render(H.Core,Path(b['library']),c,x)
        z,_=C.render(H.Core,Path(plan['optimizer']['trials'][0]['library']),c,x)
        exact=bool(np.array_equal(a.view(np.uint32),z.view(np.uint32)));assert exact
        identities.append(dict(rate=rate,channel_samples=int(a.size),bitexact=True))
        del a,z,x
    dump(R/'MINIMAL-ENGINEERING.json',dict(complete=True,all_pass=True,all17=runs,alpha0_procedural_identity=identities,
        alpha0_exact_original_source_library=True,alpha1_exact_W045_source_library=True,candidate_science_not_yet_started=True))

def training(plan,H):
    trace=[]
    for t in plan['optimizer']['trials']:
        assert shutil.disk_usage(R).free>=4*1024**3
        folder=Path(t['folder']);rows={};strict=[];material=[];clips=[];losses=[]
        for c in plan['training_cases']:
            x,r,sc=load_case(c);y,lat=C.render(H.Core,Path(t['library']),c,x)
            assert np.isfinite(y).all(),c['name']
            new=C.score(y,r,sc);old=c['original_baseline_score'];checks=C.compare(old,new,c['name'])
            if t['trial']==0: assert new==old,c['name']
            strict.extend(checks['strict_losses']);material.extend(checks['material_regressions']);clips.extend(checks['clipping_count_increases'])
            ee=float(np.sum((y.astype(np.float64)-r.astype(np.float64))**2));re=float(np.sum(r.astype(np.float64)**2));assert re>0.
            loss=ee/re;losses.append(loss)
            row=dict(case=c['name'],baseline=old,candidate=new,checks=checks,relative_mean_squared_error=loss,error_energy=ee,reference_energy=re,
                output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),latency_readbacks=lat,all_candidate_audio_discarded=True)
            rows[c['name']]=row
            del x,r,y
        means=C.means(rows,list(rows));means_pass=C.means_pass(means)
        feasible=not(strict or material or clips) and means_pass
        record=dict(trial=t['trial'],alpha=t['alpha'],objective=math.fsum(losses)/len(losses),feasible=feasible,
            primary_means_pass=means_pass,primary_means=means,strict_losses=strict,material_regressions=material,clipping_count_increases=clips,
            cases=rows,library=t['library'],library_sha256=t['library_sha256'],source=t['folder'])
        dump(folder/'TRAINING.json',record);trace.append(record)
        print('TRAIN',t['trial'],t['alpha'],record['objective'],'feasible',feasible,'material',len(material),'clip',len(clips),flush=True)
    feasible=[r for r in trace if r['feasible']];assert feasible and trace[0]['feasible']
    best=min(feasible,key=lambda v:(v['objective'],v['trial']))
    dump(R/'TRAINING-RESULT.json',dict(complete=True,evaluations=17,feasible_trials=[r['trial'] for r in feasible],
        selected_trial=best['trial'],selected_alpha=best['alpha'],selected_objective=best['objective'],baseline_objective=trace[0]['objective'],
        no_useful_improvement=best['trial']==0,trace=[{k:v for k,v in r.items() if k!='cases'} for r in trace],reserved_renders_so_far=0))
    return best

def candidate_freeze(best):
    out=R/'candidate';out.mkdir();shutil.copytree(Path(best['source'])/'include',out/'include')
    shutil.copyfile(best['library'],out/'libcandidate.dylib')
    original=(C.SOURCE/'include/focus/dynamics.hpp').read_text();new=(out/'include/focus/dynamics.hpp').read_text()
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    pins={str(p):sha(p) for p in out.rglob('*') if p.is_file()}
    pins.update({str(p):sha(p) for p in [R/'PLAN-FREEZE.json',R/'TRAINING-RESULT.json',R/'candidate.patch']})
    dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        selected_alpha=best['alpha'],selected_trial=best['trial'],exact_selected_source_library=True,reserved_renders_so_far=0,pins=pins))
    return out/'libcandidate.dylib'

def score_cases(names,H,lib,by,out,rows):
    out.mkdir(parents=True,exist_ok=True)
    for n in names:
        c=by[n];x,r,sc=load_case(c);y,lat=C.render(H.Core,lib,c,x)
        assert np.isfinite(y).all(),n
        new=C.score(y,r,sc);checks=C.compare(c['baseline'],new,n)
        row=dict(case=n,group=c['group'],rate=c['rate'],baseline=c['baseline'],candidate=new,checks=checks,
            latency_readbacks=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[n]=row;dump(out/(n+'.json'),row);del x,r,y
        print('SCORE',len(rows),n,flush=True)

def summarize(rows,names,targets,b):
    strict=[];material=[];clips=[]
    for n in names:
        q=rows[n]['checks'];strict+=q['strict_losses'];material+=q['material_regressions'];clips+=q['clipping_count_increases']
    pm=C.means(rows,names);tm=C.means(rows,targets)
    nested={k:C.means(rows,ns) for k,ns in b['groups'].items() if set(ns)<=set(names)}
    target=tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    gates=not(strict or material or clips) and C.means_pass(pm) and all(C.means_pass(m) for m in nested.values())
    return dict(complete=True,primary_target_pass=bool(target),regression_gates_pass=bool(gates),primary_means=pm,target_means=tm,nested_means=nested,
        strict_losses=strict,material_regressions=material,clipping_count_increases=clips,coverage=dict(full=len(names),
        original_named=sum(sum(v['kind']!='supplemental_alias' for v in rows[n]['candidate']['records'])-1 for n in names),
        supplemental_prefix_aliases=sum(sum(v['kind']=='supplemental_alias' for v in rows[n]['candidate']['records']) for n in names)))

def full_engineering(lib):
    out=lib.parent;tests=[('contract',R/'engineering.cpp'),('live-dynamics',C.SOURCE/'tests/live_dynamics.cpp'),('live-controls',C.SOURCE/'tests/live_controls_observed.cpp'),('live-stability',C.SOURCE/'tests/live_stability.cpp')]
    runs=[];env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
    for label,cpp in tests:
        for sanitized in [False,True]:
            name=label+('-sanitized' if sanitized else '');binary=out/name
            flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
            compile_program(FLAGS+flags+['-I'+str(out/'include'),str(cpp),'-o',str(binary)],out/name)
            p=subprocess.run([str(binary)],capture_output=True,text=True,env=env,timeout=300)
            (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr)
            runs.append(dict(name=name,passed=p.returncode==0,returncode=p.returncode,source=str(cpp),source_sha256=sha(cpp),binary_sha256=sha(binary)))
            print('ENGINEERING',name,p.returncode,flush=True)
    result=dict(complete=True,all_pass=all(r['passed'] for r in runs),runs=runs)
    dump(R/'ENGINEERING-RESULT.json',result);return result['all_pass']

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    b=read(ROOT/'BASELINE.json');H=C.module(HOST,'_w047_host')
    minimal(plan,H,b);best=training(plan,H);lib=candidate_freeze(best)
    rows={};engineering=None;science=None;all248=False
    if best['trial'] != 0:
        by={c['name']:c for c in b['cases']}
        score_cases(plan['reserved_panel'],H,lib,by,R/'reserved/cases',rows)
        science=summarize(rows,plan['reserved_panel'],plan['reserved_targets'],b);dump(R/'reserved/RESULT.json',science)
        if science['primary_target_pass'] and science['regression_gates_pass']:
            engineering=full_engineering(lib)
            if engineering:
                more=[n for n in by if n not in rows]
                score_cases(more,H,lib,by,R/'full248/cases',rows)
                science=summarize(rows,list(rows),plan['reserved_targets'],b);dump(R/'full248/RESULT.json',science);all248=True
    eligible=bool(all248 and engineering and science['primary_target_pass'] and science['regression_gates_pass'])
    verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else ('NO_USEFUL_IMPROVEMENT' if best['trial']==0 else ('REJECT_ENGINEERING' if engineering is False else 'REJECT_PROSPECTIVE_TEST'))
    for p,h in plan['pins'].items():assert sha(p)==h,p
    for p,h in read(R/'CANDIDATE-FREEZE.json')['pins'].items():assert sha(p)==h,p
    dump(R/'MEASURED-RESULT.json',dict(complete=True,worker='W047',experiment_count=1,verdict=verdict,selected_trial=best['trial'],selected_alpha=best['alpha'],
        training_objective=best['objective'],training_feasible=True,reserved_evaluated=len(rows)>0,full248_evaluated=all248,engineering_all_pass=engineering,
        science=science,development_eligible=eligible,true_acceptance=False,setup_failure=False,partial_coverage=not all248,
        new_reference_calls=0,Waves_loads=0,candidate_audio_arrays_saved=0,production_edits=0,device_actions=0,Git_actions=0))
    print('COMPLETE',verdict,best['alpha'],flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:
        if '--prepare' in sys.argv: prepare()
        else: main()
    except BaseException as e:
        p=R/('PREPARE-ERROR.json' if '--prepare' in sys.argv else 'EXECUTION-ERROR.json')
        if not p.exists():dump(p,dict(error=repr(e),traceback=traceback.format_exc()))
        raise
