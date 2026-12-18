"""Seal W094 fixed physical half-up research, including historical strong misses."""
from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=read(R/'RESULT.json');p=read(R/'panel-full248/RESULT.json');e=read(R/'ENGINEERING.json');f=read(R/'PLAN-FREEZE.json')
for path,d in f['pins'].items():assert sha(path)==d,path
rows=[]
for c in a['cases']:
    m=c['models']['physical_halfup'];old=c['models']['old_away_negative'];cont=c['models']['continuous_diagnostic']
    common=[v for v in m['records'] if v['quantity']=='stereo' and not v['strict']]
    historical=[v for v in m['records'] if v['quantity']=='stereo' and not v['historical_strong_peak1e6']]
    original=[v for v in old['records'] if v['quantity']=='stereo' and not v['historical_strong_peak1e6']]
    rows.append(dict(name=c['name'],full_relative_rms=m['full']['relative_rms'],full_peak_error=m['full']['peak_error'],continuous_full_relative_rms=cont['full']['relative_rms'],old_away_full_relative_rms=old['full']['relative_rms'],common_failed=len(common),historical_strong_failed=len(historical),historical_strong_failures=historical,old_away_historical_failed=len(original)))
summary=dict(complete=True,worker='W094',experiment_count=1,status='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW',law='p=f32(finitefallback0/clamp[-30,24]);z=f32(p*10.f);b=clamp(floor(double(z)+.5),-300,240);Q=f32(.1*double(b));beforemakeup',law_unchanged_after_first_freeze=True,known_data_class_discovery_only=True,new_cached_common_gate=dict(relative_rms=1e-4,peak_error=1e-4,passes=94,failures=0),historical_W062_stronger_gate=dict(relative_rms=1e-4,peak_error=1e-6,new_law_failures=sum(v['historical_strong_failed'] for v in rows),old_away_failures=sum(v['old_away_historical_failed'] for v in rows),original_W062_rejection_unchanged=True),W055_four_common_prefixes_pass=True,
    engineering=dict(quantizer_binary32_bit_cases=e['quantizer_bit_cases'],candidate_predictor_frames=sum(c['frames'] for c in e['cases']),candidate_predictor_all_bitexact=all(c['predictor_bitexact'] for c in e['cases']),API_onset0=True,reset_partition_prefixes_pass=True),
    canonical_extension=dict(panel24_pass=p['panel_regression_gates_pass'],full248_evaluated=p['full248_evaluated'],strict_losses=len(p['strict_losses']),material_regressions=len(p['material_regressions']),clipping_increase_records=len(p['clipping_count_increases']),nested_mean_gates_pass=True,all248_means=p['nested_means']['all248'],large_corpus_change_negligible=True,original_named=p['coverage']['original_named']),
    fresh_proposal=dict(path=str(R/'FRESH-PROPOSAL.json'),sha256=sha(R/'FRESH-PROPOSAL.json'),root_only_new_streams=2,worker_vendor_loads=0,common_windows=50),
    limits=['No fresh acceptance; current-main bank/processedOutput/QuickMatch consistency not integrated.','No native387/ARM/state/UI/hardwareCPU/listening qualification.','Meaningful correction is specific to offgridOutput; canonical248 mostly-grid gain is negligible.','No delay/FIFO/alignment/fittedgain/time/phase or retainedcandidateaudio.'],production_acceptance=False,source_Git_device_edits=0,cases=rows)
