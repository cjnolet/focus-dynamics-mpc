from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, hashlib, json, math
R=Path(__file__).resolve().parent
C=R.parent
sys.path.insert(0,str(C))
from common import read,sha,dump,SOURCE

plan=read(R/'PLAN-FREEZE.json')
result=read(R/'score/RESULT.json')
panel=read(R/'score/PANEL.json')
assert result['complete'] and len(result['cases'])==26 and not result['full248_evaluated']
rows={name:read(value['path']) for name,value in result['cases'].items()}
strict=[];material=[];clips=[];positive=[];baseline_strict=0;zero_flags=0
for name,row in rows.items():
    assert sha(result['cases'][name]['path'])==result['cases'][name]['sha256']
    old,new=row['baseline'],row['candidate']
    for i,(b,c) in enumerate(zip(old['records'],new['records'])):
        baseline_strict+=int(b['strict'])
        zero_flags+=int(c['reference_zero_energy'])
        assert b['reference_zero_energy']==c['reference_zero_energy']
        assert b['relative_rms_defined']==c['relative_rms_defined']
        assert c['strict']==(c['relative_rms']<=1e-4 and c['peak_error']<=1e-4)
        if b['strict'] and not c['strict']:strict.append((name,i))
        if any(c[k]-b[k]>max(.001,.05*b[k])+t for k,t in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((name,i))
        if any(c[k]>b[k] for k in ['absolute_rms','relative_rms','peak_error']):positive.append((name,i))
    for convention,b in old['unexpected_clipped_channel_samples'].items():
        if new['unexpected_clipped_channel_samples'][convention]>b:clips.append((name,convention))
assert strict==[(z['case'],z['record']) for z in result['strict_losses']]
assert material==[(z['case'],z['record']) for z in result['material_regressions']]
assert clips==[(z['case'],z['convention']) for z in result['clipping_count_increases']]
maxMeanDifference=0.
for names,key in [(plan['panel'],'panel_means'),(plan['target_cases'],'target_means')]:
    for version in ['baseline','candidate']:
        for metric in ['absolute_rms','relative_rms','peak_error']:
            actual=math.fsum(rows[n][version]['records'][0][metric] for n in names)/len(names)
            difference=abs(actual-panel[key][version][metric])
            maxMeanDifference=max(maxMeanDifference,difference)
            assert difference<=1e-15
assert not panel['primary_target_pass'] and not panel['regression_gates_pass']
scope=[]
for p in sorted((R/'candidate').rglob('*')):
    if p.is_file():
        relative=p.relative_to(R/'candidate')
        different=sha(p)!=sha(SOURCE/relative)
        assert different==(str(relative)=='include/focus/dynamics.hpp')
        scope.append(dict(path=str(relative),candidate_sha256=sha(p),baseline_sha256=sha(SOURCE/relative),different=different))
for p,h in plan['pins'].items():assert sha(p)==h,p
correction=read(R/'SETUP-CORRECTION-FREEZE.json')
assert sha(R/'run_corrected.py')==correction['corrected_runner_sha256']
dump(R/'SCALAR-AND-SOURCE-AUDIT.json',dict(complete=True,all_pass=True,
    method='Same-worker independent standard-library scalar reducer/gate pass over retained JSON; math.fsum means. No waveform or DSP reimplementation claimed.',
    full_streams=len(rows),all_records=sum(len(v['candidate']['records']) for v in rows.values()),
    baseline_strict_records=baseline_strict,strict_losses=len(strict),material_records=len(material),
    clipping_convention_increases=len(clips),positive_delta_records=len(positive),
    zero_energy_records=zero_flags,max_mean_difference=maxMeanDifference,
    all_failed_decisions_reproduced=True,source_scope=scope))
dump(R/'COVERAGE-NOTE.json',dict(complete=True,
    reason='The PLAN engineering shorthand said fullwet including q2. The frozen canonical q2 actually requests Mix63, so it cannot serve as a fullwet identity check for this structural candidate.',
    gates_unchanged=True,model_unchanged=True,original_q2_retained=True,
    actual_fullwet_coverage='24 synthetic rate/AG/Knee programs and13 original panel streams; all uint32 exact.',
    actual_q2='Original Mix63 program remains in fixed panel: RR0.22060072341445686 to0.35925980424303194; unexpected clipping0 to0. No q2 fullwet identity claim.',
    no_new_counterfactual_outputs=True))
q2=rows['speed-dev-soft-combined-r96000-q2p0']
dump(R/'RESULT.json',dict(complete=True,worker='W065',experiment_count=1,
    verdict='REJECT_FIXED_GEOMETRIC_WEIGHTED_BAND_MIX',scientific_failure=True,setup_failure=False,
    declared_panel_completed=True,development_eligible=False,production_accepted=False,
    primary_target_pass=False,panel_regression_gates_pass=False,
    coverage=result['coverage']|dict(all_records=sum(len(v['candidate']['records']) for v in rows.values()),
        fixed_partial_auto_targets=len(plan['target_cases']),full248=False),
    strict_losses=len(strict),material_regression_records=len(material),
    clipping_increased_cases=len({n for n,_ in clips}),clipping_increased_conventions=len(clips),
    baseline_strict_records=baseline_strict,positive_delta_records=len(positive),zero_energy_records=zero_flags,
    panel_means=panel['panel_means'],target_means=panel['target_means'],
    fullwet_exact=dict(synthetic_programs=24,original_panel_streams=13,all_uint32_exact=True,
        q2_actual_is_partial_mix=True),
    q2=dict(mix=63,baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],
        baseline_clips=q2['baseline']['unexpected_clipped_channel_samples'],candidate_clips=q2['candidate']['unexpected_clipped_channel_samples']),
    engineering=dict(minimal_pass=True,synthetic_contracts=42,api_latency_samples=0,onset_cases=18,
        raw_gain_checks=393216,block_sizes=[1,37,128],rates=[8000,44100,48000,88200,96000,192000]),
    conditional_full248_skipped_reason='Fixed primary target and mandatory panel gates both failed.',
    no_extended_ARM_native_state_UI_CPU_or_listening_after_reject=True,
    source_change='Only lane-local dynamics.hpp; all other8 source files unchanged. Raw compression getters unchanged; no source promotion.',
    allocation_and_latency='16 stack-local effective gains, no new persistent state/FIFO/audio delay/per-sample allocation.16 std::pow calls at partialMix; runtimeCPU/MPC certification not measured.',
    data_policy=dict(new_reference_calls=0,vendor_loads=0,candidate_audio_arrays_saved=0,full_corpus_materialized=False),
    source_pins_unchanged=True,setup_correction='SETUP-CORRECTION-FREEZE.json preserves original runner; exact C reset export replaces nonexistent Python convenience method.',
    coverage_note='COVERAGE-NOTE.json preserves mistaken fullwet-q2 shorthand; canonical q2 is partialMix63 and all original outcomes remain.',
    audit='SCALAR-AND-SOURCE-AUDIT.json',authoritative_common_result='score/RESULT.json',patch='candidate.patch',
    limits='Seen development only; no fresh acceptance or internal-vendor identification. Main QuickMatch bank still assumes old routing. No Git/shared-source/production/UI/device/install changes.'))
ast.parse(Path(__file__).read_text())
json.dumps(read(R/'RESULT.json'),allow_nan=False)
