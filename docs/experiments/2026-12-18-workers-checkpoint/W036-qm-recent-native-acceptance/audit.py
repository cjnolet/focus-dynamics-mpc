from pathlib import Path
import datetime,hashlib,json,math
R=Path(__file__).resolve().parent;B=R.parent;W31=B/'W031-qm-dense-bank-boundary';W24=B/'W024-qm-latest-notifications'
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
count=0
def check(ok,message):
 global count
 count+=1
 assert ok,message

def main():
 plan=read(R/'PLAN-FREEZE.json')
 for p,h in plan['pins'].items():check(sha(p)==h,p)
 for p,h in read(R/'PRIOR-BASELINE-DEPENDENCY-PINS.json')['pins'].items():check(sha(p)==h,p)
 w=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
 check((R/'source'/w).read_text().replace('    friend struct FocusQuickMatchTestAccess;\n','')==(W24/'source'/w).read_text(),'exact wrapper')
 for p in (W31/'candidate/include/focus').glob('*.hpp'):check(sha(p)==sha(R/'source/include/focus'/p.name),'exact header '+p.name)
 es=[json.loads(x) for x in (R/'endpoints32.stdout').read_text().splitlines()]
 ns=[json.loads(x) for x in (R/'native32.stdout').read_text().splitlines()]
 check(len(es)==len(ns)==32,'32')
 recent=[];future=[]
 for e,n,c in zip(es,ns,plan['cases']):
  check(e['id']==n['id']==c['id'],'case order');check(e['input_fnv1a64']==n['input_fnv1a64'],'deterministic generation');check(n['input_rms']<.75,'input RMS');check(n['native_core_mismatches']==0 and n['native_core_max_error']==0,'audio parity');check(n['latency']==0,'API')
  for j,a in enumerate(n['clicks']):
   low,high=e['low'][j],e['high'][j];p=a['past'];check(low['input_power']==high['input_power']==p['input_power'],'same actualtrim input EMA')
   reachable=low['output_power']<=p['input_power']<=high['output_power']
   error=10.*math.log10(p['output_power']/p['input_power']);check(abs(error-p['error_db'])<1e-11,'recent math')
   check(a['selected_output']==a['expected_output'] and -30<=a['selected_output']<=24,'control exact legal');check(a['only_output_changed'] and a['button_reset_zero'] and a['callbacks_exact'],'mutation/callbacks')
   check(a['consume_frame']==(5+2*j)*c['rate'] and a['request_frame']==a['consume_frame']-128,'native causal boundary')
   recent.append(dict(case=n['id'],click=j+1,reachable=reachable,error_db=error,pass_0p1=abs(error)<=.1))
   f=a['future'];err=10.*math.log10(f['output_sum']/f['input_sum']);check(abs(err-f['error_db'])<1e-11,'future sum math');check(f['samples']==2*c['rate'],'future full coverage')
   identity=10.*math.log10(f['output_power']/p['output_power'])-10.*math.log10(f['input_power']/p['input_power']);check(abs((err-error)-identity)<1e-11,'future past identity')
   check(0<=f['clipped_ge_0p99']<=f['clipped_ge_0p989999']<=f['samples'],'clipping bounds')
   future.append(dict(case=n['id'],click=j+1,error_db=err,recent_error_db=error,future_minus_recent_db=err-error,input_power_shift_db=10*math.log10(f['input_power']/p['input_power']),output_power_shift_db=10*math.log10(f['output_power']/p['output_power']),pass_0p1=abs(err)<=.1,clipped_ge_0p989999=f['clipped_ge_0p989999'],clipped_ge_0p99=f['clipped_ge_0p99']))
 prior_future=[];quiet=[];recent_reused=[]
 for file in sorted((W31/'cases').glob('*.json')):
  row=read(file)
  for j,(a,b) in enumerate(zip(row['models']['W026_33']['stream']['future_windows'],row['models']['W031_65']['stream']['future_windows'])):
   ae=10.*math.log10(a['output_sum_squares']/a['input_sum_squares']) if 'output_sum_squares' in a else a['output_minus_input_db']
   be=10.*math.log10(b['output_sum_squares']/b['input_sum_squares']);check(abs(ae-a['output_minus_input_db'])<1e-10 and abs(be-b['output_minus_input_db'])<1e-10,'prior sums')
   prior_future.append(dict(case=row['id'],group=row['group'],click=j+1,W026_error_db=ae,W031_error_db=be,error_difference_db=be-ae,W026_pass=abs(ae)<=.1,W031_pass=abs(be)<=.1,W026_clipped=a['clipped_ge_0p989999'],W031_clipped=b['clipped_ge_0p989999'],clipped_count_difference=b['clipped_ge_0p989999']-a['clipped_ge_0p989999'],W026_legacy=a['clipped_ge_0p99'],W031_legacy=b['clipped_ge_0p99']))
  for j,a in enumerate(row['models']['W031_65']['exact_past']):
   p=a['exact_past_EMA'];error=10.*math.log10(p['raw_output_power']/p['input_power']);check(abs(error-p['raw_output_minus_input_db'])<1e-11,'prior recent raw meter')
   check(a['raw_output_uint32_parity'] and a['API_latency_samples']==0,'prior parity latency')
   recent_reused.append(dict(case=row['id'],group=row['group'],click=j+1,error_db=error,pass_0p1=abs(error)<=.1))
  if row['group']=='known40' and row['case']['category']=='stationary_primary':
   old=read(B/'W026-qm-clipped-counterfactual-bank/functional-cases'/file.name)['models']['E056_ratio']
   for j in [0,2]:
    a,b=old['future_windows'][j],row['models']['W031_65']['stream']['future_windows'][j]
    quiet.append(dict(case=row['id'],click=j+1,E056_error_db=a['output_minus_input_db'],W031_error_db=b['output_minus_input_db'],baseline_pass=a['within_0p1_db'],candidate_pass=b['within_0p1_db'],lost=a['within_0p1_db'] and not b['within_0p1_db']))
 check(len(quiet)==64 and not any(x['lost'] for x in quiet),'quiet no baseline loss')
 strongfail=[x for x in prior_future if x['group']=='strong8' and not x['W031_pass']]
 check(len(strongfail)==5 and sum(x['click'] in [1,3] for x in strongfail)==4,'original future rejection')
 strong_first_third_failures=[x for x in strongfail if x['click'] in [1,3]]
 result=dict(complete=True,reporting_only=True,all_scalar_source_pin_checks_pass=True,checks=count,new_recent=recent,new_future=future,new_first_third_future_failures=[x for x in future if x['click'] in [1,3] and not x['pass_0p1']],prior_all_future_differences=prior_future,prior_exact_recent=recent_reused,prior_strong_five_future_failures=strongfail,prior_strong_four_first_third_future_failures=strong_first_third_failures,quiet_baseline_checks=quiet,general_W031_future_eligibility=False,installed_vendor_button_algorithm_verified=False)
 with (R/'INDEPENDENT-SCALAR-AUDIT.json').open('x') as f:f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
 print('AUDIT',count,'PASS')
if __name__=='__main__':main()
