from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def main():
    plan=json.loads((R/'PLAN-FREEZE.json').read_text());data=json.loads((R/'native.stdout.json').read_text());execution=json.loads((R/'EXECUTION.json').read_text())
    rows=data['cases'];assert execution['returncode']==0
    assert [r['name'] for r in rows]==[r['name'] for r in plan['cases']]
    stationary=[r for r in rows if r['kind']=='stationary'];guards=[r for r in rows if r['kind'] in ['requested_guard','silence']]
    clicks=[dict(case=r['name'],**c) for r in rows for c in r['clicks']]
    primary=[dict(case=r['name'],**c) for r in stationary for c in r['clicks'] if c['click'] in [1,3]]
    changed=[c for c in clicks if c['output_before_db']!=c['output_after_db']]
    pairs=[]
    for r in stationary:
        if r['pattern']!=0:continue
        b=next(t for t in stationary if t['name']==r['name'][:-1]+'1')
        pairs.append(dict(fixed=r['name'],variable=b['name'],hash_equal=r['full_output_fnv1a64']==b['full_output_fnv1a64'],clicked_outputs_equal=[c['output_after_db'] for c in r['clicks']]==[c['output_after_db'] for c in b['clicks']]))
    gate={
      'exact_75_cases_225_clicks':len(rows)==75 and len(clicks)==225,
      'metadata':len(data['metadata'])==3 and all(m['all_ordered_ids_verified'] and m['all_program_names_verified'] and m['state_bytes']==8944 and m['reported_latency']==0 and m['impulse_onset']==0 for m in data['metadata']),
      'native_core_audio_bitexact':all(r['native_core_audio_exact'] for r in rows),
      'clicked_output_core_parity':all(c['output_control_parity'] for c in clicks),
      'only_output_changes_and_button_clears':all(c['only_output_changed'] and c['button_reset_zero'] for c in clicks),
      'state_and_reset':all(r['persistent_state_recall'] and r['state_load_reset_audio_exact'] and r['resume_reset_audio_exact'] for r in rows),
      'latency_zero':all(r['latency_zero'] for r in rows),
      'all_stationary_first_third_within_0p1_db':all(abs(c['output_minus_input_rms_db'])<=.1 for c in primary),
      'fixed_variable_inplace_parity':len(pairs)==24 and all(p['hash_equal'] and p['clicked_outputs_equal'] for p in pairs),
      'requested_mix0_bypass_silence_guards':len(guards)==15 and all(c['requested_guard_preserved_output'] for r in guards for c in r['clicks']),
      'output_host_notifications':all(c['output_notification_gate'] for c in clicks),
    }
    failures=[dict(case=c['case'],click=c['click'],output_before_db=c['output_before_db'],output_after_db=c['output_after_db'],output_notifications=c['output_notifications'],display_updates=c['display_updates']) for c in changed if not c['output_notification_gate']]
    numerical=[dict(case=r['name'],max_error=r['maximum_absolute_error'],mismatched=r['mismatched_channel_samples']) for r in rows if not r['native_core_audio_exact']]
    output=dict(complete=True,worker='W012',verdict='PASS_NATIVE_COMPATIBILITY_REQUIRES_ROOT_FRESH_IDX_ACCEPTANCE' if all(gate.values()) else 'WORKFLOW_OR_ENGINEERING_GATE_FAILURE',development_eligible=all(gate.values()),all_gates_pass=all(gate.values()),gates=gate,case_count=len(rows),stationary_cases=len(stationary),clicks=len(clicks),changed_output_clicks=len(changed),notification_failed_changed_clicks=len(failures),native_core_compared_channel_samples=sum(r['compared_channel_samples'] for r in rows),maximum_native_core_absolute_error=max(r['maximum_absolute_error'] for r in rows),mismatched_channel_samples=sum(r['mismatched_channel_samples'] for r in rows),stationary_first_third_mean_absolute_error_db=sum(abs(c['output_minus_input_rms_db']) for c in primary)/len(primary),stationary_first_third_max_absolute_error_db=max(abs(c['output_minus_input_rms_db']) for c in primary),stationary_first_third_passes=sum(abs(c['output_minus_input_rms_db'])<=.1 for c in primary),stationary_first_third_records=len(primary),output_notification_callbacks=sum(c['output_notifications'] for c in clicks),button_notification_callbacks=sum(c['button_notifications'] for c in clicks),display_callbacks_in_windows=sum(c['display_updates'] for c in clicks),notification_failures=failures,native_core_failures=numerical,partition_pairs=pairs,metadata=data['metadata'],limits=plan['limits'],model_unmodified=True,no_production_git_device_reference_changes=True,no_audio_files_or_corpus=True,plan_sha256=sha(R/'PLAN-FREEZE.json'))
    dump('RESULT.json',output)
    report=f'''# W012: exact W008 actual387-native Quick Match integration\n\n**{output['verdict']}**. This is local native workflow/engineering coverage; no IDX-button or audible identity acceptance. No source model/wrapper edits, production/Git/device changes or new reference loads.\n\nExact W008 eight DSP headers were paired with current-main24b2344's unchanged387-parameter MPC wrapper. The source-only private tree copied no SDK, skins or audio. FQsg/FreqHeads/version505,387 ordered IDs,15 persistent controls,4 programs and names,statev2/8944 bytes and zero API/neutral-impulse onset are verified at44.1/48/96kHz.\n\nThe pre-frozen75 procedural cases contain48 stationary runs (24 paired fixed/out-of-place and irregular/in-place streams),12 strong-limiting diagnostics,12 requested Mix0/Bypass guards and3 silence guards. All use3 actual button clicks at5/7/9s,128-frame trigger blocks and original declared1s measurement windows. Audio lives in512-frame scratch buffers; no audio files or corpus were retained. Each case also restores all15 persistent controls and compares state-load and mains-resume reset processing.\n\nMeasured native/core comparisons: {output['native_core_compared_channel_samples']:,} channel samples; maximum absolute error {output['maximum_native_core_absolute_error']:.17g}; mismatched samples {output['mismatched_channel_samples']}. All225 click Output targets are checked through the SDK's actual normalized/plain roundtrip. Stationary first/third0.1dB passes: {output['stationary_first_third_passes']}/{output['stationary_first_third_records']}; maximum error {output['stationary_first_third_max_absolute_error_db']:.9g}dB. Full per-click results include the strong-limiting diagnostics without clipped-sample omission in native.stdout.json.\n\nOutput notification gate: {output['notification_failed_changed_clicks']}/{output['changed_output_clicks']} changed clicks failed. Actual audioMasterAutomate index0 callbacks in all225 click windows: {output['output_notification_callbacks']}; button callbacks: {output['button_notification_callbacks']}. Background display callbacks: {output['display_callbacks_in_windows']}; no effIdle calls. The unchanged wrapper sets Output and clears Quick Match in process(), but does not notifyHostParameterChanged(Output) or the button. Other callback activity does not establish an Output notification. This measured workflow failure is not waived by waveform or control parity.\n\nGates:\n\n'''+''.join(f'- {name}: {"PASS" if passed else "FAIL"}\n' for name,passed in gate.items())+'''\nNo fallback, wrapper repair or new DSP candidate was attempted. Root can use native_quickmatch.cpp plus prepare.py/freeze_and_run.py as the native build/probe helper. PLAN-FREEZE pins exact source, build, cases, equations and gates before outputs; SOURCE-FREEZE/BUILD/EXECUTION record identity and commands. Fresh IDX button behavior, ARM/hardware CPU, listening and device UI remain untested. W008's separately sealed unused-button248 evidence was not rerun.\n'''
    (R/'REPORT.md').write_text(report)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    source=json.loads((R/'SOURCE-FREEZE.json').read_text())
    for rel,h in source['sourcepins'].items():assert sha(R/'source'/rel)==h,rel
    for p,h in source['sdk_pins'].items():assert sha(p)==h,p
    dump('FINAL-PINS.json',dict(complete=True,sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_frozen_pins_rechecked=True,pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and not any(x in p.parts for x in ['zig-global','zig-local']) and p.name!='FINAL-PINS.json'}))
if __name__=='__main__':main()
