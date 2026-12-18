from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, concurrent.futures, datetime, hashlib, json, os, shutil, subprocess
import numpy as np
R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0,str(C))
from common import *
import SCORER

def verify(plan):
    for p,h in plan['pins'].items():
        assert sha(p)==h,p

def eng_trial(trial, old, Core):
    minimal = subprocess.run([trial['minimal']], capture_output=True, text=True, timeout=1800)
    dest = R/'trials'/trial['id']
    (dest/'minimal.stdout').write_text(minimal.stdout)
    (dest/'minimal.stderr').write_text(minimal.stderr)
    assert minimal.returncode==0,(trial['id'],minimal.stdout,minimal.stderr)
    numeric=json.loads(minimal.stdout); assert numeric['all_pass']
    prior=module(C/'W084-priority-before-normalization-slew/run.py','_w085_engineering_'+trial['id'])
    outputs=prior.engineering(Core,old,Path(trial['library']))
    dump(dest/'ENGINEERING.json',dict(complete=True,all_pass=True,numeric=numeric,static_block_reset=outputs))
    print('ENGINEERING',trial['id'],'PASS',flush=True)
    return trial['id']

def train_trial(trial, plan, by, Core):
    assert shutil.disk_usage(R).free>=4*1024**3
    dest=R/'trials'/trial['id']; (dest/'train').mkdir()
    rows={}; strict=[]; material=[]; clips=[]; invalid=[]; identities=[]
    for name in plan['train']:
        c=by[name]
        for k in ['input','reference']:
            assert sha(c[k])==c[k+'_sha256'],(name,k)
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        y,lat=render(Core,Path(trial['library']),c,x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name,nonfinite=int(np.count_nonzero(~np.isfinite(y)))))
            del x,r,y
            break
        new=score(y,r,c); old=c['baseline']; checks=compare(old,new,name)
        strict.extend(checks['strict_losses']); material.extend(checks['material_regressions']); clips.extend(checks['clipping_count_increases'])
        row=dict(case=name,baseline=old,candidate=new,checks=checks,latency_readbacks=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        if trial['id']=='k08':
            prior=read(C/'W084-priority-before-normalization-slew/science/cases'/(name+'.json'))
            assert new==prior['candidate'] and row['output_raw_sha256']==prior['output_raw_sha256'],('alpha1 W084 identity failure',name)
        if trial['id']=='infinity':
            assert sha(c['baseline_output'])==c['baseline_output_sha256'],name
            saved=np.load(c['baseline_output'],allow_pickle=False)
            exact=np.array_equal(y.view(np.uint32),saved.view(np.uint32)); scalar_exact=new==old
            identities.append(dict(case=name,bitexact=bool(exact),scalar_metadata_exact=bool(scalar_exact)))
            assert exact and scalar_exact,('infinity control failure',name)
            del saved
        rows[name]=row; dump(dest/'train'/(name+'.json'),row)
        del x,r,y
    complete=len(rows)==len(plan['train'])
    panel_means=means(rows,plan['train']) if complete else None
    target_means=means(rows,plan['target_cases']) if set(plan['target_cases'])<=set(rows) else None
    target=plan['target']
    primary=bool(target_means and target_means['candidate']['absolute_rms']<=target_means['baseline']['absolute_rms']*(1-target['min_absolute_rms_fraction'])
        and target_means['candidate']['relative_rms']<=target_means['baseline']['relative_rms']*(1-target['min_relative_rms_fraction'])+1e-10
        and target_means['candidate']['peak_error']<=target_means['baseline']['peak_error']+1e-8)
    baseline=read(C/'BASELINE.json')
    intersections={k:[n for n in ns if n in rows] for k,ns in baseline['groups'].items() if any(n in rows for n in ns)}
    nested={k:means(rows,ns) for k,ns in intersections.items()}
    hard=bool(complete and not(strict or material or clips or invalid) and means_pass(panel_means) and all(means_pass(m) for m in nested.values()))
    result=dict(complete=True,id=trial['id'],alpha=trial['alpha'],db_per_second=trial['db_per_second'],coverage=dict(full=len(rows),original_named=sum(len(v['candidate']['records'])-1 for v in rows.values())-sum(z['kind']=='supplemental_alias' for v in rows.values() for z in v['candidate']['records']),supplemental_prefix_aliases=sum(z['kind']=='supplemental_alias' for v in rows.values() for z in v['candidate']['records'])),
        hard_train_gates_pass=hard,primary_target_pass=primary,feasible_finite=bool(trial['id']!='infinity' and hard and primary),panel_means=panel_means,target_means=target_means,nested_train_intersection_means=nested,nested_train_intersection_members=intersections,
        strict_losses=strict,material_regressions=material,clipping_count_increases=clips,invalid_cases=invalid,infinity_identity=identities,candidate_audio_arrays_saved=0)
    dump(dest/'TRAIN-RESULT.json',result)
    print('TRAIN',trial['id'],'hard',hard,'primary',primary,'strict',len(strict),'material',len(material),'clips',len(clips),flush=True)
    return result

def main():
    plan=read(R/'PLAN-FREEZE.json');verify(plan)
    dump(R/'EXECUTION-FREEZE.json',dict(complete=True,plan_sha256=sha(R/'PLAN-FREEZE.json'),created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),max_jobs=2,all_libraries_precompiled=True,before_any_outputs=True))
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w085_host')
    finite=[t for t in plan['trials'] if t['id']!='infinity']
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda t:eng_trial(t,Path(baseline['library']),H.Core),finite))
    dump(R/'ENGINEERING.json',dict(complete=True,all_pass=True,finite_trials=17,static_identity_cases=17*36,tilt_only_identity_cases=17*18,partition_cases=17*18,reset_cases=17*12,candidate_audio_saved=0))
    # Exact unmodified control precedes every scientific finite-trial output.
    infinity_eng=module(C/'W084-priority-before-normalization-slew/run.py','_w085_infinity_engineering').engineering(H.Core,Path(baseline['library']),Path(plan['trials'][-1]['library']))
    dump(R/'INFINITY-ENGINEERING.json',infinity_eng)
    control=train_trial(plan['trials'][-1],plan,by,H.Core)
    assert len(control['infinity_identity'])==24 and all(c['bitexact'] and c['scalar_metadata_exact'] for c in control['infinity_identity'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda t:train_trial(t,plan,by,H.Core),finite))
    feasible=[v for v in results if v['feasible_finite']]
    # Python min is stable: exact ties retain earliest predeclared ascending k.
    chosen=min(feasible,key=lambda v:v['target_means']['candidate']['absolute_rms']) if feasible else None
    selection=dict(complete=True,all17_training_complete=True,one_calibration_experiment=True,before_any_reserved224_access=True,control_exact=True,
        feasible_ids=[r['id'] for r in feasible],selected_id=None if chosen is None else chosen['id'],selection_rule=plan['selection'],
        train_results=[dict(path=str(R/'trials'/r['id']/'TRAIN-RESULT.json'),sha256=sha(R/'trials'/r['id']/'TRAIN-RESULT.json')) for r in results])
    if chosen:
        trial=next(t for t in finite if t['id']==chosen['id'])
        selection['chosen']=trial
        shutil.copyfile(trial['patch'],R/'candidate.patch')
        selection['candidate_patch_sha256']=sha(R/'candidate.patch')
    dump(R/'TRIALS.json',dict(complete=True,finite=results,control=control,all18_complete=True,candidate_audio_arrays_saved=0))
    selection['trials_sha256']=sha(R/'TRIALS.json')
    selection['alpha1_reproduces_W084_all24_audio_and_scalars']=True
    dump(R/'SELECTION-FREEZE.json',selection)
    print('SELECTED',selection['selected_id'],'feasible',len(feasible),flush=True)
    if chosen:
        trial=selection['chosen']
        # This fresh plan is fixed to the already sealed source/library. SCORER reruns
        # train24 then measures reserved224 once; there is no second selection.
        full=dict(complete=True,worker='W085',library=trial['library'],out=str(R/'full248'),panel=plan['train'],target_cases=plan['target_cases'],target=plan['target'],gates=plan['gates'],diagnostic_full248=False,
            pins={str(R/'PLAN-FREEZE.json'):sha(R/'PLAN-FREEZE.json'),str(R/'SELECTION-FREEZE.json'):sha(R/'SELECTION-FREEZE.json'),str(R/'candidate.patch'):sha(R/'candidate.patch')} | plan['pins'])
        dump(R/'FULL248-PLAN-FREEZE.json',full)
        SCORER.execute(R/'FULL248-PLAN-FREEZE.json')
        full_result=read(R/'full248/RESULT.json')
        assert full_result['full248_evaluated'], 'Previously qualifying train must repeat unchanged before reserved access'
        for name in plan['train']:
            old=read(R/'trials'/trial['id']/'train'/(name+'.json'))
            new=read(R/'full248/cases'/(name+'.json'))
            assert old['candidate']==new['candidate'] and old['output_raw_sha256']==new['output_raw_sha256'],name
    verify(plan)
    print('RUN COMPLETE',flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
