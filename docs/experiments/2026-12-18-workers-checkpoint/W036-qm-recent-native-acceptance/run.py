from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,math,os,shutil,subprocess,traceback
R=Path(__file__).resolve().parent;B=R.parent;W31=B/'W031-qm-dense-bank-boundary';W24=B/'W024-qm-latest-notifications';W29=B/'W029-qm-wrapper-independent-regression'
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def verify(pins):
 for p,h in pins.items():assert sha(p)==h,p
commands=[]
def command(name,args,env=None):
 assert shutil.disk_usage(R).free>=4*1024**3
 start=datetime.datetime.now(datetime.timezone.utc).isoformat()
 with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:
  p=subprocess.run([str(a) for a in args],stdout=out,stderr=err,env=env,timeout=1800)
 row=dict(name=name,argv=[str(a) for a in args],returncode=p.returncode,started_utc=start,ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 dump(R/(name+'-EXIT.json'),row);commands.append(row)
 assert p.returncode==0,(name,p.returncode)
 print('COMPLETE',name,flush=True)
def prior_reduce():
 rows=[read(p) for p in sorted((W31/'cases').glob('*.json'))]
 panels={}
 for group in ['kink16','strong8','known40']:
  panel=[r for r in rows if r['group']==group];recent=[];future=[];loss=[];hashes=[]
  for r in panel:
   stream=r['models']['W031_65']['stream']
   for j,f in enumerate(stream['future_windows']):
    computed=10*math.log10(f['output_sum_squares']/f['input_sum_squares']) if 'output_sum_squares' in f else f['output_minus_input_db']
    assert abs(computed-f['output_minus_input_db'])<1e-10
    future.append(dict(case=r['id'],click=j+1,error_db=computed,within_0p1=abs(computed)<=.1,clipped=f['clipped_ge_0p989999'],legacy=f['clipped_ge_0p99'],peak=f['output_peak']))
   for j,past in enumerate(r['models']['W031_65']['exact_past']):
    m=past['exact_past_EMA'];e=10*math.log10(m['raw_output_power']/m['input_power']);assert abs(e-m['raw_output_minus_input_db'])<1e-10
    recent.append(dict(case=r['id'],click=j+1,error_db=e,within_0p1=abs(e)<=.1,parity=past['raw_output_uint32_parity'],latency=past['API_latency_samples']))
   if group=='known40' and r['case']['category']=='stationary_primary':
    old=read(B/'W026-qm-clipped-counterfactual-bank/functional-cases'/(r['id']+'.json'))['models']['E056_ratio']
    for j in [0,2]:
     a,b=old['future_windows'][j],stream['future_windows'][j]
     if a['within_0p1_db'] and not b['within_0p1_db']:loss.append(dict(case=r['id'],click=j+1,old=a['output_minus_input_db'],new=b['output_minus_input_db']))
    hashes.append(dict(case=r['id'],same_hash=stream['full_output_raw_sha256']==r['models']['W026_33']['stream']['full_output_raw_sha256']))
  panels[group]=dict(cases=len(panel),recent=recent,future=future,first_third_recent_failures=[v for v in recent if v['click'] in [1,3] and not v['within_0p1']],future_failures=[v for v in future if not v['within_0p1']],quiet_E056_pass_lost=loss,quiet_hashes=hashes)
 assert [panels[g]['cases'] for g in panels]==[16,8,40]
 assert len(panels['strong8']['future_failures'])==5
 return dict(complete=True,pinned_prior_data_independently_reduced_not_rerendered=True,panels=panels,original_future_eligibility=False,first_third_future_failures=4,cpu_evidence=dict(source=str(W31/'ENGINEERING-RESULT.json'),reported_W031_Mac_ratio=1.3914,not_MPC=True))
def main():
 plan=read(R/'PLAN-FREEZE.json');verify(plan['pins']);ast.parse(Path(__file__).read_text())
 dump(R/'EXECUTION.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=sha(R/'PLAN-FREEZE.json'),before_scientific_outputs=True))
 flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
 command('compile-acceptance',flags+[R/'acceptance.cpp','-o',R/'acceptance'])
 command('endpoints32',[R/'acceptance','endpoints'])
 endpoints=[json.loads(s) for s in (R/'endpoints32.stdout').read_text().splitlines()];assert len(endpoints)==32
 dump(R/'ENDPOINTS-BEFORE-CLICKS.json',dict(complete=True,cases=32,endpoints_stdout_sha256=sha(R/'endpoints32.stdout'),before_any_clickrun=True))
 command('native32',[R/'acceptance','native'])
 rows=[json.loads(s) for s in (R/'native32.stdout').read_text().splitlines()];assert len(rows)==32
 checks=[];failures=[];future=[];parity=[]
 for r,e,c in zip(rows,endpoints,plan['cases']):
  assert r['id']==e['id']==c['id'];assert r['input_fnv1a64']==e['input_fnv1a64'];assert r['actual_controls']==e['actual_controls'];assert r['actual_input_gain']==e['actual_input_gain']
  parity.append(dict(case=r['id'],samples=r['native_core_samples'],mismatches=r['native_core_mismatches'],max_error=r['native_core_max_error'],metadata=r['metadata_verified'],latency=r['latency']))
  for j,a in enumerate(r['clicks']):
   low,high=e['low'][j],e['high'][j];past=a['past'];assert low['input_power']==high['input_power']==past['input_power'];reachable=low['output_power']<=past['input_power']<=high['output_power']
   err=10*math.log10(past['output_power']/past['input_power']);assert abs(err-past['error_db'])<1e-11
   gate=(not reachable)or abs(err)<=.1
   v=dict(case=r['id'],click=j+1,endpoint_reachable=reachable,low_error_db=low['error_db'],high_error_db=high['error_db'],selected_output=a['selected_output'],past_error_db=err,passes=gate)
   checks.append(v)
   if j in [0,2] and not gate:failures.append(v)
   f=a['future'];fe=10*math.log10(f['output_sum']/f['input_sum']);assert abs(fe-f['error_db'])<1e-10
   future.append(dict(case=r['id'],click=j+1,error_db=fe,within_0p1=abs(fe)<=.1,clipped_ge_0p989999=f['clipped_ge_0p989999'],clipped_ge_0p99=f['clipped_ge_0p99'],peak=f['output_peak'],past_to_future_difference_db=fe-err))
 native_gates=dict(all32_complete=len(rows)==32,all32_input_rms_below_0p75=all(r['input_rms']<.75 for r in rows),all64_first_third_reachable=all(v['endpoint_reachable'] for v in checks if v['click'] in [1,3]),all_reachable_first_third_recent_within_0p1=not failures,all_native_core_audio_bitexact=all(v['mismatches']==0 and v['max_error']==0 for v in parity),all96_output_targets_exact=all(a['selected_output']==a['expected_output'] for r in rows for a in r['clicks']),only_output_and_trigger_changed=all(a['only_output_changed'] and a['button_reset_zero'] for r in rows for a in r['clicks']),all96_callbacks_exact=all(a['callbacks_exact'] for r in rows for a in r['clicks']),metadata_and_API0=all(v['metadata'] and v['latency']==0 for v in parity))
 dump(R/'NEW32-RESULT.json',dict(complete=True,gates=native_gates,recent=checks,recent_failures=failures,future=future,future_failures=[v for v in future if not v['within_0p1']],parity=parity,total_native_core_channel_samples=sum(v['samples'] for v in parity),max_recent_abs_db=max(abs(v['past_error_db']) for v in checks),first_third_max_recent_abs_db=max(abs(v['past_error_db']) for v in checks if v['click'] in [1,3])))
 prior=prior_reduce();dump(R/'PRIOR-INDEPENDENT-REDUCTION.json',prior)
 prior_gates=dict(all_DC16_recent_first_third=not prior['panels']['kink16']['first_third_recent_failures'],all_strong8_recent_first_third=not prior['panels']['strong8']['first_third_recent_failures'],no_quiet_E056_first_third_pass_lost=not prior['panels']['known40']['quiet_E056_pass_lost'],all32_quiet_output_hashes_preserved=len(prior['panels']['known40']['quiet_hashes'])==32 and all(v['same_hash'] for v in prior['panels']['known40']['quiet_hashes']))
 conditional=dict(run=False)
 if all(native_gates.values()) and all(prior_gates.values()):
  for variant,opts in [('normal',[]),('asan-ubsan',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
   command('compile-ownership-'+variant,flags+opts+[R/'ownership.cpp','-o',R/('ownership-'+variant)])
   env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
   command('ownership-'+variant,[R/('ownership-'+variant)],env)
   assert not (R/('ownership-'+variant+'.stderr')).read_text()
  env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
  command('sdk-all',[sys.executable,SDK/'tools/build.py',R/'source/mpc/plugins/FOCUS Dynamics','--target','all','--no-ui'],env)
  command('compile-native75',flags+[W24/'native_quickmatch.cpp','-o',R/'native75'])
  command('native75',[R/'native75',R/'source/mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib'])
  n=read(R/'native75.stdout');actions=[a for c in n['cases'] for a in c['clicks']]
  gates=dict(all75_complete=n['case_count']==75,all225_targets_exact=len(actions)==225 and all(a['output_control_parity'] for a in actions),all75_native_core_audio_exact=all(c['native_core_audio_exact'] and c['mismatched_channel_samples']==0 and c['maximum_absolute_error']==0 for c in n['cases']),all75_state_reset_API_pass=all(c['persistent_state_recall'] and c['state_load_reset_audio_exact'] and c['resume_reset_audio_exact'] and c['latency_zero'] for c in n['cases']),all225_only_output_reset_guards=all(a['only_output_changed'] and a['button_reset_zero'] and a['requested_guard_preserved_output'] for a in actions),all225_output_reset_callbacks=all(a['output_notification_gate'] and a['reset_notification_exact_zero'] for a in actions),metadata=len(n['metadata'])==3)
  conditional=dict(run=True,gates=gates,native75_compared_channel_samples=sum(c['compared_channel_samples'] for c in n['cases']),ownership32_normal_ASanUBSan=True,sdk_native_ARM32_ARM64=True)
  dump(R/'CONDITIONAL-ENGINEERING.json',conditional)
 verify(plan['pins']);success=all(native_gates.values()) and all(prior_gates.values()) and conditional.get('run',False) and all(conditional.get('gates',{}).values())
 result=dict(complete=True,worker='W036',verdict='RECOMMEND_SCOPED_RECENT_AB_ACCEPTANCE' if success else 'REJECT_SCOPED_RECENT_AB_ACCEPTANCE',scientific_failure=not(all(native_gates.values())and all(prior_gates.values())),setup_failure=False,partial_coverage=False,scoped_recent_AB_acceptance_recommended=success,true_root_acceptance=False,general_W031_future_eligibility=False,original_future_five_misses_preserved=True,full_sonic_or_vendor_button_identity=False,native_gates=native_gates,prior_gates=prior_gates,conditional=conditional,commands=commands,all_frozen_pins_unchanged=True,no_audio_arrays_or_files_written=True,no_new_reference_calls=True,no_production_Git_device_changes=True,cpu='Reused W031 Mac1.3914x; not measured on MPC')
 dump(R/'RESULT.json',result);print(result['verdict'],flush=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  if not (R/'EXECUTION-ERROR.json').exists():dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc(),commands=commands))
  raise