with (R/'SUMMARY.json').open('x') as out:json.dump(summary,out,indent=2,allow_nan=False);out.write('\n')
report='''# W094: direct physical-domain half-up Output bins

**The fixed law qualifies for fresh and current-main integration review.** It passes the newly preregistered common gates on the seen W062 cache, then all fixed canonical regression gates on248 streams. This is no production or fresh acceptance and does not establish sonic identity.

After actual bipolar public inverse, clamp the physical float32 Output, compute `scaled=float32(p*10.f)`, `b=floor(double(scaled)+.5)`, and `Q=float32(.1*b)`. Clamp b to[-300,240]. Only manual Output is quantized, before makeup; source gain table, unity reset and20ms smoother are unchanged. There was one frozen law, with no sweep, tolerance exception or fallback. Unlike W093 min-origin addition, this preserves the small physical bias at+0.249999046 and−1.250000596; unlike W059 ties-away, it maps the exact−3.75 tie upward to−3.7.

| Cached neutral stream | New full RR | Old-away full RR | New peak | New common failures | New historical stronger failures |
|---|---:|---:|---:|---:|---:|
'''
for z in rows:report+=f"| {z['name']} | {z['full_relative_rms']:.10g} | {z['old_away_full_relative_rms']:.10g} | {z['full_peak_error']:.10g} | {z['common_failed']}/47 | {z['historical_strong_failed']}/47 |\n"
report+='''
The distinction between gates matters. W094 preregistered RR≤1e−4 **and peak≤1e−4** before scoring, following the campaign common gate. All94 seen stereo records pass that new discovery gate. Under W062's **original peak≤1e−6** gate, this new law still fails11/94 records (3 at48k,8 at96k), compared with old ties-away17/94. The original W062 rejection remains unchanged; this is not a claim that all original W062 guards now pass. Existing float/smoother residuals remain. All282 old-away projection records reproduce their historical scalars exactly. All4 W055 neutral prefixes pass their new common gates; active full-pair errors are retained as descriptive evidence, without revising W055's old verdict.

Engineering passes2212 Python/C++ quantizer checks and828000 bit-exact core/predictor frames. Raw128 calls,1/37/512-frame prefix partitions, fresh reset, finite/headroom, API0 and signal onset0 pass. These establish implementation fidelity only.

A second extension was frozen after cached support, with the same unchanged model: seven Output cases plus the default protections formed24 initial streams, followed conditionally by full248. Every strict/material/clipping gate passes:0strict losses,0material records,0clip-count increases. All nested **mean gates** pass within their original tolerances. Exact peak means can rise by tiny amounts; broad corpus change is negligible because those controls are mostly on the0.1dB grid. The meaningful improvement here is specific to off-grid Output controls; no general active-dynamics improvement is claimed.

FRESH-PROPOSAL.json fixes two root-only3second streams at48/96k, with12 new levels including six actual exact signed decimal ties, nearby biased controls,50 original full/all/settled windows, common gates, historical stronger diagnostics and continuous negative control. No worker vendor call or fresh capture occurred. Its metadata preflight passes. Root must independently review/freeze acquisition before using it.

The minimal E056 candidate.patch must never replace current main's full header. Production integration must quantize manual and virtual-bank target gains consistently while preserving raw host Output, processedOutput authority and the neutral guard's quantized target comparison. Fresh, current-main QuickMatch, actual387-parameter native, ARM, state/UI and hardware CPU acceptance remain outstanding. No production/shared-source/Git/device edits, audioFIFO, host-delay imitation, alignment, gain/time/phase fitting or saved candidate audio occurred.

Finalization setup correction: an initial nested-string Python writer failed to parse before creating any finalizer, report, summary or seal. The corrected standalone finalizer was then parsed/executed. Scientific source, model, outputs and decisions were unchanged.
'''
with (R/'REPORT.md').open('x') as out:out.write(report)
for path,d in f['pins'].items():assert sha(path)==d,path
for plan in [R/'PANEL-PLAN-FREEZE.json',R/'panel-full248/EXECUTION-FREEZE.json']:
    for path,d in read(plan)['pins'].items():assert sha(path)==d,path
paths=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
seal=dict(complete=True,worker='W094',sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed_before_sealing=True,input_source_execution_pins_reverified=True,retained_candidate_audio=0,pins={str(p):sha(p) for p in paths})
with (R/'FINAL-PINS.json').open('x') as out:json.dump(seal,out,indent=2,allow_nan=False);out.write('\n')
print('SEALED',sha(R/'FINAL-PINS.json'))
