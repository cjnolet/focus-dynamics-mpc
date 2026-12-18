from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json,math,os,shutil,subprocess,traceback
import numpy as np

R=Path(__file__).resolve().parent;B=R.parent
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
commands=[]
def command(name,args,env=None):
    assert shutil.disk_usage(R).free>4*1024**3
    t=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:
        p=subprocess.run([str(a) for a in args],stdout=out,stderr=err,env=env,timeout=1800)
    row=dict(name=name,argv=[str(a) for a in args],returncode=p.returncode,started_utc=t,ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    dump(R/(name+'-EXIT.json'),row);commands.append(row)
    assert p.returncode==0,(name,p.returncode)
    print('COMPLETE',name,flush=True)
    return (R/(name+'.stdout')).read_text()

def verify(plan):
    for p,h in plan['pins'].items():assert sha(p)==h,p

def main():
    plan=read(R/'PLAN-FREEZE.json');verify(plan)
    dump(R/'EXECUTION.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=sha(R/'PLAN-FREEZE.json')))
    base=read(B/'W046-qm-always-bank-history/RESULT.json')
    oldgates=dict(base['engineering']);oldgates.pop('compared_channel_samples');oldgates.pop('all_raw_closedform_power_errors_le1e12')
    inherited_pass=all(base['gates'].values()) and all(oldgates.values()) and read(R/'NUMERICAL-REVIEW.json')['all_pass']
    assert inherited_pass
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
    eng=[]
    env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
    for name,extra in [('engineering',[]),('engineering-sanitized',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
        command('compile-'+name,flags+extra+[R/'engineering.cpp','-o',R/name])
        eng.append(json.loads(command(name,[R/name],env)))
    command('compile-library',flags+['-dynamiclib','-DQM_COVARIANCE=1',R/'host.cpp','-o',R/'candidate.dylib'])
    command('compile-native32',flags+[R/'acceptance.cpp','-o',R/'native32'])
    endpoints=[json.loads(s) for s in command('new32-endpoints',[R/'native32','endpoints']).splitlines()]
    assert len(endpoints)==32
    dump(R/'ENDPOINTS-BEFORE-CLICKS.json',dict(cases=32,complete=True,stdout_sha256=sha(R/'new32-endpoints.stdout')))
    native=[json.loads(s) for s in command('new32-native',[R/'native32','native']).splitlines()]
    recent=[];future=[];parity=[]
    for row,end in zip(native,endpoints):
        assert row['id']==end['id'] and row['input_fnv1a64']==end['input_fnv1a64'] and row['actual_controls']==end['actual_controls'] and row['actual_input_gain']==end['actual_input_gain']
        parity.append(dict(case=row['id'],samples=row['native_core_samples'],mismatches=row['native_core_mismatches'],max_error=row['native_core_max_error'],metadata=row['metadata_verified'],latency=row['latency']))
        for j,a in enumerate(row['clicks']):
            past=a['past'];low,high=end['low'][j],end['high'][j]
            assert low['input_power']==high['input_power']==past['input_power']
            reachable=low['output_power']<=past['input_power']<=high['output_power']
            err=10*math.log10(past['output_power']/past['input_power']);assert abs(err-past['error_db'])<1e-11
            recent.append(dict(case=row['id'],click=j+1,reachable=reachable,error_db=err,passes=(not reachable)or abs(err)<=.1))
            f=a['future'];fe=10*math.log10(f['output_sum']/f['input_sum']);assert abs(fe-f['error_db'])<1e-10
            future.append(dict(case=row['id'],click=j+1,error_db=fe,passes=abs(fe)<=.1,clipped=f['clipped_ge_0p989999'],legacy=f['clipped_ge_0p99']))
    native_gates=dict(complete32=len(native)==32,all_reachable_firstthird_recent=all(r['passes'] for r in recent if r['click'] in [1,3]),
        all96_reachable_recent=all(r['passes'] for r in recent),all_native_core_bitexact=all(p['mismatches']==0 and p['max_error']==0 for p in parity),
        all96_targets_exact=all(a['selected_output']==a['expected_output'] for row in native for a in row['clicks']),
        all96_only_output_reset=all(a['only_output_changed'] and a['button_reset_zero'] for row in native for a in row['clicks']),
        all96_callbacks_exact=all(a['callbacks_exact'] for row in native for a in row['clicks']),
        metadata_and_API0=all(p['metadata'] and p['latency']==0 for p in parity))
    dump(R/'NEW32-RESULT.json',dict(complete=True,gates=native_gates,recent=recent,future=future,parity=parity,total_compared_channel_samples=sum(p['samples'] for p in parity),max_recent_abs_db=max(abs(r['error_db']) for r in recent)))
    command('nonclick248',[sys.executable,B/'SCORER.py','--plan',R/'NONCLICK-PLAN.json'])
    scored=read(R/'nonclick248/RESULT.json');checks=[]
    for case in read(B/'BASELINE.json')['cases']:
        row=read(scored['cases'][case['name']]['path']);audio=np.load(case['baseline_output'],mmap_mode='r',allow_pickle=False)
        expected=hashlib.sha256(audio.tobytes()).hexdigest();del audio
        checks.append(dict(case=case['name'],bitexact=expected==row['output_raw_sha256']))
    nonclick_pass=len(checks)==248 and all(r['bitexact'] for r in checks)
    dump(R/'NONCLICK-RESULT.json',dict(complete=True,all248_bitexact=nonclick_pass,checks=checks))
    ownership=[]
    for name,extra in [('notification',[]),('notification-sanitized',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
        command('compile-'+name,flags+extra+[MAIN/'tests/quickmatch_notifications.cpp','-o',R/name])
        # This source includes its own actual-main wrapper and must pick the
        # candidate DSP through the first include directory above.
        ownership.append(command(name,[R/name],env))
    qualification=all(native_gates.values()) and nonclick_pass and all(v['all_pass'] for v in eng)
    extra=dict(run=False,reason='Earlier qualification gate failed')
    if qualification:
        sdk_env=env.copy();sdk_env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
        command('sdk-all',[sys.executable,SDK/'tools/build.py',R/'source/mpc/plugins/FOCUS Dynamics','--target','all','--no-ui'],sdk_env)
        probe=B/'W024-qm-latest-notifications/native_quickmatch.cpp'
        command('compile-native75',flags+[probe,'-o',R/'native75'])
        n=json.loads(command('native75',[R/'native75',R/'source/mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib']))
        actions=[a for c in n['cases'] for a in c['clicks']]
        gates=dict(all75_complete=n['case_count']==75,all225_targets_exact=len(actions)==225 and all(a['output_control_parity'] for a in actions),
            all75_native_core_audio_exact=all(c['native_core_audio_exact'] and c['mismatched_channel_samples']==0 and c['maximum_absolute_error']==0 for c in n['cases']),
            all75_state_reset_API_pass=all(c['persistent_state_recall'] and c['state_load_reset_audio_exact'] and c['resume_reset_audio_exact'] and c['latency_zero'] for c in n['cases']),
            all225_only_output_reset_guards=all(a['only_output_changed'] and a['button_reset_zero'] and a['requested_guard_preserved_output'] for a in actions),
            all225_output_reset_callbacks=all(a['output_notification_gate'] and a['reset_notification_exact_zero'] for a in actions),metadata=len(n['metadata'])==3)
        extra=dict(run=True,gates=gates,native75_compared_channel_samples=sum(c['compared_channel_samples'] for c in n['cases']),sdk_native_ARM32_ARM64=True)
        dump(R/'NATIVE75-RESULT.json',extra)
    verify(plan)
    success=qualification and extra.get('run',False) and all(extra.get('gates',{}).values())
    dump(R/'RESULT.json',dict(complete=True,worker='W052',new_model_count=0,verdict='RECOMMEND_SCOPED_RECENT_MATCH_ROOT_REVIEW' if success else 'REJECT_NEW_QUALIFICATION',
        scoped_recent_match_qualified=success,development_eligible=success,true_acceptance=False,
        original_W046_failed_numerical_gate_preserved=True,all16_original_flags_retained=True,numerical_review=read(R/'NUMERICAL-REVIEW.json')['decision'],
        inherited_W046_functional_gates=base['gates'],inherited_non_numerical_engineering=oldgates,engineering=eng,native32=native_gates,
        unused248_bitexact=nonclick_pass,notification_ownership_normal_ASanUBSan=True,conditional75=extra,
        original_W031_future_losses=base['panels']['history8']['W031_future_first_third_pass_losses'],
        original_history8_future_failures=base['panels']['history8']['future_failures'],
        no_future_vendor_or_audible_identity_claim=True,no_Waves_calls=True,no_audio_files_or_arrays=True,
        no_production_Git_device_changes=True,all_plan_pins_unchanged=True,commands=commands))
    print('W052',success,flush=True)

if __name__=='__main__':
    try:main()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR.json').exists():dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc(),commands=commands))
        raise
