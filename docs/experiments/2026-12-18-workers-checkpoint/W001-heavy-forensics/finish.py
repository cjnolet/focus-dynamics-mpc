from pathlib import Path
import datetime, hashlib, json

R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(name,value):
    with (R/name).open('x') as f:f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json');result=read(R/'RESULT.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    assert result['complete'] and len(result['cases'])==4
    assert result['hypothesis_rejected_on_nonnegative_output_cone']
    assert all(c['engineering']['observer_plain_uint32_exact'] and c['engineering']['native_output_hash_reproduced'] for c in result['cases'])
    counts={k:sum(c['full']['counts'][k] for c in result['cases']) for k in result['cases'][0]['full']['counts']}
    bin_count=sum(len(read(R/(c['name']+'-RESULT.json'))['bins20ms']) for c in result['cases'])
    summary=dict(complete=True,worker='W001',primary_hypothesis='Post-wet positive-gain/Mix/sign-preserving-guard retuning alone can match IDX',
        disposition='REJECT_POST_WET_ONLY_EXPLANATION',model_proposed=False,promoted=False,
        full_cases=4,original_named_records=result['original_named_records'],raw_frames=result['raw_frames'],
        channel_samples=sum(c['full']['channel_samples'] for c in result['cases']),fixed20ms_bins=bin_count,
        supplemental_first5ms_records=4,counts=counts,
        primary_relative_lower_bounds={c['name']:c['full']['primary_nonnegative_cone']['relative_rms_lower_bound'] for c in result['cases']},
        secondary_relative_lower_bounds={c['name']:c['full']['secondary_wet_only_gain_topology']['relative_rms_lower_bound'] for c in result['cases']},
        every_primary_peak_lower_bound_above=.98,all_prior_native_hashes_exact=True,all_observer_plain_bits_exact=True,
        all_final_mix_algebra_reconstruction_errors_zero=all(c['engineering']['max_algebra_reconstruction_error']==0 for c in result['cases']),
        scope_calls=sum(c['engineering']['scope_calls'] for c in result['cases']),new_audio_files=0,new_reference_calls=0,
        interpretation='At least a waveform-transforming difference must be addressed. This neither identifies one defective upstream component nor rules out an additional vendor limiter/filter stage with memory. Bounds are necessary lower bounds, not achievable fitted residuals.',
        residual_scope='Only377 of12165 unexpected clipped samples also satisfy the conservative robust common-sign contradiction; do not claim every ceiling miss is proven upstream.',
        source_epoch=plan['cases'][0]['native_result'],plan_sha256=sha(R/'PLAN-FREEZE.json'))
    assert counts['robust_sign_forbidden']==19742
    assert counts['unexpected_clipped']==12165
    assert counts['robust_sign_forbidden_at_unexpected_clip']==377
    dump('SUMMARY.json',summary)
    capture_cases=[]
    for c in plan['cases']:
        if c['name'] not in ['guard-auto-hard-r088200','guard-auto-soft-r192000']:continue
        for mode in ['preserve_AG','manual_AG']:
            original=c['original_requested_controls']
            controls=[p|dict(output=-30.,mix=100.,**({'auto_gain':'Manual '} if mode=='manual_AG' else {})) for p in original]
            capture_cases.append(dict(name=c['name']+'-quiet-'+mode,rate=c['rate'],frames=c['frames'],
                bounds=c['bounds'],input=c['input'],input_sha256=sha(c['input']),controls=controls,
                base_case=c['name'],intervention='Output-30/Mix100; '+('preserve original Auto/Manual events' if mode=='preserve_AG' else 'Manual at all segments')))
    dump('PROBE-PROPOSAL.json',dict(status='PROPOSAL_ONLY_ROOT_MUST_FREEZE_PAYLOAD_SCHEMA_AND_CAPTURE',
         minimum_new_streams=4,mandatory_cached_validation_streams=1,
         component='IDX LIVE Intelligent Dynamics Stereo',rates=[88200,192000],
         question='Do quiet full-wet original versus Manual-AG programs obey the known combined gain relation while leaving the original active wet waveform unchanged?',
         current_FOCUS_invariant='With unchanged Threshold/Speed/Knee/Priority/Tilt/input/reset, Output,AutoGain,Mix affect only final scalar path; instrumented wet sequence is structurally independent of them. This is a current-source fact, not assumed vendor architecture.',
         diagnostic='For each matched quiet pair and original raw frames, evaluate y_preservedAG*g_manual - y_manual*g_preservedAG using the prospectively computed existing combined20ms gain states. Do not fit or apply gain. Direct full reference comparisons and all clip counts remain primary; cancellation is a conditional diagnostic.',
         caveats=['Output-30 does not guarantee an unclipped first sample because reset gain starts at unity.',
                  'Do not insert extra silence, priming or resets. Keep all original cold frames and control boundaries. Report any remaining clipping rather than call the entire program below-ceiling.',
                  'These two selected programs never request Bypass, avoiding its dry path. Mix100 removes dry contribution for this probe.',
                  'If vendor AG changes wet processing or uses a different coupled gain law, the pair detects a failure of the separability hypothesis rather than proving the wet model alone wrong.',
                  'Raw input files, if needed by the host, should be exported to a root-owned acquisition/scratch location from these exact float32 arrays. This proposal is not a validated host payload.'],
         scope='Seen-development mechanism discrimination, not fresh candidate acceptance.',cases=capture_cases))
    report="""# W001: heavy-case final-stage versus wet-waveform forensics

**Reject a final positive-gain/Mix/ceiling-only explanation in all four selected heavy cases.** Keeping the current wet waveform, even arbitrary independent nonnegative dry/wet weights at every frame/channel cannot reproduce the reference waveform. Some waveform-transforming behavior must also change. This is a mechanism result, not a DSP patch or complete identification of the defective stage.

The current accepted E056 source at main24b2344 is used, including clean shelf header72bd14d7. Both the ordinary core and an owned pre-final observer reproduce every original native output SHA exactly. The observer leaves audio uint32-identical, and independent reconstruction of the current final mixing/clamping expression has zero float32 output error on every sample. SDK FPCR.FZ is scoped and restored on every call; API latency remains0. No Waves instance, device, production source, index or installed plugin is changed.

| Original heavy program | Current full RR | Irreducible RR lower bound for any nonnegative post-wet recombination | Robust opposite-sign channel samples | Unexpected ceiling samples |
| --- | ---: | ---: | ---: | ---: |
"""
    for c in result['cases']:
        row=read(R/(c['name']+'-RESULT.json'))
        report+=f"| {c['name']} | {row['waveform_metrics'][0]['relative_rms']:.9f} | {c['full']['primary_nonnegative_cone']['relative_rms_lower_bound']:.9f} | {c['full']['counts']['robust_sign_forbidden']} | {c['full']['counts']['unexpected_clipped']} |\n"
    report+="""
Every primary peak-error lower bound is0.9900000095, far above1e-4. The bounds are loose necessary bounds, not residuals achievable by a proposed model or estimates of an error component's contribution. They require no gain, phase, time, alignment or coefficient fitting.

The primary proof is simple. With dry input x and current wet signal w, every final scalar recombination a*x+c*w with a,c nonnegative retains their common sign. A sign-preserving limiter retains that sign. Where IDX has the opposite sign, the closest any such output can get is zero; the error is therefore at least the reference magnitude. Allowing separate arbitrary weights per channel and sample is more permissive than the actual shared controls. Across the four complete programs there are19742 robust contradictions with |x|,|w|,|reference|>1e-4. RMS lower bounds include all original frames/channels; no acceptance samples are removed.

A secondary, tighter bound uses the documented current wet-only Output/Mix topology: a=1-b in[0,1], c=b*g>=0. When w>0, preclip output cannot be below min(x,0); when w<0, it cannot exceed max(x,0). The resulting full RR lower bounds are.122907/.055513/.093457/.096606. This tighter result is conditional on that topology and the existing±.99 guard. It is not a claim that the vendor necessarily has this architecture.

Only377 of the12165 unexpected clipped channel samples also satisfy the conservative robust common-sign contradiction. Therefore this experiment does not prove every clipping miss is upstream, or that gain/limiting improvements are irrelevant. It proves that final positive scalar retunes alone cannot finish the match. The source wet waveform or an additional waveform-transforming stage must also be considered; detector overlap, compression curves, modulated synthesis phase/history and a possible dynamic limiter remain distinguishable future questions.

The conditional inferred-reference-wet calculation assumes FOCUS's current gain/blend states match IDX and uses only |reference|<.9 and blend*gain>1e-6. It yields relative wet residuals.58236/.25939/.87193/.69033. These are supporting diagnostics, not an independent proof of the gain law: the algebra explicitly assumes that law. All full waveforms, original windows and both clipping-count conventions are still scored without those masks.

Coverage is4 complete programs,200 original named metric records,4 first5ms diagnostic prefixes and402 fixed20ms bins; aliases do not become independent failures. There are912096 original stereo frames and1824192 channel samples, processed in original raw128 calls shortened only at existing control boundaries. Both plain and observer use the actual native exposed controls, fresh cores and no additional resets/priming/delay. Every historical native raw hash, full metric and clipping count is reproduced. Detailed scalar bounds and metrics are in each case's RESULT and the aggregate RESULT.json. No diagnostic/sample arrays or new audio files were retained.

The prior D06 mechanism study independently corroborates that active waveform differences can remain without ceiling masking: its Manual/Output-30 full-wet profile probes retain roughly.305–.317 full RR and.055 Hard/.090 Soft settled RR. The same study finds the existing combined-linear final gain path close on isolated SIDE gain programs. Those are pre-existing seen-development findings, not new W001 captures or evidence that every vendor interaction is already understood.

The minimum next reference discriminator is proposed in PROBE-PROPOSAL.json: four new quiet full-wet programs, Hard88.2k and Soft192k, each with preserved AG events versus all-Manual AG. Set Output-30/Mix100 while retaining original inputs, dynamics/profile settings and exact bounds. This structurally preserves FOCUS's wet sequence and tests whether the vendor's wet/gain paths separate in the same way. Keep the cold start and report any initial clipping; Output-30 cannot remove a unity-reset gain instantly. Root must validate and freeze the exact payload and mandatory cached replay before any serialized capture. No worker reference load is authorized or performed here.

No new model is promoted. No listening, audible-identity, global switching-stability, hardware CPU or roundtrip claim is made. If the proposed quiet-pair cancellation holds but quiet Manual waveforms still disagree, the next source experiments should focus on active wet transfer and its history rather than changing a known-close final scalar path.
"""
    (R/'REPORT.md').write_text(report)
    pins={str(p):sha(p) for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json'}
    dump('FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        worker='W001',scientific_plan_sha256=sha(R/'PLAN-FREEZE.json'),files=pins,
        no_open_lane_writers=True,new_audio_files=0,reference_calls=0))
    for p,h in pins.items():assert sha(p)==h,p
    for p,h in plan['pins'].items():assert sha(p)==h,p
    print('SEALED',len(pins),sha(R/'FINAL-PINS.json'))

if __name__=='__main__':main()
