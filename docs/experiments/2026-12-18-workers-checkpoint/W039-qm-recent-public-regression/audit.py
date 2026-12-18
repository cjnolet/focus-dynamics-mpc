"""Independent standard-library-only reduction. No audio read/render/import."""
from pathlib import Path
import hashlib, json, math
LANE=Path(__file__).resolve().parent
W031=LANE.parent/'W031-qm-dense-bank-boundary'
W036=LANE.parent/'W036-qm-recent-native-acceptance'
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
checks=0
def check(value,reason):
    global checks
    checks+=1
    if not value: raise AssertionError(reason)
def read(p):
    return json.loads(Path(p).read_text(),parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pins(root):
    d=read(root/'FINAL-PINS.json')
    for name,record in d['files'].items():
        expected=record if isinstance(record,str) else record['sha256']
        check(sha(root/name)==expected,str(root/name))
    return len(d['files'])
prior_pins={p.name:pins(p) for p in [W031,W036]}
freeze=read(LANE/'SOURCE-FREEZE.json')
for name,h in freeze['source_pins'].items(): check(sha(LANE/'source'/name)==h,name)
source=LANE/'source'
components=read(W036/'INTEGRATION-COMPONENTS.json')
for name,h in components['DSP_headers'].items(): check(sha(source/name)==h,name)
wrapper='mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp'
check(sha(source/wrapper)==components['wrapper_sha256'],'exact native wrapper')
check(sha(MAIN/wrapper)==sha(source/wrapper),'current-main wrapper unchanged')
for path in (MAIN/'include/focus').glob('*.hpp'):
    if path.name!='dynamics.hpp': check(sha(path)==sha(source/'include/focus'/path.name),'seven other main headers')
unused=read(W031/'NONCLICK-RESULT.json')
check(unused['cases']==248 and len(unused['checks'])==248,'248 entries')
check(len({r['case'] for r in unused['checks']})==248,'248 distinct cases')
for r in unused['checks']:
    check(r['baseline']==r['candidate'] and len(r['baseline'])==64 and r['bitexact'],r['case'])
future_original=[]
for path in sorted((W031/'cases').glob('strong-*.json')):
    d=read(path)
    for i,row in enumerate(d['models']['W031_65']['stream']['future_windows'],1):
        error=10*math.log10(row['output_sum_squares']/row['input_sum_squares'])
        check(abs(error-row['output_minus_input_db'])<2e-12,'old future db math')
        check((abs(error)<=.1)==row['within_0p1_db'],'old future pass flag')
        if abs(error)>.1: future_original.append(dict(case=d['id'],click=i,error_db=error))
check(len(future_original)==5,'all five original future failures retained')
new32=read(W036/'NEW32-RESULT.json')
check(len(new32['recent'])==96,'96 native new commands')
check(len(new32['parity'])==32,'32 native programs')
for row in new32['recent']:
    check(row['endpoint_reachable'] and row['low_error_db']<=0<=row['high_error_db'],'reachable')
    check(abs(row['past_error_db'])<=.1 and row['passes'],'new recent pass')
for row in new32['parity']:
    check(row['mismatches']==0 and row['max_error']==0 and row['metadata'] and row['latency']==0,'native raw parity')
sample_count=sum(r['samples'] for r in new32['parity'])
check(sample_count==48628800==new32['total_native_core_channel_samples'],'new32 samples')
future_new=[r for r in new32['future'] if abs(r['error_db'])>.1]
check(len(future_new)==3 and future_new==new32['future_failures'],'three new failures retained')
native75=read(W036/'NATIVE75-INDEPENDENT-REVIEW.json')
check(native75['all_pass'] and native75['cases']==75 and native75['clicks']==225,'native75')
check(native75['compared_channel_samples']==103608300,'native75 parity count')
check(native75['general_W031_future_eligibility'] is False,'future eligibility remains false')
for m in native75['metadata']:
    check(all(m[k]==v for k,v in dict(uid='FQsg',vendor='FreqHeads',version=505,parameters=387,persistent_controls=15,programs=4,state_version=2,state_bytes=8944,reported_latency=0,impulse_onset=0).items()),'metadata')
    check(m['all_ordered_ids_verified'] and m['all_program_names_verified'],'ids/programs')
for row in native75['quiet96']: check(not row['lost'] and (not row['baseline_pass'] or row['candidate_pass']),'quiet retained')
for row in native75['block_inplace_pairs']: check(row['output_hash_exact'] and row['targets_exact'],'partition/native')
engineering=read(W036/'CONDITIONAL-ENGINEERING.json')
check(engineering['run'] and all(engineering['gates'].values()),'combined native engineering')
check(engineering['ownership32_normal_ASanUBSan'] and engineering['sdk_native_ARM32_ARM64'],'native/ARM/sanitizers')
cost=read(W031/'ENGINEERING-RESULT.json')['engineering']
check(cost['all_pass'] and cost['bank_arrays_bytes']==2080 and cost['latency']==0,'bank/latency')
check(abs(cost['microbenchmark']['ratio']-cost['microbenchmark']['candidate_median_ns_per_frame']/cost['microbenchmark']['E056_median_ns_per_frame'])<1e-14,'cost')
check(cost['microbenchmark']['MPC_CPU_measured'] is False,'MPC CPU unmeasured')
report=dict(complete=True,checks=checks,standard_library_only=True,audio_read_or_rendered=False,prior_pin_counts=prior_pins,source_freeze_files=len(freeze['source_pins']),exact_W031_DSP_and_current_main_wrapper=True,unused_button_hashes_exact=248,native_new32_recent_passes=96,native_new32_compared_samples=sample_count,native75_cases=75,native75_clicks=225,native75_compared_samples=103608300,native_ARM32_ARM64_state_InputTrim_compatibility_reused_sealed_evidence=True,InputTrim_scope='Exact W036 SDK-exposed +/-2dB trimmed trajectories, wrapper/SDK/control mapping pinned; no new hardware run',original_future_five_misses=future_original,new_future_three_misses=future_new,general_future_eligibility=False,mac_cost_ratio=cost['microbenchmark']['ratio'],MPC_CPU_measured=False,vendor_button_algorithm_measured=False)
(LANE/'INDEPENDENT-EVIDENCE-REVIEW.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print('Independent evidence PASS',checks)
