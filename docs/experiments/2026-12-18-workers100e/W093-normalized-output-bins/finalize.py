"""Seal W093 rejected result, retaining all historical decisions."""
from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=read(R/'RESULT.json');e=read(R/'ENGINEERING.json');p=read(R/'PLAN-FREEZE.json')
for path,d in p['pins'].items():assert sha(path)==d,path
rows=[]
for c in r['cases']:
    m=c['models']['min_origin_bins'];a=c['models']['old_away_negative'];continuous=c['models']['continuous_diagnostic']
    fail=[v for v in m['records'] if v['quantity']=='stereo' and not v['strict']]
    oldstrong=sum(not v['historical_strong_peak1e6'] for v in a['records'] if v['quantity']=='stereo')
    fixed=next(v for v in m['records'] if v['quantity']=='stereo' and v['label']=='level_21_settled')
    rows.append(dict(name=c['name'],full_relative_rms=m['full']['relative_rms'],full_peak_error=m['full']['peak_error'],old_away_full_relative_rms=a['full']['relative_rms'],continuous_full_relative_rms=continuous['full']['relative_rms'],ordinary_stereo_failed=len(fail),ordinary_stereo_passed=47-len(fail),original_away_strong_failed_preserved=oldstrong,failed_primary_records=fail,negative3_75_settled=fixed,full_roundoff_diagnostic=m['full']['roundoff_diagnostic']))
summary=dict(complete=True,worker='W093',experiment_count=1,status='SCIENTIFIC_REJECTION_ON_SEEN_CACHE',setup_valid_after_prefreeze_metadata_serialization_correction=True,
    mapping_correction_before_outputs=True,only_one_frozen_min_origin_law=True,no_post_result_fallback=True,cached_streams=2,W055_pairs=4,primary_stereo_windows=94,primary_failed=sum(z['ordinary_stereo_failed'] for z in rows),primary_passed=sum(z['ordinary_stereo_passed'] for z in rows),all_models_projection_records=1170,
    original_W062_away_strong_failed=sum(z['original_away_strong_failed_preserved'] for z in rows),original_W062_away_10x_gate=False,original_W062_rejection_unchanged=True,original_W055_verdict_unchanged=True,
    engineering=dict(quantizer_binary32_bit_cases=e['quantizer_bit_cases'],full_candidate_predictor_frames=sum(c['frames'] for c in e['cases']),full_candidate_predictor_bitexact=all(c['predictor_bitexact'] for c in e['cases']),partition_prefix_blocks=[1,37,512],reset_prefix_frames=1024,API_and_onset_zero=True),
    W055_four_neutral_prefixes_pass=True,W055_active_full_residuals_retained=True,roundoff_budget_is_diagnostic_not_gate=True,
    root_fresh_schema_prepared=False,root_fresh_schema_skip_reason='Frozen cached primary fails; no fresh capture justified.',all248_skip_reason='Rejected fixed panel; no promotion eligible.',main65_processedOutput_QM_compatibility_untested=True,
    no_vendor_loads=True,no_candidate_audio_retained=True,no_production_Git_or_device_edits=True,fresh_acceptance=False,production_development_eligible=False,production_acceptance=False,cases=rows)
with (R/'SUMMARY.json').open('x') as f:json.dump(summary,f,indent=2,allow_nan=False);f.write('\n')
report='''# W093: min-anchored physical Output bins

**Rejected on the seen W062 cache.** The one frozen min-origin law fixes the exact −3.75 dB tie but creates two other settled control errors. No alternative arithmetic or fallback was tested, and no fresh capture is requested. This is cached class discovery, not fresh acceptance.

Metadata was inspected before any audio reads. The oracle public Output mapping is piecewise around normalized 0.5; its inverse produces actual float32 controls. Nominal ±0.25/±1.25 are not exact ties. Only −3.75, +0.75 and +8.25 are exact physical decimal-half ties. Host JSON writes normalized rows with 15 significant digits: a direct binary64 equality assertion failed during metadata inspection, then the audit correctly compared the actual binary32 parameter boundary. This pre-freeze setup correction is retained in SETUP-CORRECTION.json.

Root clarified the original normalized-bin proposal **before freeze and before audio reads**: use only a min-anchored physical ordinal, not normalized54 and not the oracle bipolar normalized readback times540. After finite fallback0 and clamp[−30,24], the tested law is `s=float32(p+30.f); z=float32(s*10.f); b=clamp(floor(double(z)+.5),0,540); Q=float32(-30.+.1*double(b))`, with contraction disabled. Only manual Output is quantized, in both AG modes, before existing float32 makeup. The source table, unity reset and 20 ms double smoother are unchanged. LAW-CORRECTION-BEFORE-FREEZE.json and PLAN-FREEZE.json preserve that choice; no purported shared linear public mapping is claimed.

| Cached neutral stream | New full RR | Old away full RR | New peak | Failed ordinary records |
|---|---:|---:|---:|---:|
'''
for z in rows:
    report+=f"| {z['name']} | {z['full_relative_rms']:.10g} | {z['old_away_full_relative_rms']:.10g} | {z['full_peak_error']:.10g} | {z['ordinary_stereo_failed']}/47 |\n"
