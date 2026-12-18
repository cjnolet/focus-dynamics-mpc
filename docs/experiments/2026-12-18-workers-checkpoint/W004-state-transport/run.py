from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,importlib.util,json,math,os,subprocess,time,traceback
import numpy as np
R=Path(__file__).resolve().parent;C=R.parent
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
U=load(C/'common.py','_w004_common')
read=U.read;sha=U.sha
def dump(n,v):
    with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def alternate(y,ref):
    a=np.asarray(y,np.float64);b=np.asarray(ref,np.float64);e=a-b
    s=float(np.sum(e*e));r=float(np.sum(b*b))
    return dict(relative_rms=math.sqrt(s)/max(math.sqrt(r),1e-20),absolute_rms=math.sqrt(s/e.size),peak_error=float(np.max(abs(e))))

def diagnostic(plan):
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']};names=plan['panel'];targets=plan['targets']
    H=load(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w004_host')
    out=R/'diagnostic';out.mkdir();(out/'cases').mkdir()
    rows={};strict=[];material=[];clips=[];invalid=[];partitions=[];maxaudit=0.;auditrecords=0
    for ix,name in enumerate(names):
        c=by[name]
        for key in ['input','reference']:assert sha(c[key])==c[key+'_sha256']
        x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        y,lat=U.render(H.Core,R/'libcandidate.dylib',c,x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name,nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y))),first_nonfinite_frame=int(np.flatnonzero(np.any(~np.isfinite(y),axis=1))[0])));break
        cand=U.score(y,ref,c);old=c['baseline'];check=U.compare(old,cand,name)
        strict.extend(check['strict_losses']);material.extend(check['material_regressions']);clips.extend(check['clipping_count_increases'])
        windows=[dict(bounds=[0,len(x)],quantity='stereo')]+c['windows']
        if name=='new-reset08-strong-limiting-mix-output-r96000':windows.append(dict(bounds=[0,480],quantity='stereo'))
        if name=='guard-cold-soft-r044100':windows.append(dict(bounds=[0,882],quantity='stereo'))
        assert len(windows)==len(cand['records'])
        for w,saved in zip(windows,cand['records']):
            q=alternate(U.project(y,w),U.project(ref,w));auditrecords+=1
            for k,v in q.items():
                delta=abs(v-saved[k]);maxaudit=max(maxaudit,delta);assert delta<=max(1e-12,abs(saved[k])*1e-11),(name,k,delta)
        yr,_=U.render(H.Core,R/'libcandidate.dylib',c,x,37)
        partitions.append(dict(case=name,raw37_vs128_bitexact=bool(np.array_equal(yr.view(np.uint32),y.view(np.uint32)))))
        row=dict(case=name,group=c['group'],rate=c['rate'],baseline=old,candidate=cand,checks=check,latencies=lat,
                 output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),candidate_audio_discarded=True)
        rows[name]=row;U.dump(out/'cases'/(name+'.json'),row)
        del x,ref,y,yr
        print('W004_DIAGNOSTIC',ix+1,name,'strict',len(strict),'material',len(material),'clips',len(clips),flush=True)
    pm=U.means(rows,list(rows)) if rows else None
    tm=U.means(rows,targets) if set(targets)<=set(rows) else None
    target=bool(tm and tm['candidate']['absolute_rms']<=tm['baseline']['absolute_rms']*.99 and tm['candidate']['relative_rms']<=tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8)
    result=dict(complete=True,execution_branch='Frozen fixed19 diagnostic after engineeringveto; no248extension',
         coverage=dict(full=len(rows),original_named=sum(len(r['candidate']['records'])-1 for r in rows.values())-sum(n in rows for n in ['new-reset08-strong-limiting-mix-output-r96000','guard-cold-soft-r044100']),supplemental_aliases=sum(n in rows for n in ['new-reset08-strong-limiting-mix-output-r96000','guard-cold-soft-r044100'])),
         strict_losses=strict,material_regressions=material,clipping_count_increases=clips,invalid_cases=invalid,panel_means=pm,target_means=tm,
         primary_target_pass=target,panel_regression_gates_pass=bool(not(strict or material or clips or invalid) and pm and U.means_pass(pm)),
         raw37_partitions=partitions,all_partitions_bitexact=all(p['raw37_vs128_bitexact'] for p in partitions),
         independent_reducer=dict(records=auditrecords,maximum_scalar_delta=maxaudit,pass_audit=True),
         current_main_baseline_commit=baseline['main_commit'],candidate_audio_arrays_saved=0,new_reference_queries=0,
         full248_evaluated=False,development_eligible=False)
    U.dump(out/'RESULT.json',result);return result

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    dump('EXECUTION-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=sha(R/'PLAN-FREEZE.json'),
         runner_sha256=sha(__file__),scorer_sha256=sha(C/'SCORER.py'),common_sha256=sha(C/'common.py'),
         branch_rule='Allengineeringpass→sharedSCORER conditional248; prerequisitepassbutotherengineeringfail→ownfixed19diagnostic only; prerequisitefail→noaudio. Noalternatecandidate.'))
    env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';env['UBSAN_OPTIONS']='halt_on_error=1';env['PYTHONDONTWRITEBYTECODE']='1'
    rows=[]
    for name in ['engineering','engineering-sanitized','core','core-sanitized','controls','controls-sanitized','stability','stability-sanitized']:
        start=time.perf_counter()
        with (R/(name+'.stdout')).open('x') as o,(R/(name+'.stderr')).open('x') as e:p=subprocess.run([str(R/name)],stdout=o,stderr=e,env=env,timeout=120)
        row=dict(name=name,returncode=p.returncode,elapsed_seconds=time.perf_counter()-start,passed=p.returncode==0)
        if name.startswith('engineering'):
            try:row['result']=read(R/(name+'.stdout'))
            except BaseException as exc:row['parse_error']=repr(exc);row['passed']=False
        rows.append(row);print('ENGINEERING',name,p.returncode,flush=True)
    allpass=all(r['passed'] for r in rows)
    prerequisites=all(r.get('result',{}).get('prerequisite_pass',False) for r in rows if r['name'].startswith('engineering'))
    eng=dict(complete=True,all_pass=allpass,static_domain_transport_reset_channel_prerequisites=prerequisites,runs=rows,
             timing_scope='Desktop elapsed protocol time only; not MPC realtime or CPU acceptance.')
    dump('ENGINEERING.json',eng)
    if allpass:
        with (R/'SCORER.stdout').open('x') as o,(R/'SCORER.stderr').open('x') as e:p=subprocess.run([sys.executable,str(C/'SCORER.py'),'--plan',str(R/'SCORING-PLAN.json')],stdout=o,stderr=e,timeout=300)
        assert p.returncode==0
        audio=read(R/'scoring/RESULT.json')
    elif prerequisites:audio=diagnostic(plan)
    else:audio=dict(complete=True,coverage=dict(full=0,original_named=0,supplemental_aliases=0),development_eligible=False,reason='Frozen engineering prerequisite veto')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    result=dict(complete=True,worker='W004',hypothesis=plan['hypothesis'],engineering_pass=allpass,
         development_eligible=allpass and audio.get('development_eligible',False),
         verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if allpass and audio.get('development_eligible',False) else 'REJECT_FIXED_TRANSPORT',
         engineering=eng,audio=audio,new_reference_queries=0,candidate_audio_arrays_saved=0,
         source_changes_only=['include/focus/live_shelf.hpp'],production_Git_or_device_changes=0,
         no_audio_FIFO_or_intentional_delay_added=True,no_listening_or_audible_identity_claim=True)
    dump('RESULT.json',result);print('W004_COMPLETE',result['verdict'],flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    try:main()
    except BaseException as exc:
        if not (R/'EXECUTION-ERROR.json').exists():dump('EXECUTION-ERROR.json',dict(error=repr(exc),traceback=traceback.format_exc()))
        raise
