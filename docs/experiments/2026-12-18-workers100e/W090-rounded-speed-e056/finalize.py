"""Post-run source/pin and scalar-only reporting audit; no render/model changes."""
from pathlib import Path
import ast, collections, datetime, hashlib, json, math, sys
sys.dont_write_bytecode=True
import numpy as np
L=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x')as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
ast.parse(Path(__file__).read_text())
plan=read(L/'PLAN-FREEZE.json');science=read(L/'science/RESULT.json');panel=read(L/'science/PANEL.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
B=read(L.parent/'BASELINE.json');by={c['name']:c for c in B['cases']}
rows={n:read(v['path'])for n,v in science['cases'].items()}
assert list(rows)==plan['panel'] and len(rows)==44
losses=[];material=[];clips=[];positive=[];integer=[];means={};case_failures=collections.Counter()
for name,row in rows.items():
    c=by[name]
    assert sha(science['cases'][name]['path'])==science['cases'][name]['sha256']
    for i,(a,z)in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
        assert z['strict']==(z['relative_rms']<=1e-4 and z['peak_error']<=1e-4)
        if a['strict']and not z['strict']:losses.append((name,i))
        if any(z[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):
            material.append((name,i));case_failures[name]+=1
        if any(z[k]>a[k]for k in ['absolute_rms','relative_rms','peak_error']):
            positive.append(dict(case=name,record=i,window={k:z.get(k)for k in ['kind','label','bounds','quantity']},baseline={k:a[k]for k in ['absolute_rms','relative_rms','peak_error']},candidate={k:z[k]for k in ['absolute_rms','relative_rms','peak_error']}))
    for key,num in row['baseline']['unexpected_clipped_channel_samples'].items():
        if row['candidate']['unexpected_clipped_channel_samples'][key]>num:clips.append((name,key))
    if all(float(p['speed']).is_integer()for p in c['process_controls']):
        y=np.load(c['baseline_output'],allow_pickle=False)
        same=hashlib.sha256(y.tobytes()).hexdigest()==row['output_raw_sha256']
        assert same,name
        integer.append(dict(case=name,actual_candidate_hash_equals_cached_baseline=True))
        del y
assert len(losses)==len(science['strict_losses'])==0
assert len(material)==len(science['material_regressions'])==64
assert len(clips)==len(science['clipping_count_increases'])==0
for label,names in [('target26',plan['target_cases']),('panel44',plan['panel'])]:
    means[label]={v:{k:math.fsum(rows[n][v]['records'][0][k]for n in names)/len(names)for k in ['absolute_rms','relative_rms','peak_error']}for v in ['baseline','candidate']}
    old=panel['target_means'if label=='target26'else'panel_means']
    for v in ['baseline','candidate']:
        for k in old[v]:assert abs(means[label][v][k]-old[v][k])<=1e-15
dump(L/'SCALAR-REPORT-AUDIT.json',dict(complete=True,second_implementation_not_independent_reviewer=True,all_case_guards_recomputed=True,mean_reducer='math.fsum; no reference or candidate audio rendered',means=means,strict_losses=len(losses),material_records=len(material),clipping_count_increases=len(clips),integer_full_outputs=len(integer),integer_streams=integer,material_cases=dict(case_failures),all_original_plan_pins_unchanged=True))
dump(L/'POSITIVE-DELTAS.json',dict(complete=True,records=positive,count=len(positive)))
eng=read(L/'MINIMAL-ENGINEERING.json');base=read(L/'BASELINE26-PREFLIGHT.json');coeff=read(L/'INTEGER-DOMAIN.json')
assert eng['all_pass']and base['bitexact']and base['scalar_exact']and coeff['failures']==0
patch=L/'candidate.patch'
result=dict(complete=True,worker='W090-rounded-speed-e056',verdict='REJECT_PROSPECTIVE_TEST',scientific_failure=True,setup_failure=False,setup_correction='Retained pre-freeze missing-libc++-include error; explicit SDK include path fixed setup before freeze.',development_eligible=False,true_acceptance=False,
    plan_sha256=sha(L/'PLAN-FREEZE.json'),model='Exact historical nearest_public_normalized attack AND release integer-ms table indices on accepted E056 shelf',
    source_epoch=plan['baseline_epoch'],candidate_patch=str(patch),candidate_patch_sha256=sha(patch),
    primary_target_pass=False,panel_regression_gates_pass=False,primary_target=plan['target'],target_means=panel['target_means'],panel_means=panel['panel_means'],
    strict_losses=science['strict_losses'],material_regressions=science['material_regressions'],material_case_counts=dict(case_failures),clipping_count_increases=science['clipping_count_increases'],invalid_cases=science['invalid_cases'],positive_delta_records=len(positive),
    coverage=dict(full_streams=44,original_named_records=science['coverage']['original_named'],supplemental_prefix_aliases=2,total_scalar_records=44+science['coverage']['original_named']+2,target_streams=26,target_original_named_records=156,baseline_rerendered_exact_streams=26,baseline_exact_records=base['records'],integer_full_outputs_bitexact=len(integer),full248_evaluated=False,unmeasured_full_streams=204),
    engineering=dict(integer_coefficient_comparisons=coeff['integer_coefficient_comparisons'],domain_speed_checks=coeff['domain_speed_checks'],physical_cache_checks=coeff['physical_cache_checks'],failures=coeff['failures'],synthetic_block_reset_comparisons=len(eng['checks']),onset_checks=len(eng['onsets']),reported_latency_samples=0,added_signal_onset_samples=0,hidden_CAPI_exports=5,all_pass=True),
    stop_reason='Fixed44 veto: primaryABS/RR/peak and panelmeans worsen;64 material records. No fallback or conditional248.',
    unevaluated_groups=science['unevaluated_groups'],reference_calls=0,saved_candidate_audio_arrays=0,production_source_or_Git_or_device_changes=False,
    preserved_history='Both old main14090 nearest laws remain rejected with3new101302-sample clipbursts. Current E056 removes those bursts on covered streams but does not qualify rounding.',
    limitations='All seen development. No fresh reference, actual387 native, ARM, state/UI, hardwareCPU or listening acceptance. API/first-signal latency0 does not describe causal envelope/filter phase. Public precision does not identify universal exact-half tie semantics or every fractional release range.',
    future_integration_warning='Never transplant this epoch header over root main a880: root5315QuickMatchguard/bank mustremain. This candidate is rejected; retain patch only as research.')
dump(L/'RESULT.json',result)
tm=panel['target_means'];pm=panel['panel_means']
lines=['# W090: both envelope coefficients rounded on E056','',
       '**Rejected.** The exact historical `nearest_public_normalized` law was applied to both attack and release table selection on the accepted E056 shelf. The fixed26 Speed target plus default19 union completed44 streams; the candidate failed the primary target and protected regression gates. No fallback or full248 run followed.','',
       '| Mean over26 Speed streams | Baseline E056 | Candidate |', '| --- | ---: | ---: |']
for k in ['absolute_rms','relative_rms','peak_error']:lines.append(f'| {k} | {tm["baseline"][k]:.12g} | {tm["candidate"][k]:.12g} |')
lines+=['',f'The predeclared target required at least1% improvement in both ABS and RR, with nonincreasing peak. There are64 material records across{len(case_failures)} streams, zero strict losses, zero unexpected clipping-count increases at either0.989999 or0.99, and zero invalid streams. Aliases remain counted as original records, rather than independent physical failures. All{len(positive)} positive-delta records are retained in `POSITIVE-DELTAS.json`.', '',
        'The44-stream panel means also worsen: ABS '+f'{pm["baseline"]["absolute_rms"]:.12g} → {pm["candidate"]["absolute_rms"]:.12g}'+', RR '+f'{pm["baseline"]["relative_rms"]:.12g} → {pm["candidate"]["relative_rms"]:.12g}'+', peak '+f'{pm["baseline"]["peak_error"]:.12g} → {pm["candidate"]["peak_error"]:.12g}'+'. Full root/nested248 means remain unmeasured because qualification failed.', '',
        'The law reconstructs binary32 normalized Speed from binary32 physical Speed using log/exp, then selects `clamp(floor(physical+.5),1,400)-1` for both existing tables. This exactly matches the old law, including nominal1.5→1.4999999854719226 and the below-half2.5/3.5 roundtrips. Original public p.speed and desiredSpeed cache are unchanged. No tie epsilon, calibration, model adjustment, source transplant, output alignment or audio FIFO was used. Only `setDesiredSpeed` differs; E056 shelf and all other headers remain unchanged.', '',
        'W088 supports nearest1ms reference plateaus within its tested1–4ms range; it does not establish this whole-domain coefficient law. The old main14090 rejection with three101302-sample clipbursts remains valid. E056 prevents those bursts in this new panel, but rounding still worsens waveform matching. Release behavior above5ms remains an unverified assumption; no alternative was tested after failure.', '',
        f'Engineering passes:76,800 integer coefficient comparisons;246,588 finite/index/cache domain checks across six rates;180 synthetic block/reset comparisons at44.1/48/96k; nine neutral/bypass/active first-signal checks atframe37 with API latency0. Own hidden baseline CAPI reproduces all26 cached full outputs and182 scalar records exactly. {len(integer)} actual integer-control panel outputs equal cached E056 by raw SHA256. Baseline and candidate libraries each export exactly the five intended C ABI symbols. First-signal/API latency is separate from causal envelope/filter phase.', '',
        'Coverage:44 full +975 original named +2 supplemental prefixes =1021 scalar records. Candidate audio was discarded casewise; zero dense candidate arrays or new reference calls. All748 plan pins remain unchanged. A pre-freeze missing libc++ include path was corrected, and its original compiler logs are retained in `SETUP-CORRECTION.json`. No science setup failure occurred.', '',
        'This is a failed seen-development experiment. Fresh reference, actual387/native/ARM/state/UI/hardware/listening acceptance were not run. `science/RESULT.json` retains the common scorer outcome; root `RESULT.json` consolidates actual coverage, and `SCALAR-REPORT-AUDIT.json` independently implements only scalar guard/mean reporting. It is not an independent human review. No production checkout, Git state or device changed. Root main a880 includes newer5315 QuickMatch work; never overwrite it with this epoch header.', '']
(L/'REPORT.md').write_text('\n'.join(lines))
pins={str(p):sha(p)for p in sorted(L.rglob('*'))if p.is_file()and p.name!='FINAL-PINS.json'}
for p,h in plan['pins'].items():assert sha(p)==h,p
dump(L/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed_before_pinning=True,pinned_files=pins,original_plan_pins_unchanged=True,model_writers_stopped=True,candidate_audio_saved=0))
