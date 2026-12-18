from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parent;W24=R.parent/'W024-qm-latest-notifications'
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
new=read(R/'native75.stdout');old=read(W24/'recovery-native-baseline.stdout')
checks=0
def check(x,m):
 global checks
 checks+=1;assert x,m
check(new['case_count']==old['case_count']==75,'cases')
quiet=[];pairs=[];all_future=[]
for n,o in zip(new['cases'],old['cases']):
 check(n['name']==o['name'],'case order')
 check(n['native_core_audio_exact'] and n['maximum_absolute_error']==0 and n['mismatched_channel_samples']==0,'parity')
 check(n['persistent_state_recall'] and n['state_load_reset_audio_exact'] and n['resume_reset_audio_exact'] and n['latency_zero'],'state reset latency')
 for a,b in zip(n['clicks'],o['clicks']):
  check(a['output_control_parity'] and a['only_output_changed'] and a['button_reset_zero'] and a['requested_guard_preserved_output'],'controls')
  check(a['output_notification_gate'] and a['reset_notification_exact_zero'],'notifications')
  if a['output_minus_input_rms_db'] is not None:
   all_future.append(dict(case=n['name'],click=a['click'],baseline_error_db=b['output_minus_input_rms_db'],candidate_error_db=a['output_minus_input_rms_db'],baseline_clipped=b['clipped_channel_samples'],candidate_clipped=a['clipped_channel_samples'],clipping_difference=a['clipped_channel_samples']-b['clipped_channel_samples']))
  if n['kind']=='stationary' and a['click'] in [1,3]:
   quiet.append(dict(case=n['name'],click=a['click'],baseline_error_db=b['output_minus_input_rms_db'],candidate_error_db=a['output_minus_input_rms_db'],baseline_pass=abs(b['output_minus_input_rms_db'])<=.1,candidate_pass=abs(a['output_minus_input_rms_db'])<=.1,lost=abs(b['output_minus_input_rms_db'])<=.1 and abs(a['output_minus_input_rms_db'])>.1))
 if n['kind']=='stationary' and n['pattern']==0:
  pair=next(x for x in new['cases'] if x['name']==n['name'][:-1]+'1')
  check(n['full_output_fnv1a64']==pair['full_output_fnv1a64'],'block/inplace hash')
  check([a['output_after_db'] for a in n['clicks']]==[a['output_after_db'] for a in pair['clicks']],'block/inplace targets')
  pairs.append(dict(fixed=n['name'],irregular_in_place=pair['name'],output_hash_exact=True,targets_exact=True))
check(len(quiet)==96 and not any(x['lost'] for x in quiet),'quiet96 no loss')
check(len(pairs)==24,'pairs24')
meta=new['metadata'];check(len(meta)==3,'metadata3')
for m in meta:
 check(m['parameters']==387 and m['persistent_controls']==15 and m['programs']==4 and m['all_ordered_ids_verified'] and m['all_program_names_verified'],'inventory')
 check(m['uid']=='FQsg' and m['vendor']=='FreqHeads' and m['version']==505 and m['state_version']==2 and m['state_bytes']==8944 and m['reported_latency']==0 and m['impulse_onset']==0,'format')
result=dict(complete=True,all_pass=True,scalar_checks=checks,new_native_run=True,baseline_reused_from_exact_W024_E056_native=True,baseline_path=str(W24/'recovery-native-baseline.stdout'),baseline_sha256=sha(W24/'recovery-native-baseline.stdout'),cases=75,clicks=225,compared_channel_samples=sum(c['compared_channel_samples'] for c in new['cases']),metadata=meta,quiet96=quiet,quiet_baseline_passes=sum(q['baseline_pass'] for q in quiet),quiet_candidate_passes=sum(q['candidate_pass'] for q in quiet),quiet_passes_lost=0,all225_future_records_including_clipping=all_future,block_inplace_pairs=pairs,output_callbacks=sum(a['output_notifications'] for c in new['cases'] for a in c['clicks']),exact_zero_reset_callbacks=sum(a['button_notifications'] for c in new['cases'] for a in c['clicks']),general_W031_future_eligibility=False)
with (R/'NATIVE75-INDEPENDENT-REVIEW.json').open('x') as f:f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('native75 independent review',checks,'PASS')
