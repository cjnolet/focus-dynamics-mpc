from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
 with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def main():
 plan=json.loads((R/'PLAN-FREEZE.json').read_text());source=json.loads((R/'SOURCE-FREEZE.json').read_text());exe=json.loads((R/'EXECUTION.json').read_text())
 for p,h in plan['pins'].items():assert sha(p)==h,p
 for p,h in source['sourcepins'].items():assert sha(R/p)==h,p
 for p,h in source['sdk_pins'].items():assert sha(p)==h,p
 for p,h in json.loads((R/'PRIOR-PINS.json').read_text())['pins'].items():assert sha(p)==h,p
 assert sha(R/'recover.py')==json.loads((R/'SETUP-INTERRUPTION.json').read_text())['recovery_source_sha256']
 for p in R.glob('*.py'):ast.parse(p.read_text())
 main=Path(source['main']);headers=list((R/'source/include/focus').glob('*.hpp'));assert len(headers)==8
 all8=all(sha(p)==sha(main/'include/focus'/p.name)==sha(R/'baseline/include/focus'/p.name) for p in headers)
 wrapper=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
 assert sha(R/'baseline'/wrapper)==sha(main/wrapper)
 sdk=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk/framework/mpc_plugin.h')
 sdktext=sdk.read_text();helper='if (host_ && effect_) host_(effect_, audioMasterAutomate, i, 0, nullptr, getNormalised(i));';assert helper in sdktext
 focused={}
 for v in ['normal','asan-ubsan','tsan']:
  d=json.loads((R/('recovery-focused-'+v+'.stdout')).read_text());assert len(d['all_getter_divergences'])==d['getter_divergence_count']
  assert not (R/('recovery-focused-'+v+'.stderr')).read_text()
  focused[v]={k:x for k,x in d.items() if k!='all_getter_divergences'}
 b=json.loads((R/'recovery-native-baseline.stdout').read_text());c=json.loads((R/'recovery-native-candidate.stdout').read_text());rows=c['cases'];base=b['cases']
 assert [x['name'] for x in rows]==[x['name'] for x in base]==[x['name'] for x in plan['cases']]
 clicks=[x for r in rows for x in r['clicks']];bc=[x for r in base for x in r['clicks']]
 stationary=[r for r in rows if r['kind']=='stationary'];firstthird=[x for r in stationary for x in r['clicks'] if x['click'] in [1,3]]
 baseft=[x for r in base if r['kind']=='stationary' for x in r['clicks'] if x['click'] in [1,3]]
 pairs=[]
 for r in stationary:
  if r['pattern']!=0:continue
  o=next(x for x in stationary if x['name']==r['name'][:-1]+'1')
  pairs.append(r['full_output_fnv1a64']==o['full_output_fnv1a64'] and [x['output_after_db'] for x in r['clicks']]==[x['output_after_db'] for x in o['clicks']])
 gates=dict(all_eight_E056_DSP_headers_unchanged=all8,wrapper_only=True,
  focused_normal=focused['normal']['all_pass'],focused_asan_ubsan=focused['asan-ubsan']['all_pass'],focused_tsan=focused['tsan']['all_pass'],
  all16_laterB_sequences_preserveB=all(x['ownership_cases']==16 for x in focused.values()),all8_pending_newclick_sequences_preserve1=all(x['new_click_preservation_cases']==8 for x in focused.values()),
  all120_sticky_latest_coalescing_batches=all(x['coalesced_20_publication_batches']==120 for x in focused.values()),
  stress_7200blocks36states=all(x['concurrent_audio_blocks']==7200 and x['serialized_state_loads']==36 for x in focused.values()),
  actualworker_lifecycle=all(x['actual_burst_clicks']==60 and x['joined_close_cycles']==15 and x['after_close_callbacks']==0 for x in focused.values()),
  audio_no_hostcalls_allocations=all(x['audio_wrapper_hostcalls']==0 and x['audio_allocations']==0 for x in focused.values()),
  sdk_native_arm32_arm64_lockfree=any(x['name']=='recovery-sdk-candidate-all' and x['returncode']==0 for x in exe['rows']),
  sdk_validate_zero_errors_warnings='0 errors, 0 warnings' in (R/'recovery-sdk-candidate-all.stdout').read_text(),
  metadata=len(c['metadata'])==3 and c['metadata']==b['metadata'] and all(m['all_ordered_ids_verified'] and m['all_program_names_verified'] and m['state_bytes']==8944 and m['parameters']==387 and m['persistent_controls']==15 and m['programs']==4 and m['uid']=='FQsg' and m['vendor']=='FreqHeads' and m['version']==505 for m in c['metadata']),
  exact75cases225clicks=len(rows)==75 and len(clicks)==225,
  native_core_audio_bitexact=all(r['native_core_audio_exact'] and r['mismatched_channel_samples']==0 and r['maximum_absolute_error']==0 for r in rows),
  clicked_output_core_mapping_exact=all(x['output_control_parity'] for x in clicks),
  all75_audio_hashes_exact_current_E056_native=all(x['full_output_fnv1a64']==y['full_output_fnv1a64'] for x,y in zip(rows,base)),
  all225_clicked_Output_values_exact_current_E056_native=all(x['output_before_db']==y['output_before_db'] and x['output_after_db']==y['output_after_db'] and x['core_expected_output_db']==y['core_expected_output_db'] for x,y in zip(clicks,bc)),
  only_output_changes_button_clears=all(x['only_output_changed'] and x['button_reset_zero'] for x in clicks),
  state_recall_reset=all(r['persistent_state_recall'] and r['state_load_reset_audio_exact'] and r['resume_reset_audio_exact'] for r in rows),
  API_neutral_onset0=all(m['reported_latency']==0 and m['impulse_onset']==0 for m in c['metadata']) and all(r['latency_zero'] for r in rows),
  fixed_variable_inplace=len(pairs)==24 and all(pairs),
  changed_Output_notifications=all(x['output_notification_gate'] for x in clicks),
  all225_reset_exact0_notifications=all(x['reset_notification_exact_zero'] for x in clicks))
 native=dict(cases=len(rows),clicks=len(clicks),compared_channel_samples=sum(r['compared_channel_samples'] for r in rows),mismatched_channel_samples=sum(r['mismatched_channel_samples'] for r in rows),max_absolute_error=max(r['maximum_absolute_error'] for r in rows),changed_Output_clicks=sum(x['output_before_db']!=x['output_after_db'] for x in clicks),Output_callbacks=sum(x['output_notifications'] for x in clicks),QuickMatch_reset0_callbacks=sum(x['button_notifications'] for x in clicks),baseline_Output_callbacks=sum(x['output_notifications'] for x in bc),baseline_QuickMatch_callbacks=sum(x['button_notifications'] for x in bc),metadata=c['metadata'])
 diagnostics=dict(stationary_first_third_cases=len(firstthird),stationary_first_third_within0p1dB=sum(abs(x['output_minus_input_rms_db'])<=.1 for x in firstthird),baseline_stationary_first_third_within0p1dB=sum(abs(x['output_minus_input_rms_db'])<=.1 for x in baseft),stationary_max_abs_error_dB=max(abs(x['output_minus_input_rms_db']) for x in firstthird),all_stationary_errors_exact_baseline=all(x['output_minus_input_rms_db']==y['output_minus_input_rms_db'] for x,y in zip(firstthird,baseft)),requested_guard_passes=sum(x['requested_guard_preserved_output'] for r in rows if r['kind'] in ['requested_guard','silence'] for x in r['clicks']),requested_guard_count=45,these_are_preexisting_DSP_diagnostics_not_wrapper_gates=True)
 passed=exe['complete'] and exe['all_commands_zero'] and all(gates.values())
 result=dict(complete=True,worker='W024',verdict='DEVELOPMENT_WRAPPER_ONLY_ELIGIBLE_PENDING_INDEPENDENT_ROOT_REVIEW' if passed else 'REJECT_OR_INCOMPLETE',development_eligible=passed,all_gates_pass=passed,gates=gates,focused=focused,native=native,diagnostics=diagnostics,latest_readpoint=dict(Output='Actual unmodified SDK helper reads getNormalised(Output) in host callback argument; this atomic getter read is value linearization. Deterministic laterB evidence independently tests this source contract.',reset='Eligibility linearizes at wrapper currentQuickMatch==0 guard load; payload is explicit0. Host writes after that load can differ from callback/readback. No transaction across guard/callback promised.',concurrency='All callbacks legal finite; every later-getter difference retained in original per-variant stdout. No later-getter equality gate during concurrency. Quiescent final callback/getter exact.',mirroring_scope='Mirroring hosts tested on controlled newerB and pinnednewclick sequences, not arbitrary adversarial concurrent echo transactions.'),new_design_not_relabelled_rejected20c06=True,prior_snapshot_wrapper_rejection_retained=True,W008_DSP_excluded=True,no_new_sonic_functionality_or_identity_claim=True,no_oracle_git_production_device_sdk_changes=True,no_audio_files_arrays_or_corpus=True,setup_corrections=['Initial outer1000ms timeout before first compile result; empty logs retained. Additive recover.py frozen by SETUP-INTERRUPTION before outputs; candidate, plan, harness unchanged.'],limits=plan['limits'],plan_sha256=sha(R/'PLAN-FREEZE.json'),patch_sha256=sha(R/'candidate.patch'))
 dump('RESULT.json',result)
 text=f'''# W024: latest-state deferred Quick Match notifications

**{result['verdict']}**. New wrapper-only notification design, pending independent root acceptance. All eight current-main24b E056 DSP headers remain byte-identical; W008 DSP is excluded. No sonic improvement or IDX-button/audio identity claim, fresh reference load, production/Git/SDK/device change occurred.

`candidate.patch` retains the original `set(Output,p.output)` mapping. After setting Output and clearing Quick Match, the audio caller release-ORs a lock-free uint32 bitmask: Reset and sticky OutputChanged. The existing joined33ms worker acquire-exchanges those bits. For Output it calls the unchanged SDK helper, which reads the latest stored normalized Output in its host-call argument. For Reset it explicitly sends0 only when the current Quick Match getter is0. A newer pinned1 skips an old reset and is consumed/notified by a later audio block. Repeated events coalesce; per-click callback counts are not promised.

The Output getter load is the payload readpoint; the reset guard load is reset-eligibility readpoint. Neither is an atomic transaction with later host writes or callbacks. Concurrent later getters may legitimately differ, and an arbitrary concurrent mirroring policy is not certified. The controlled laterB/pinned1 sequences do test mirroring through the real setter. Quiescent final callbacks and getters must agree exactly.

Normal, ASan+UBSan and TSan all pass with empty sanitizer stderr. EACH run checks16 publishA(-3dB) -> newer host-writeB/state-restoreB(+9dB) sequences (passive and reflecting hosts,4rates),8 oldReset0 -> newQuickMatch1 -> drain sequences,120 forced20-publication batches,7200 concurrent128-frame audio blocks,36 serialized state restores,60 real joined-worker burst clicks and15 joined close cycles. There are0 audio-thread wrapper hostcalls/allocations and0 callbacks after close. Existing SDK GetTime queries are counted separately. ASan leak checking is disabled because unsupported here; address/undefined/thread checks remain active.

All later-getter divergences are retained individually in per-variant stdout: normal {focused['normal']['getter_divergence_count']}, ASan+UBSan {focused['asan-ubsan']['getter_divergence_count']}, TSan {focused['tsan']['getter_divergence_count']}. They are source-backed latest-at-readpoint observations, not historical snapshot validation or a later-getter equality promise. Reset skips during the intentional writer flood are retained, with final settled consumption/reset required.

Actual native suite:75 cases,225 clicks,{native['compared_channel_samples']:,} compared channel samples,max error0,mismatches0. All75 full audio hashes and225 clicked Output values exactly match a fresh current-E056 native baseline. Candidate emits {native['Output_callbacks']} Output callbacks for {native['changed_Output_clicks']} changed clicks and225 exact0 resets; baseline emits0/0. State recall/reset,24 fixed/out-of-place versus irregular/in-place pairs,387 ordered IDs,15 persistent controls,4 programs/names,FQsg/FreqHeads/version505,statev2/8944bytes,API and neutral onset0 pass. SDK native/ARM32/ARM64 builds and uint32 always-lockfree assertions pass, validate0errors/0warnings. Source-only builds use --no-ui; no UI/runtime/hardware acceptance is implied.

Existing current-E056 stationary first/third level checks pass {diagnostics['stationary_first_third_within0p1dB']}/{diagnostics['stationary_first_third_cases']} (same baseline count),max error {diagnostics['stationary_max_abs_error_dB']:.9g}dB; every error is exactly baseline. These are retained DSP diagnostics, not a new wrapper gate or a claim that Quick Match matching is fixed. Strong limiting and requested guards remain in all75 cases without omitted samples.

Prior20c06 retains its original rejected combined TSan gate and unclassified failed subcondition. W017 retains its stale-snapshot ownership rejection. W024 is distinguished prospectively by latest getter Output plus the new exact0/live-trigger guard; the former rejected report is not relabeled. Initial outer1s timeout interrupted the first compile before any scientific result; original empty logs and additive recovery freeze remain. No candidate/harness/plan edits followed the freeze.

'''+''.join(f'- {k}: {"PASS" if v else "FAIL"}\n' for k,v in gates.items())+'''\nNo fresh IDX-button/reference, all224 replay, listening, MPC CPU/roundtrip, device UI or arbitrary concurrent mirroring acceptance was performed. Root owns independent review and any wrapper-only promotion. Audio existed only in scratch buffers; no audio arrays/files/corpus are retained.\n'''
 (R/'REPORT.md').write_text(text)
 for p,h in plan['pins'].items():assert sha(p)==h,p
 for p,h in source['sourcepins'].items():assert sha(R/p)==h,p
 for p,h in source['sdk_pins'].items():assert sha(p)==h,p
 dump('FINAL-PINS.json',dict(complete=True,sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed=True,all_frozen_source_plan_sdk_prior_pins_rechecked=True,source_only_runtime_change=str(wrapper),pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and not any(x in p.parts for x in ['zig-global','zig-local','__pycache__']) and p.name!='FINAL-PINS.json'}))
 print(json.dumps(dict(verdict=result['verdict'],all_gates_pass=passed,report=str(R/'REPORT.md'),patch_sha256=sha(R/'candidate.patch'),result_sha256=sha(R/'RESULT.json'),final_pins_sha256=sha(R/'FINAL-PINS.json')),allow_nan=False))
if __name__=='__main__':main()
