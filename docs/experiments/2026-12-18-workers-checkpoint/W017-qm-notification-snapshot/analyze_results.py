from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def main():
    plan=json.loads((R/'PLAN-FREEZE.json').read_text())
    execution=json.loads((R/'EXECUTION-CORRECTED.json').read_text())
    complete=execution.get('all_commands_zero',False)
    focused={v:json.loads((R/('corrected-focused-'+v+'.stdout')).read_text()) for v in ['normal','asan-ubsan','tsan'] if (R/('corrected-focused-'+v+'-EXIT.json')).exists() and json.loads((R/('corrected-focused-'+v+'-EXIT.json')).read_text())['returncode']==0}
    for variant in focused:
        assert not (R/('corrected-focused-'+variant+'.stderr')).read_text()
    gates={'focused_normal':focused.get('normal',{}).get('all_pass',False),'focused_asan_ubsan':focused.get('asan-ubsan',{}).get('all_pass',False),'focused_tsan':focused.get('tsan',{}).get('all_pass',False),'native_arm32_arm64_build':any(x['name']=='corrected-sdk-build-all' and x['returncode']==0 for x in execution['rows'])}
    native_summary=None
    if complete:
        data=json.loads((R/'corrected-native.stdout').read_text());rows=data['cases']
        prior=json.loads((R.parent/'W012-quickmatch-native/native.stdout.json').read_text())
        assert [r['name'] for r in rows]==[r['name'] for r in plan['cases']]==[r['name'] for r in prior['cases']]
        stationary=[r for r in rows if r['kind']=='stationary'];guard_rows=[r for r in rows if r['kind'] in ['requested_guard','silence']]
        clicks=[dict(case=r['name'],**c) for r in rows for c in r['clicks']]
        primary=[c for r in stationary for c in r['clicks'] if c['click'] in [1,3]]
        pairs=[]
        for row in stationary:
            if row['pattern']!=0:continue
            other=next(x for x in stationary if x['name']==row['name'][:-1]+'1')
            pairs.append(row['full_output_fnv1a64']==other['full_output_fnv1a64'] and [c['output_after_db'] for c in row['clicks']]==[c['output_after_db'] for c in other['clicks']])
        gates.update(exact_75_cases_225_clicks=len(rows)==75 and len(clicks)==225,
          metadata=len(data['metadata'])==3 and all(m['all_ordered_ids_verified'] and m['all_program_names_verified'] and m['state_bytes']==8944 and m['reported_latency']==0 and m['impulse_onset']==0 for m in data['metadata']),
          native_core_audio_bitexact=all(r['native_core_audio_exact'] for r in rows),
          clicked_output_core_parity=all(c['output_control_parity'] for c in clicks),
          only_output_changes_and_button_clears=all(c['only_output_changed'] and c['button_reset_zero'] for c in clicks),
          state_and_reset=all(r['persistent_state_recall'] and r['state_load_reset_audio_exact'] and r['resume_reset_audio_exact'] for r in rows),
          latency_zero=all(r['latency_zero'] for r in rows),
          all_stationary_first_third_within_0p1_db=all(abs(c['output_minus_input_rms_db'])<=.1 for c in primary),
          fixed_variable_inplace_parity=len(pairs)==24 and all(pairs),
          requested_mix0_bypass_silence_guards=len(guard_rows)==15 and all(c['requested_guard_preserved_output'] for r in guard_rows for c in r['clicks']),
          output_host_notifications=all(c['output_notification_gate'] for c in clicks),
          quick_match_reset_exact_zero_notifications=all(c['reset_notification_exact_zero'] for c in clicks),
          all75_hashes_unchanged_vs_W012=all(a['full_output_fnv1a64']==b['full_output_fnv1a64'] for a,b in zip(rows,prior['cases'])))
        native_summary=dict(case_count=len(rows),clicks=len(clicks),changed_output_clicks=sum(c['output_before_db']!=c['output_after_db'] for c in clicks),native_core_compared_channel_samples=sum(r['compared_channel_samples'] for r in rows),maximum_native_core_absolute_error=max(r['maximum_absolute_error'] for r in rows),mismatched_channel_samples=sum(r['mismatched_channel_samples'] for r in rows),Output_callbacks=sum(c['output_notifications'] for c in clicks),QuickMatch_callbacks=sum(c['button_notifications'] for c in clicks),reset_exact_zero_callbacks=sum(c['reset_notification_exact_zero'] for c in clicks),stationary_first_third_passes=sum(abs(c['output_minus_input_rms_db'])<=.1 for c in primary),stationary_first_third_count=len(primary),stationary_first_third_max_absolute_error_db=max(abs(c['output_minus_input_rms_db']) for c in primary),metadata=data['metadata'])
    passed=complete and all(gates.values())
    result=dict(complete=True,worker='W017',verdict='DEVELOPMENT_WORKFLOW_ENGINEERING_QUALIFIER_REQUIRES_ROOT_REVIEW' if passed else 'WORKFLOW_OR_ENGINEERING_GATE_FAILURE',development_eligible=passed,all_gates_pass=passed,scientific_scope='No sonic improvement or fresh IDX-button equality claimed; W008 DSP reused exactly.',gates=gates,focused=focused,native=native_summary,source_model_unmodified=True,no_production_git_device_waves_reference_changes=True,no_candidate_audio_files_or_corpus=True,prior_bitset_candidate_original_tsan_failure_retained=True,prior_failure_scope='prior06 exact failed subcondition unclassified; W017 is a distinct source algorithm with predeclared event-snapshot semantics, not a waiver or rerun relabel.',setup_corrections=['Outer1000ms timeout interrupted original compile; unchanged rerun preserved in SETUP-INTERRUPTION.json.','Original focused host returned1 for unsupported GetTime causing SIGSEGV/ASan null-page access; fixed test-only callback returns0. Existing SDK transport queries separated from zero wrapper audio-host-call gate. Original helper/logs preserved.'],limits=plan['limits'],plan_sha256=sha(R/'PLAN-FREEZE.json'),source_freeze_sha256=sha(R/'SOURCE-FREEZE.json'))
    dump('RESULT.json',result)
    n=native_summary or {}
    report=f'''# W017: deferred Quick Match value snapshot notifications

**{result['verdict']}**. This is a NEW fixed wrapper algorithm and a local workflow/engineering qualifier, pending root review. No sonic model change, fresh IDX-button/audio identity claim, production edit, Git mutation, device action or Waves/reference load occurred.

Exact W008 eight headers are paired with currentmain24b2344's actual387 wrapper. `candidate.patch` changes only the wrapper. UID FQsg, FreqHeads, version505,387 ordered IDs,15 persistent controls,4 programs/names,statev2/8944bytes and reported/neutral-onset0latency are checked by the actual native suite. Hand-authored UI source is untouched; no UI runtime or hardware test is claimed.

The one new lock-free uint64 mailbox packs latest normalized Output float bits plus pending reset and sticky Output-changed flags. After changing Output and clearing Quick Match, the audio caller CAS-publishes the snapshot. The existing joined33ms worker acquire-exchanges it and explicitly supplies that saved value to `audioMasterAutomate`, then supplies exact0 for Quick Match. The SDK's current helper always reads a getter; its public host/effect ABI is used directly and is pinned. SDK code is unmodified. The CAS is lock-free and may retry; no wait-free bound is claimed.

Coalescing was frozen before outputs: the latest click wins for the saved value; an earlier undrained Output change remains sticky through later unchanged clicks. A drained batch emits one reset0 and Output iff that sticky flag is set. There is no per-click notification-count promise. Callback values describe historical click events; concurrent later host parameter writes or state loads need not agree with a subsequent getter. The quiescent final real click must agree with final getters/reset0. Pending events may be discarded at close, and normal host lifetime rules still apply.

Focused normal, ASan+UBSan and TSan results are in RESULT.json. Each completing run covers120 forced20-publication batches,3 unchanged-only batches,7200 actual128frame blocks with concurrent Priority/Output/QuickMatch writes,36 serialized state restores,60 actual joined-worker burst clicks and15 joined close cycles. Every tested callback is compared exactly to its dequeued/published snapshot and reset0; current-getter differences are retained as diagnostics. The white-box concurrent stress stops the original worker and invokes the exact same drain method on an owned background thread so the returned mailbox snapshot is observable. The actual-burst and75-case native tests use the real existing worker. All have zero wrapper host calls/allocations in process and zero callbacks after close; existing SDK GetTime transport queries are separately counted. ASan leak detection is disabled because unsupported in this environment; memory/undefined/thread checking remain active.

Actual native coverage: {n.get('case_count',0)} cases, {n.get('clicks',0)} clicks, {n.get('native_core_compared_channel_samples',0):,} native/core channel samples; max error {n.get('maximum_native_core_absolute_error','unavailable')}; mismatches {n.get('mismatched_channel_samples','unavailable')}. Output callbacks: {n.get('Output_callbacks',0)}, changed clicks: {n.get('changed_output_clicks',0)}; reset callbacks: {n.get('QuickMatch_callbacks',0)} with exact zero for {n.get('reset_exact_zero_callbacks',0)} click windows. All75 stream hashes are required unchanged versus W012. The unchanged48 stationary cases retain96 first/third <=0.1dB checks. Strong limiting and guards retain the W012 protocol and no clipped-sample omission. Audio exists only in scratch memory, with no audio corpus saved.

The original parallel20c/06 bitset/current-getter candidate remains rejected under its original TSan combined gate; exact failed subcondition remains unclassified. Its unchanged original report, patch, stdout/stderr and freezes are pinned in PRIOR-FAILURE-PINS.json. W017 neither erases that failure nor relabels its source. W017 establishes different prospective snapshot-event semantics.

Two W017 setup mistakes are preserved: an outer1000ms timeout interrupted the first compile; then the owned focused host returned1 for unsupported GetTime, causing a diagnosed SDK null-page dereference. Original source/logs and additive correction freezes remain. The candidate source never changed after PLAN-FREEZE. The corrected fixture returns0 and distinguishes existing transport queries from wrapper notifications; no snapshot/reset/coalescing predicate was weakened.

'''+''.join(f'- {key}: {"PASS" if value else "FAIL"}\n' for key,value in gates.items())+'''\nNo new all224/248 replay, fresh IDX-button acceptance, listening, MPC CPU/roundtrip or device/UI acceptance was performed. Root owns integration, promotion and fresh acceptance. Native/ARM32/ARM64 build results only establish compilation/SDK validation; source-only builds use --no-ui.\n'''
    (R/'REPORT.md').write_text(report)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    source=json.loads((R/'SOURCE-FREEZE.json').read_text())
    for rel,h in source['sourcepins'].items():assert sha(R/'source'/rel)==h,rel
    for p,h in source['sdk_pins'].items():assert sha(p)==h,p
    for p,h in json.loads((R/'PRIOR-FAILURE-PINS.json').read_text())['pins'].items():assert sha(p)==h,p
    dump('FINAL-PINS.json',dict(complete=True,sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_original_plan_candidate_sdk_prior_pins_rechecked=True,pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and not any(x in p.parts for x in ['zig-global','zig-local']) and p.name!='FINAL-PINS.json'}))
if __name__=='__main__':main()
