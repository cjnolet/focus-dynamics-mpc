"""W026 one fixed 33-node model: casewise scalar-only validation."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,ctypes as ct,datetime,hashlib,importlib.util,json,os,shutil,subprocess,tempfile,traceback
import numpy as np
R=Path(__file__).resolve().parent
B=R.parent
PYTHON=Path('PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python')
F=ct.POINTER(ct.c_float)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(path,v):
 with Path(path).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def verify(pins):
 for p,h in pins.items():assert sha(p)==h,p
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
strong=module(B/'W023-quickmatch-limiting-witness/run.py','w026_readonly_w023')
strong.R=R
class Host(strong.Host):
 def __init__(self,library,rate,controls):
  super().__init__(library,rate,controls)
  self.lib.review_set.argtypes=[ct.c_void_p,F];self.lib.review_set.restype=None
  self.lib.review_bank.argtypes=[ct.c_void_p,ct.POINTER(ct.c_double)];self.lib.review_bank.restype=None
  self.lib.review_authority.argtypes=[ct.c_void_p];self.lib.review_authority.restype=ct.c_int
 def set(self,v):
  a=np.asarray(v,np.float32);self.lib.review_set(self.h,a.ctypes.data_as(F))
 def bank(self):
  a=np.empty(132,np.float64);self.lib.review_bank(self.h,a.ctypes.data_as(ct.POINTER(ct.c_double)))
  return dict(authority=int(self.lib.review_authority(self.h)),virtual_gain=a[:33].tolist(),clipped_power=a[33:66].tolist(),clip_loss=a[66:99].tolist(),gain_target=a[99:].tolist())
def render(model,case,audio):
 rate=case['rate'];host=Host(model['library'],rate,case['controls'])
 events={int(e['frame']):e['changes'] for e in case.get('parameter_events',[])}
 clicks=[5*rate,7*rate,9*rate];bounds=sorted(set([0,len(audio)]+clicks+list(events)))
 windows=[strong.window_state(rate,a,z) for a,z in [(4,5),(6,7),(8,9),(10,11)]]
 l,r=np.empty(128,np.float32),np.empty(128,np.float32);inter=np.empty((128,2),np.float32)
 full,prefix=hashlib.sha256(),hashlib.sha256();actions=[];latencies=set();fullclips=legacyclips=fullsamples=0;fullpeak=0.
 try:
  for start,stop in zip(bounds,bounds[1:]):
   if start in events:
    v=host.controls()
    for k,value in events[start].items():v[int(k)]=value
    host.set(v)
   if start in clicks:
    before=host.controls();stats=host.statistics();bank=host.bank();returned=host.click();after=host.controls();other=np.arange(12)!=3
    actions.append(dict(click=len(actions)+1,frame=start,controls_before=before.tolist(),controls_after=after.tolist(),statistics_before=stats,bank_before=bank,only_output_changed=bool(np.array_equal(before[other].view(np.uint32),after[other].view(np.uint32))),output_finite_and_legal=bool(np.isfinite(after[3]) and -30<=after[3]<=24),return_matches_stored=bool(np.float32(returned).view(np.uint32)==after[3].view(np.uint32))))
   latencies.add(int(host.lib.review_latency(host.h)))
   for at in range(start,stop,128):
    end=min(at+128,stop);n=end-at;l[:n],r[:n]=audio[at:end,0],audio[at:end,1];host.process(l,r,n);inter[:n,0],inter[:n,1]=l[:n],r[:n];y=inter[:n];assert np.isfinite(y).all(),(case['id'],at)
    full.update(y.tobytes())
    if at<5*rate:prefix.update(y[:min(n,5*rate-at)].tobytes())
    yy=y.astype(np.float64);absolute=np.abs(yy);fullclips+=int(np.count_nonzero(absolute>=.989999));legacyclips+=int(np.count_nonzero(absolute>=.99));fullsamples+=y.size;fullpeak=max(fullpeak,float(np.max(absolute)))
    for w in windows:
     a,z=max(at,w['bounds_frames'][0]),min(end,w['bounds_frames'][1])
     if a>=z:continue
     xx=audio[a:z].astype(np.float64);wy=yy[a-at:z-at];w['input_sum_squares']+=float(np.sum(xx*xx));w['output_sum_squares']+=float(np.sum(wy*wy));w['channel_samples']+=int(wy.size);w['clipped_ge_0p989999']+=int(np.count_nonzero(np.abs(wy)>=.989999));w['clipped_ge_0p99']+=int(np.count_nonzero(np.abs(wy)>=.99));w['output_peak']=max(w['output_peak'],float(np.max(np.abs(wy))))
  scored=[strong.finish_window(w) for w in windows]
  return dict(warm_window=scored[0],future_windows=scored[1:],clicks=actions,preclick_raw_sha256=prefix.hexdigest(),full_output_raw_sha256=full.hexdigest(),fullstream_channel_samples=fullsamples,fullstream_clipped_ge_0p989999=fullclips,fullstream_clipped_ge_0p99=legacyclips,fullstream_peak=fullpeak,api_latencies=sorted(latencies),all_audio_finite=True,all_fp_scopes_restored=True,fp_scope_calls=host.scope_calls,audioarrays_retained=False)
 finally:host.close()
def normalize_old(value):
 if 'future_windows' in value:return value
 return dict(future_windows=[dict(output_minus_input_db=w['output_minus_input_db'],within_0p1_db=w['within_0p1_db'],clipped_ge_0p989999=w['ceiling_channel_samples'],output_peak=w['peak']) for w in value['windows']],preclick_raw_sha256=value['preclick_raw_sha256'],full_output_raw_sha256=value['output_raw_sha256'])
def summarize(rows):
 summaries={}
 for group in ['strong8','known_stationary32','known_diagnostic8']:
  panel=[r for r in rows if r['group']==group];summaries[group]={}
  for model in ['E056_ratio','W008_analytic','W026_bank']:
   summaries[group][model]=[dict(click=j+1,cases=len(panel),within_0p1_db=sum(r['models'][model]['future_windows'][j]['within_0p1_db'] for r in panel),mean_absolute_error_db=float(np.mean([abs(r['models'][model]['future_windows'][j]['output_minus_input_db']) for r in panel])),maximum_absolute_error_db=max(abs(r['models'][model]['future_windows'][j]['output_minus_input_db']) for r in panel),clipped_ge_0p989999=sum(r['models'][model]['future_windows'][j]['clipped_ge_0p989999'] for r in panel)) for j in range(3)]
 failures=[];lost=[];degrade=[];clips=[]
 for row in rows:
  for j in range(3):
   new=row['models']['W026_bank']['future_windows'][j]
   detail=dict(case=row['id'],group=row['group'],click=j+1,candidate_db=new['output_minus_input_db'])
   if row['group']!='known_diagnostic8' and j in [0,2] and row['endpoint_bracketed'] and not new['within_0p1_db']:failures.append(detail)
   for oldname in ['E056_ratio','W008_analytic']:
    old=row['models'][oldname]['future_windows'][j]
    if row['group']!='known_diagnostic8' and j in [0,2] and old['within_0p1_db'] and not new['within_0p1_db']:lost.append(detail|dict(baseline=oldname,baseline_db=old['output_minus_input_db']))
    if new['clipped_ge_0p989999']>old['clipped_ge_0p989999']:clips.append(detail|dict(baseline=oldname,old_count=old['clipped_ge_0p989999'],new_count=new['clipped_ge_0p989999']))
   old=row['models']['W008_analytic']['future_windows'][j]
   if row['group']=='known_stationary32' and j in [0,2] and abs(new['output_minus_input_db'])-abs(old['output_minus_input_db'])>.02:degrade.append(detail|dict(W008_db=old['output_minus_input_db']))
 streams=[r['models']['W026_bank'] for r in rows];actions=[a for s in streams for a in s['clicks']]
 gates=dict(complete48=len(rows)==48,all_bracketed_stationary_first_third_within_0p1_db=not failures,no_E056_or_W008_stationary_pass_loss=not lost,no_known_quiet_stationary_degradation_gt0p02_db=not degrade,only_Output_mutations=all(a['only_output_changed'] for a in actions),controls_legal_finite=all(a['output_finite_and_legal'] and a['return_matches_stored'] for a in actions),api_latency_zero=all(s['api_latencies']==[0] for s in streams),paired_preclick_bitexact=all(r['paired_preclick_bitexact'] for r in rows),all_audio_finite=True,all_FP_restored=all(s['all_fp_scopes_restored'] for s in streams),all_temporary_audio_cleaned=all(r['temporary_audio_cleaned'] for r in rows))
 return dict(gates=gates,summaries=summaries,stationary_failures=failures,lost_passes=lost,quiet_degradation=degrade,all_clipping_increases_diagnostic=clips,authority_counts={str(k):sum(a['bank_before']['authority']==k for a in actions) for k in range(5)})
def nonclick():
 p=subprocess.run([str(PYTHON),str(B/'SCORER.py'),'--plan',str(R/'NONCLICK-PLAN.json')],capture_output=True,text=True)
 (R/'nonclick.stdout').write_text(p.stdout);(R/'nonclick.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
 scored=read(R/'nonclick248/RESULT.json');checks=[]
 for case in read(B/'BASELINE.json')['cases']:
  row=read(scored['cases'][case['name']]['path']);accepted=np.load(case['baseline_output'],mmap_mode='r',allow_pickle=False);h=hashlib.sha256(accepted.tobytes()).hexdigest();checks.append(dict(case=case['name'],bitexact=h==row['output_raw_sha256'],baseline=h,candidate=row['output_raw_sha256']));del accepted
 result=dict(complete=True,cases=len(checks),all248_bitexact=len(checks)==248 and all(c['bitexact'] for c in checks),checks=checks);dump(R/'NONCLICK-RESULT.json',result);return result

def main():
 plan=read(R/'PLAN-FREEZE.json');verify(plan['pins']);assert shutil.disk_usage(R).free>=4*1024**3
 dump(R/'EXECUTION.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=sha(R/'PLAN-FREEZE.json'),before_any_processing=True))
 eng={}
 for name in ['engineering','engineering-sanitized']:
  env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';p=subprocess.run([str(R/name),str(R/'decimal-fixtures.txt')],capture_output=True,text=True,env=env);(R/(name+'.stdout')).write_text(p.stdout);(R/(name+'.stderr')).write_text(p.stderr);v=json.loads(p.stdout) if p.stdout else dict(all_pass=False);v.update(returncode=p.returncode);eng[name]=v;print('ENGINEERING',name,p.returncode,flush=True)
 dump(R/'ENGINEERING-RESULT.json',dict(complete=True,programs=eng,all_pass=all(v['all_pass'] and v['returncode']==0 for v in eng.values())))
 # Engineering failures are retained; fixed functional panel still runs unless invalid/nonfinite.
 known={r['id']:r for r in read(B/'W008-quickmatch-signbit/FUNCTIONAL-RESULT.json')['cases']};rows=[];cleanups=[];(R/'functional-cases').mkdir()
 for case in plan['initial_cases']['strong']+plan['initial_cases']['known40']:
  assert shutil.disk_usage(R).free>=4*1024**3
  if case['id'].startswith('strong-'):
   old=read(B/'W023-quickmatch-limiting-witness/functional-cases'/(case['id']+'.json'));group='strong8'
   with tempfile.TemporaryDirectory(prefix='w026-case-') as scratch:
    path=Path(scratch);audio,info=strong.generate(case,scratch);assert info==old['input'];new=render(plan['models']['W026_bank'],case,audio);del audio
   cleaned=not path.exists();models={'E056_ratio':old['models']['E056_ratio'],'W008_analytic':old['models']['W008_signbit_covariance']}
  else:
   old=known[case['id']];group='known_stationary32' if case['category']=='stationary_primary' else 'known_diagnostic8';assert sha(case['input'])==case['input_sha256'];audio=np.load(case['input'],mmap_mode='r',allow_pickle=False);new=render(plan['models']['W026_bank'],case,audio);del audio;cleaned=True;info=dict(input_path=case['input'],input_sha256=case['input_sha256']);models={'E056_ratio':normalize_old(old['models']['A1B0_E056_ratio']),'W008_analytic':normalize_old(old['models']['A1B1_E056_covariance'])}
  models['W026_bank']=new;row=dict(id=case['id'],group=group,controls=case['controls'],input=info,endpoint_bracketed=old['endpoint_bracketed'],models=models,paired_preclick_bitexact=all(m['preclick_raw_sha256']==new['preclick_raw_sha256'] for m in models.values()),temporary_audio_cleaned=cleaned)
  rows.append(row);cleanups.append(dict(case=case['id'],cleaned=cleaned));dump(R/'functional-cases'/(case['id']+'.json'),row);print('FUNCTIONAL',len(rows),case['id'],[w['output_minus_input_db'] for w in new['future_windows']],flush=True)
 functional=summarize(rows);dump(R/'FUNCTIONAL-RESULT.json',dict(complete=True,**functional));dump(R/'TEMPORARY-CLEANUP.json',dict(complete=True,cases=cleanups,all_removed=all(c['cleaned'] for c in cleanups)))
 initial=all(functional['gates'].values()) and all(v['all_pass'] and v['returncode']==0 for v in eng.values());conditional=dict(run=False,reason='Initial functional or engineering gate failed; no248/W02032extension authorized by frozen conditional gate.')
 if initial:
  # Conditional32 uses a separate frozen C++ scalar runner, included before scientific freeze.
  unused=nonclick();p=subprocess.run([str(R/'w020-conditional')],capture_output=True,text=True);(R/'w020.stdout').write_text(p.stdout);(R/'w020.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr;fresh=json.loads(p.stdout);dump(R/'W02032-RESULT.json',fresh);conditional=dict(run=True,unused248=unused['all248_bitexact'],W02032=fresh)
 verify(plan['pins']);eligible=initial and conditional.get('unused248',False) and conditional.get('W02032',{}).get('all_pass',False)
 result=dict(complete=True,worker='W026',verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_ACCEPTANCE' if eligible else 'REJECT_FIXED_COUNTERFACTUAL_BANK',scientific_failure=not all(functional['gates'].values()),setup_failure=False,partial_coverage=False,development_eligible=eligible,true_acceptance=False,one_fixed_model_no_retuning=True,initial_coverage=dict(strong8=8,known_stationary32=32,known_diagnostic8=8,candidate_streams=48,candidate_clicks=144),engineering=eng,functional=functional,conditional=conditional,all_frozen_pins_unchanged=True,audio_arrays_retained=0,all_clipped_samples_included=True,new_reference_calls=0,production_git_device_UI_changes=0,added_audio_FIFO=False,api_latency_samples=0,hardware_CPU_measured=False,installed_IDX_button_algorithm_measured=False)
 dump(R/'RESULT.json',result);print(result['verdict'],flush=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  if not (R/'EXECUTION-ERROR.json').exists():dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
  raise