report+='''
The new prospective discovery gate uses ordinary RR **and** peak ≤1e−4. Twelve of 94 original stereo full/level/settled records fail; all original windows and transients are retained. Both rates fail full, level03 all/settled, level04 all/settled and level05 all. At actual +0.2499990463 dB, float32(p+30) loses the small negative offset, z becomes302.5 and Q becomes+0.3 dB; the reference metadata displays+0.2 dB. At actual −1.2500005960 dB, z becomes287.5 and Q becomes−1.2 dB; the reference metadata displays−1.3 dB. Their settled waveform RRs are about0.0115785 and0.0115826, respectively. No gain was inferred from those displays or from audio. The exact −3.75 dB settled case improves to RR≈1.074e−5, but that does not waive other failures.

A conservative IEEE32/table/smoother forward-error diagnostic was frozen beforehand. Even it leaves maximum excess errors8.98e−5–9.12e−5 and thousands of failing settled samples. It is descriptive, not a relaxed pass gate or an inference of vendor arithmetic.

The old ties-away negative control reproduces **all282 old W062 projection records exactly**, including its original peak1e−6 strict predicates. Its original17/94 strong failures and failed10× continuous-comparator requirement remain unchanged. New ordinary metrics for that control do not recast its historical rejection. The continuous comparator is also retained. RESULT.json contains1170 complete stereo/MID/SIDE records across three fixed models and both panels, with zero-energy/defined flags and clipping counts.

All four W055 neutral prefixes pass identically to old away rounding (RR9.42e−7–2.59e−6; peak7.36e−8–2.11e−7). Full pair RRs remain1.52e−5/4.19e−4 at48k and3.89e−5/1.08e−3 at96k; these active scalar residuals remain descriptive and do not alter W055's original verdict. No corrected waveform is saved.

Engineering passes2212 independent Python/C++ binary32 quantizer checks, including every541grid value,540half values,1080immediate float neighbors,46actual event controls and5specials. The private patched core is bit-exact to the mathematical predictor for828000 frames; finite/headroom, raw128 calls,1/37/512-block1024-frame prefixes, fresh-reset repeats, API0 and input/output onset0 pass. These checks establish implementation fidelity, not scientific support.

The minimal candidate.patch is private research evidence and **must not be promoted**. Full248, proper current-main65-node bank/processedOutput/QuickMatch integration, actual native387, ARM, state/UI, hardware CPU and listening are untested; the primary rejection makes further promotion work inappropriate. No vendor loads, production/shared-source edits, Git mutations, device actions, audio FIFO, delay, alignment, resampling, gain/time/phase fit or retained candidate audio occurred. A future independently specified law would need its own preregistration and new fresh evidence; this worker did not search for one.
'''
with (R/'REPORT.md').open('x') as f:f.write(report)
paths=sorted(x for x in R.rglob('*') if x.is_file() and x.name!='FINAL-PINS.json')
pins=dict(complete=True,worker='W093',sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed_before_sealing=True,source_and_input_plan_pins_reverified=True,retained_candidate_audio=0,pins={str(x):sha(x) for x in paths})
with (R/'FINAL-PINS.json').open('x') as f:json.dump(pins,f,indent=2,allow_nan=False);f.write('\n')
