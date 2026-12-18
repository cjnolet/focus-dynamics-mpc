from pathlib import Path
import ast, datetime, hashlib, json, sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    for p in R.glob('*.py'):ast.parse(p.read_text())
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    science=read(R/'REFERENCE-DISCRIMINATOR.json')
    audit=read(R/'AUDIT.json');target=read(R/'TARGET-TEST.json')
    blend=read(R/'BLEND-TEST-v2.json');core=read(R/'CORE-TEST.json')
    assert audit['all_pass'] and target['all_pass'] and blend['all_pass'] and core['all_pass']
    assert all(science['two_rate_rejections'].values()) and science['headroom_guards']
    selected={}
    for name,row in science['pairs'].items():
        a=next(r for r in row['invariant']['records'] if r['label']=='active_all')
        selected[name]=a
    result=dict(complete=True,worker='W050',experiment_count=1,
        verdict=science['verdict'],hypothesis_rejected=True,
        engineering_pass=True,scientific_setup_failure=False,
        reporting_failure_corrected=True,
        original_reporting_failure='Completed blend-check report raised NumPy int64 JSON TypeError; original empty BLEND-TEST.json and immutable frozen runner retained. Additive adapter only converts scalar types/writes BLEND-TEST-v2.json, rerunning identical mathematics.',
        original_W038_verdict_retained=science['original_W038_verdict_retained'],
        two_rate_rejections=science['two_rate_rejections'],active_records=selected,
        coverage=dict(cached_reference_streams=8,cached_reference_pairs=4,
            full_and_original_named_invariant_records=science['records'],
            core_streams=8,core_channel_samples=4608000,
            core_forward_records=108,core_invariant_records=36,
            exact_float32_target_checks=target['checks'],
            blend_bound_programs=len(blend['rows']),
            blend_bound_updates=sum(r['frames'] for r in blend['rows']),
            independent_audit_checks=audit['checks']),
        maximum_process_target_inference_error=target['max_process_target_error'],
        maximum_blend_error_fraction_of_bound=max(r['max_fraction_of_bound'] for r in blend['rows']),
        independent_audit_maximum_scalar_difference=audit['maximum_scalar_difference'],
        new_reference_calls=0,stored_audio_arrays=0,production_or_device_changes=0,
        candidate_patch=False,development_eligible=False,production_acceptance=False,
        known_vendor_architecture=False,measured_API_latency_samples=0,
        no_audio_FIFO_or_added_alignment=True,all_original_windows_retained=True,
        fresh_native_ARM_state_UI_CPU_listening_tests=False,
        next_experiment_recommendation='Test a globally defined active gain/routing interaction that can change stereo wet-vector direction. A simple scalar makeup-law or scalar smoother adjustment cannot repair this invariant. Preserve original W038 and W050 outcomes; independently distinguish changed profile/sidechain, dry routing and hidden nonlinear-stage explanations.',
        new_capture_required_for_this_experiment=False,
        reproducible_check='Run audit.py from this lane to independently audit cached references. Existing output paths are exclusive-create; choose a fresh audit output folder or retain/remove only your own regenerated AUDIT.json before replay.',
        plan_sha256=sha(R/'PLAN-FREEZE.json'),reference_result_sha256=sha(R/'REFERENCE-DISCRIMINATOR.json'))
    dump(R/'RESULT.json',result)
    table='\n'.join(f"| {n} | {r['rms_positive_excess']:.9g} | {100*r['excess_fraction']:.3f}% | {r['normalized_sine_rms']:.6f} |" for n,r in selected.items())
    text=f'''# W050: Auto Gain scalar-free discriminator

**The common final wet-scalar relation fails on the cached IDX Live panel in both knees and at both sample rates.** The new determinant test cancels any instantaneous scalar makeup law and scalar smoothing trajectory without fitting them. Its active discrepancy exceeds a conservative float32 arithmetic and blend-state error budget. This is a measured necessary-relation failure, not a sonic fix or identification of the vendor's architecture.

The untouched W038 result remains `INCONCLUSIVE_GUARD_FAILURE`. W050 registered a different algebraic experiment before its new outputs. It does not relax W038's neutral-prefix guard or relabel the old result. No new reference capture was needed.

For matched Manual/Auto inputs, define `dry=(1-blend)*input`, `u=Manual-dry`, and `v=Auto-dry`. A shared wet waveform multiplied by any scalar makes `uL*vR-uR*vL=0`. This computation divides by neither audio nor gain, and fits no gain, delay, phase, blend, or coefficient. Every full waveform and all nine original windows remain represented. The normalized sine is a direction diagnostic, not a perceptual error percentage.

| Pair | Active RMS excess above numerical budget | Active frames above budget | Active normalized-sine RMS |
| --- | ---: | ---: | ---: |
{table}

The prospective robust-rejection condition was active RMS positive excess above `1e-7` and at least 1% of active frames above the derived budget, corroborated at both 48 and 96 kHz for a knee. All four pairs pass their output-headroom guards and reject the relation. Pure-SIDE neutral prefixes have exactly zero determinant. The discrepancy appears once MID drives the dynamics.

The budget includes `16*u32*(|output|+|dry|)` per-channel output arithmetic, propagated through both determinant products. It additionally permits an independently implemented binary32 20 ms blend recurrence with local rounding bound `4*u32` and coefficient/target conversion error, using the geometric sum bound. This is more permissive than the actual double-precision FOCUS blend state. Its registered 36 rate/target programs ({result['coverage']['blend_bound_updates']:,} updates, 8–192 kHz) all stay inside the bound; the largest observed error uses {100*result['maximum_blend_error_fraction_of_bound']:.3f}% of it. The necessary-relation conclusion is conditional on that stated shared dry-routing class; it does not exclude every arbitrary dry/wet law or undocumented nonlinear stage.

The independent Python target law and actual compiled core amplitude table match bit-for-bit in all 660 Threshold/Output/Knee/Auto Gain checks. Inferring the actual process target from its first gain update differs by at most {target['max_process_target_error']:.3g}. Core validation renders the original eight programs at their actual public inverse controls, keeping all 4,608,000 channel samples in the scores before discarding them. All 108 original forward records pass RR-and-peak ≤1e-4; all 36 invariant records remain within budget. All API latency readbacks are zero. No signal-onset or hardware roundtrip latency measurement is claimed here.

The neutral-prefix decomposition rules out a parameter-rounding explanation on these controls: nominal-real and actual-readback-real target predictions are identical. Exact float-table targets only change the final settled half-second residual by at most one output quantum (`9.313225746e-10`). The original full-prefix startup peak errors remain about `0.73–0.80e-6` at 48 kHz and `1.70–1.87e-6` at 96 kHz, while the settled prefix is essentially exact. This localizes the old neutral guard sensitivity to startup behavior on this panel; it does not prove the vendor's smoother implementation. A static makeup-law retune cannot repair the scalar-free determinant failure.

The mocks pass a strongly arbitrary common scalar gain trajectory, reject an active-only channel/profile change at both rates, and accept a fixed `1e-5` dry coefficient perturbation within the conservative numerical class. A separate auditor imports no experiment, scorer, or DSP helper. It rebuilds the blend using a closed form, redecodes the original raw captures, uses `math.fsum` reductions and dispersed scalar determinant products, and passes {audit['checks']:,} checks. Its largest scalar discrepancy is {audit['maximum_scalar_difference']:.3g}.

One reporting failure is retained. The first completed blend-bound calculation could not serialize a NumPy `int64`, leaving an empty `BLEND-TEST.json`. `REPORTING-CORRECTION-FREEZE.json` and `report_adapter.py` add scalar conversion and a distinct `BLEND-TEST-v2.json`; the original runner, mathematics, gates, empty file and frozen plan remain unchanged. The identical numerical test then completed. This is a reporting correction, not a model or gate fallback.

The remaining explanations include changed active profile/detector behavior, dry/wet routing, or an internal nonlinear stage. Output headroom alone cannot rule out every hidden internal limiter. A future candidate should distinguish these explanations with a globally defined model; a scalar makeup correction alone is insufficient. No active control was fitted, no sample was omitted, and no reference delay was copied into FOCUS.

Only scalar JSON, source, private probe library and hashes are retained. No audio files, output corpus, vendor load, production/index edit, Git operation, device operation, install or restart occurred. This lane has no DSP patch and is ineligible for source promotion. Full248 regression, fresh reference, native387/ARM/state/UI integration, MPC CPU, listening and audible identity remain untested. Root owns any follow-up acceptance and publication.
'''
    with (R/'REPORT.md').open('x') as f:f.write(text)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
    pins={str(p):sha(p) for p in files}
    pins.update(plan['pins'])
    dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_writers_closed=True,pins=pins,files=len(pins)))

if __name__=='__main__':main()
