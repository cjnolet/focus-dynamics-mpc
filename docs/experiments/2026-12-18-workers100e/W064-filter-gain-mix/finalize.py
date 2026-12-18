from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, datetime, hashlib, json, shutil
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    eng=read(R/'MINIMAL-ENGINEERING.json');identity=read(R/'BASELINE-AND-FULLWET-IDENTITY.json')
    diag=read(R/'W060-DIAGNOSTIC.json')
    rows=[read(v['path']) for v in science['cases'].values()]
    clip_cases=sorted(set(v['case'] for v in science['clipping_count_increases']))
    positive=[];strict_before=0;zero_refs=0
    for c in rows:
        for ix,(a,b) in enumerate(zip(c['baseline']['records'],c['candidate']['records'])):
            strict_before+=a['strict'];zero_refs+=a['reference_zero_energy']
            deltas={k:b[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error']}
            if any(v>0. for v in deltas.values()):positive.append(dict(case=c['case'],record=ix,kind=a['kind'],label=a['label'],deltas=deltas))
    dump(R/'POSITIVE-DELTAS.json',dict(complete=True,records=positive,record_count=len(positive),no_positive_deltas_omitted=True))
    partial=[]
    for c in diag['cases']:
        if c['mix']==63:
            partial.append(dict(case=c['case'],baseline=c['baseline']['records'][0],candidate=c['candidate']['records'][0]))
    result=dict(complete=True,worker='W064',experiment_count=1,
        verdict='REJECT_FIXED_AMPLITUDE_FILTER_GAIN_MIX',scientific_failure=True,setup_failure=False,
        setup_correction='Main51 completed successfully. Optionaldiagnostic originalrunner failed on stale fullwet TemporaryDirectory input. Additive frozen path-only rerun uses proven-identical permanent pairedinput. Original error retained; no scientificrule/model changed.',
        development_eligible=False,production_acceptance=False,candidate_count=1,fitted_parameters=0,
        coverage=science['coverage'],original_records=51+science['coverage']['original_named'],
        records_with_supplemental_aliases=sum(len(c['candidate']['records']) for c in rows),target_streams=len(plan['target_cases']),
        fixed_panel_streams=len(plan['panel']),full248_evaluated=science['full248_evaluated'],
        conditional_full248_skip_reason='TargetABS fails and strict/material/clipping/panelABS gates fail.',
        baseline_strict_records=strict_before,strict_losses=science['strict_losses'],
        material_regression_count=len(science['material_regressions']),material_regressions=science['material_regressions'],
        material_supplemental_aliases=sum(v['window']['kind']=='supplemental_alias' for v in science['material_regressions']),
        clipping_increase_unique_cases=len(clip_cases),clipping_increase_cases=clip_cases,
        clipping_convention_entries=len(science['clipping_count_increases']),clipping_count_increases=science['clipping_count_increases'],
        zero_reference_records_retained=zero_refs,positive_delta_records=len(positive),
        panel_means=panel['panel_means'],target_means=panel['target_means'],
        primary_target_pass=panel['primary_target_pass'],panel_regression_gates_pass=panel['regression_gates_pass'],
        invalid_cases=science['invalid_cases'],minimal_engineering=eng,
        fullwet_identity=dict(panel_streams=len(identity['fullwet_panel']),
            panel_channel_samples=sum(c['channel_samples'] for c in identity['fullwet_panel']),
            synthetic_streams=len(identity['fullwet_synthetic']),
            synthetic_channel_samples=sum(c['channel_samples'] for c in identity['fullwet_synthetic']),q2_bitexact=identity['q2_included'],all_pass=identity['all_pass']),
        W060_diagnostic=dict(diagnostic_only=True,raw_streams=len(diag['cases']),
            stereo_full_and_named_records=sum(len(c['candidate']['records']) for c in diag['cases']),
            mix63_full=partial,mix100_all4_bitexact=all(c['candidate_baseline_bitexact'] for c in diag['cases'] if c['mix']==100),
            strict_losses=sum(len(c['changes']['strict_losses']) for c in diag['cases']),
            material_regressions=sum(len(c['changes']['material_regressions']) for c in diag['cases']),
            clipping_increases=sum(len(c['changes']['clipping_count_increases']) for c in diag['cases']),
            cannot_waive_mainpanel_rejection=True),
        new_reference_calls=0,candidate_audio_arrays_saved=0,no_audio_FIFO=True,no_fit_or_alignment=True,
        source_scope='Private E056 source-only copy, sole dynamics.hpp difference. Current-mainQuickMatchbank compatibility untested; no oldwrapper transplant/promotion.',
        skipped=['full248','freshreference','actual387native','ARM','state/UI integration','hardwareCPU','listening/audibleidentity'],
        limits=['Seen cached development references only; fixed candidate is rejected despite useful W060 diagnostic gains.',
            'Frequency checks establish defined constant-coefficient transfer and effective-gain implementation, not vendor architecture or arbitrary LTV stability.',
            'API0 and firstsignal onset0 relative to source impulse; causalfilter/envelope phase and hardware roundtrip are separate.',
            'Floating environment and original frozen common/scorer are reused; actualnative format FP/QuickMatch compatibility not measured.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),science_result_sha256=sha(R/'science/RESULT.json'),
        source_patch_sha256=sha(R/'candidate.patch'),final_free_bytes=shutil.disk_usage(R).free)
    dump(R/'RESULT.json',result)
    t=panel['target_means'];p=panel['panel_means']
    lines=['# W064: amplitude-domain filter-gain Mix',
        '', '**Rejected after the complete fixed 51-stream panel.** Applying Mix to per-band amplitude improves the separate W060 probes, but loses three strict Bypass matches, produces 118 material record regressions and increases unexpected clipping in 12 cases. No model retune or conditional full248 run followed.',
        '', 'The single frozen model uses the original event-sample 20 ms gain/Mix states and 10 ms Bypass state. For partial blend b and master g, `m=1-b+b*g` and `e[j]=float((1-b+b*g*rawGain[j])/m)`. The original float adjacent ratios, approximate sixth root and accepted E056 shelves synthesize e; the top-band attenuation is e[15] and the final output is `clamp(m*wet,-.99,.99)`. At actual `b==1`, the original float gains and original `input+b*(g*wet-input)` expression are preserved exactly. Raw detector/band-gain getters and reduction meters are unchanged. There is no added FIFO, delay, reset, coefficient fit or alternative.',
        '', 'Prior gain-placement studies repositioned wet scalars or shelf numerators while keeping parallel audio Mix. W022 combined two whole wet realizations. W053/W054 tested master routing. This model instead changes the amplitude profile entering synthesis. W060 motivates the test without proving this architecture; the scoped novelty scan found only that prospective W060 reference.',
        '', 'Before outputs, PLAN-FREEZE.json pinned the exact source/library/math, engineering executable, cached data and order. The panel is default19, the three fast rate analogues and all inventory-order nonbypassed partial-Mix/active-Auto cases, deduplicated to 51. The 34 selected Auto/partial-Mix cases form the target: at least 1% lower primary ABS and RR means with nonincreasing peak. Every existing strict/material/clipping/mean gate remains mandatory.',
        '', '| Whole-stream means | E056 | Candidate |', '| --- | ---: | ---: |']
    for label,m,k in [('Target ABS',t,'absolute_rms'),('Target RR',t,'relative_rms'),('Target peak',t,'peak_error'),('Panel ABS',p,'absolute_rms'),('Panel RR',p,'relative_rms'),('Panel peak',p,'peak_error')]:
        lines.append(f"| {label} | {m['baseline'][k]:.12g} | {m['candidate'][k]:.12g} |")
    lines += ['', f"Target ABS worsens {(t['candidate']['absolute_rms']/t['baseline']['absolute_rms']-1)*100:.4f}%; RR improves {(1-t['candidate']['relative_rms']/t['baseline']['relative_rms'])*100:.4f}%. The failure is scientific, not an invalid/nonfinite render. Coverage retains 51 primary and 2,072 original named records, plus two supplemental aliases: 2,125 overlapping records. All {strict_before} baseline strict records are counted; three are lost, all in live-bypass-steps-r48000. The 118 material records include {result['material_supplemental_aliases']} supplemental aliases. Both clipping conventions flag the same 12 cases, producing 24 convention entries. For example Hard88k clips rise 3,622→5,049 and case08 rises 1,273→2,029. All {zero_refs} zero-reference records and {len(positive)} positive-delta records are retained. Lower RR/peak means do not waive the ABS, strict, material or clipping failures.",
        '', 'Minimal engineering passes 144 control rows and 432 independent complex constant-frequency checks at six rates (8/44.1/48/88.2/96/192 kHz); maximum response error is 1.25e-14 and first-sample stored-float error is zero. The checks verify the defined effective amplitude/coefficients and original root approximation, rather than exact ideal telescoping or vendor internals. Finite/control-domain checks, 18 block partitions, six resets, six zero-count calls and six input-relative onset/API0 cases pass. Thirteen whole fixed-panel streams at full Mix, including E056 q2, are uint32-exact over 5,591,614 channel samples. Six procedural full-wet control-automation streams add 49,152 exact channel samples. All 51 cached E056 baselines and scalar metadata were reproduced before candidate scoring.',
        '', 'The separately frozen W060 diagnostic uses all eight existing same-input reference streams, original raw128 calls and all nine named windows plus the primary record (80 overlapping stereo records). There is no alignment, gain fit or mask. Partial-Mix full-wave RR changes:',
        '', '| W060 Mix63 | E056 RR | Candidate RR |', '| --- | ---: | ---: |']
    for c in partial:lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    lines += ['', 'All four Mix100 diagnostic streams are bit-exact to E056. These eight diagnostic streams have zero new strict/material/clipping flags, but remain development mechanism evidence and cannot override the broad rejection. The original diagnostic runner stopped on a stale capture TemporaryDirectory path after the main panel had completed. Its traceback and frozen script remain unchanged. DIAGNOSTIC-PATH-CORRECTION-FREEZE.json authorizes only reuse of the paired permanent input, whose identical bytes/hash were already established by W060; all eight diagnostics then completed. No model, controls, windows, data bytes or gates changed.',
        '', 'Only this lane was written. No Waves load/new reference, source/index/Git/device change, saved generated audio or full output corpus was created. The candidate is an E056 research copy and must not replace current main’s Quick Match bank or 387-parameter wrapper. Full248, fresh reference, native387/ARM/state/UI, MPC CPU, listening and audible identity remain untested. API latency and first-signal onset are zero on the engineering cases; causal filter/envelope phase and hardware roundtrip latency are separate. Root owns any future model and acceptance.']
    with (R/'REPORT.md').open('x') as f:f.write('\n'.join(lines)+'\n')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
    dump(R/'FINAL-PINS.json',dict(complete=True,worker='W064',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_prior_writers_closed=True,files={str(p):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files},
        retained_generated_audio_files=0,verdict=result['verdict']))

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
