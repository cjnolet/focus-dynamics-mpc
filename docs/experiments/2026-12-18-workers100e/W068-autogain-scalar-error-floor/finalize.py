"""Assemble concise W068 handoff without altering frozen scientific outputs."""
from pathlib import Path
import datetime, hashlib, json
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write(name,q):
    with (R/name).open('x') as f:
        f.write(json.dumps(q,indent=2,allow_nan=False)+'\n' if not isinstance(q,str) else q)

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    raw=read(R/'RESULT.json');eng=read(R/'ENGINEERING.json');audit=read(R/'AUDIT.json');guards=read(R/'GUARD-TESTS.json')
    assert all(q['complete'] for q in [raw,eng,audit,guards])
    assert eng['all_pass'] and audit['all_pass'] and guards['all_pass']
    panels={};tables=[];peaks={};diagnostics={}
    for panel,cases in raw['panels'].items():
        entries={};lines=[];tail=[]
        for name,c in cases.items():
            windows={}
            for label in ['full','active_all','mid_off_tail']:
                r=next(q for q in c['records'] if q['label']==label)
                dry=r['floors']['common_dry'];whole=r['floors']['whole_output'];fixed=r['fixed_knownlaw_stereo']
                fraction=dry['raw']['fraction_of_fixed_error_energy']['value']
                windows[label]=dict(fixed_channel_rms_V=fixed['absolute_rms'],fixed_RR=fixed['relative_rms'],
                    fixed_peak_V=fixed['peak_error'],wet_scalar_channel_rms_floor_V=dry['raw']['channel_rms_floor_V'],
                    wet_scalar_RR_floor=dry['raw']['relative_rms_floor'],
                    wet_scalar_peak_lower_bound_V=dry['raw']['worst_channel_peak_lower_bound_V'],
                    raw_irreducible_error_energy_fraction=fraction,
                    raw_unrestricted_scalar_theoretical_energy_reduction_fraction=1-fraction,
                    conservative_budget_channel_rms_floor_V=dry['budgeted']['channel_rms_floor_V'],
                    conservative_budget_RR_floor=dry['budgeted']['relative_rms_floor'],
                    whole_output_scalar_channel_rms_floor_V=whole['raw']['channel_rms_floor_V'],
                    whole_output_scalar_RR_floor=whole['raw']['relative_rms_floor'])
            entries[name]=windows
            f=windows['full'];t=windows['mid_off_tail']
            lines.append(f"| {name} | {f['fixed_RR']:.8f} | {f['wet_scalar_channel_rms_floor_V']:.9f} | {f['wet_scalar_RR_floor']:.8f} | {100*f['raw_irreducible_error_energy_fraction']:.4f}% | {f['wet_scalar_peak_lower_bound_V']:.8f} | {f['fixed_peak_V']:.8f} |")
            tail.append(t)
        panels[panel]=entries;tables.append((panel,'\n'.join(lines)))
        peaks[panel]=dict(full_peak_lower_bound_V=[min(v['full']['wet_scalar_peak_lower_bound_V'] for v in entries.values()),max(v['full']['wet_scalar_peak_lower_bound_V'] for v in entries.values())],
            tail_peak_lower_bound_V=[min(t['wet_scalar_peak_lower_bound_V'] for t in tail),max(t['wet_scalar_peak_lower_bound_V'] for t in tail)],
            tail_fixed_peak_V=[min(t['fixed_peak_V'] for t in tail),max(t['fixed_peak_V'] for t in tail)])
        diagnostics[panel]=dict(source_zero_frames_overlapping_windows=sum(r['floors']['common_dry']['source_exact_zero'] for c in cases.values() for r in c['records']),
            product_underflow_frames_overlapping_windows=sum(r['floors']['common_dry']['determinant_product_underflow'] for c in cases.values() for r in c['records']),
            original_undefined_RR_records=sum(not r['relative_rms_defined'] for c in cases.values() for r in c['original_fixed_scores']['records']),
            prefix_geometry_floor_exact_zero_all_pairs=all(c['prefix']['floors']['common_dry']['raw']['distance_energy_V2']==0 for c in cases.values()))
    summary=dict(complete=True,worker='W068',experiment_count=1,
        status='SCALAR_ENERGY_POTENTIAL_WITH_STRUCTURAL_PEAK_FLOOR',
        main_answer='Exact scalar rejection does not rule out a dominant scalar contribution to aggregate fixed-law error. An unrestricted per-frame common wet scalar can geometrically remove over90percent of error energy in every full pair, but substantial transient/tail peak lower bounds remain.',
        distinction='This is an algebraic lower bound using cached matched vendor references, not a fitted gain, corrected waveform, causal scalar law, currentFOCUS-vendor score, listening result or accepted candidate.',
        panels=panels,peak_summary=peaks,zero_numerical_diagnostics=diagnostics,
        every_full_pair_irreducible_energy_fraction_below_point1=all(v['full']['raw_irreducible_error_energy_fraction']<.1 for cs in panels.values() for v in cs.values()),
        all_original_216_waveform_records_unchanged=raw['original_fixed_maximum_metric_difference']==0,
        original_waveform_max_metric_difference=raw['original_fixed_maximum_metric_difference'],
        core_streams=eng['core_streams'],core_channel_samples=eng['core_channel_samples'],core_API_latency_zero=eng['all_API_latency_zero'],
        engineering_positive_negative_all_pass=True,independent_raw_floor_audit_pass=True,
        independent_raw_floor_reductions=audit['floor_window_reductions'],independent_Decimal_frames=audit['decimal_checks'],
        independent_maximum_scalar_difference=audit['maximum_scalar_difference'],zero_branch_guards_pass=True,
        geometry_records=72,original_waveform_records=216,all9original_windows_allframes_retained=True,
        new_reference_calls=0,scalar_estimated=False,corrected_waveform_computed=False,
        DSP_patch=False,production_acceptance=False,development_candidate_eligible=False,
        audibility_or_listening_claim=False,retained_audio=0,
        raw_detailed_result='RESULT.json',raw_detailed_result_sha256=sha(R/'RESULT.json'),
        note='RESULT.json is retained immutable as the detailed measured record; this concise FINAL-RESULT.json adds no replacement gate or scientific result.',
        plan_sha256=sha(R/'PLAN-FREEZE.json'),audit_sha256=sha(R/'AUDIT.json'))
    write('FINAL-RESULT.json',summary)
    report='''# W068: Auto Gain/Mix scalar error floors

**A dominant wet-scalar correction remains geometrically plausible for aggregate energy, despite the exact scalar rejection. It cannot remove the large transient and tail peak floors.** No gain was inferred and no corrected waveform or DSP candidate was computed.

The unrestricted framewise scalar leaves only **3.13–3.77%** of W038 Auto Gain's full fixed-law error energy and **6.00–8.36%** of W060 Mix's. Thus this optimistic mathematical class permits roughly 96–97% and 92–94% energy reduction, respectively. That is approximately 80–82% and 71–76% RMS-error reduction. A feasible causal, smooth, positive gain law has not been demonstrated. Exact nonzero determinant alone was too weak a reason to deprioritize scalar-law research.

The table reports each complete original four-second stream. V means normalized digital amplitude with full scale1, not measured analog voltage. RR is normalized to the entire target output, including its dry signal. The peak column is a guaranteed lower bound on the corrected worst-channel peak, not a rendered error peak.

'''
    for title,table in tables:
        report+=f'## {title}\n\n| Pair | Original fixed RR | Wet-scalar RMS floor V | Wet-scalar RR floor | Irreducible error energy | Peak lower bound V | Original fixed peak V |\n| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n{table}\n\n'
    report+='''Mix's peak lower bound is .02176–.02824 V against original .02766–.03052 V peaks. Its mid-off tail is especially constrained: lower bounds .01215–.01835 V against original .01219–.01856 V peaks. Auto Gain also retains .003219–.005465 V peak lower bounds. All nine original windows remain available; the whole-stream energy result does not erase these local problems. This supports pursuing scalar law for broad RMS improvement while retaining structural/profile/dry-routing/transient work as necessary for the peak errors.

Scaling the *entire mixed output* is a different and much worse class on this panel: full Auto Gain floors are RR .01064–.01715, and Mix floors .4743–.5771. The dry component therefore matters. The common-dry and entire-output classes are distinct affine/linear lines, so their floors are not assumed to be ordered as a general theorem.

For stereo vectors u and v, take a unit vector perpendicular to u. Every v−a*u has the same perpendicular component. Its magnitude is |det(u,v)|/||u||, and the parallel component can in principle vanish for an arbitrary real scalar. This proves the exact minimum Euclidean distance without calculating that scalar or a projected signal. If u=0 exactly, the span is {0} and the distance is ||v||. No audio epsilon or validity mask is used. Channel-RMS is sqrt(sum(distance²)/(2N)); RR is sqrt(sum(distance²))/||whole target||. Each stereo frame also forces a worst-channel absolute error of at least distance/sqrt(2).

W038 uses u=Manual−(1−b)x and v=Auto−(1−b)x. Its fixed comparator is the unchanged measured makeup-table/20ms law. W060 uses u=AutoMix100 and v=AutoMix63−(1−b)x; since b>0, span(b*u)=span(u), and its fixed comparator remains (1−b)x+b*AutoMix100. Both use the original unity-reset, before-sample 20ms Mix recurrence and actual public-control readbacks. These are two different reference-routing questions. Neither is a direct currentFOCUS-versus-IDX score.

The conservative floor also subtracts terminal float32 arithmetic and the predeclared W050/W060 binary32 blend uncertainty before division, then uses an upper bound on ||u||. For shared dry uncertainty h=delta_b*x, det(u+em+h,v+ea+h) has a correlated dry term delta_b*det(x,v−u); its delta_b² term cancels exactly. Cross-terms delta_b*det(x,ea−em) are explicitly included here. Mix instead has only v's dry uncertainty. Norm bounds include the corresponding source uncertainty. This is a deliberately loose numerical class; a tiny or zero lower bound does not prove an exact physical relation. Full budgeted RR floors remain .00382–.00560 for Auto Gain and .02409–.03096 for Mix. Computational-only roundoff changes full RR floors by at most4e−16. The former determinant in V² is never reported as an audio-amplitude residual.

No source or target stereo vector is exactly zero in the actual panel; all observed product-underflow and nonfinite counts are zero. Pure-SIDE prefixes have exactly zero geometric floor in both panels. All eight original zero-MID/undefined-RR waveform records and denominator flags remain unchanged. Additional guarded synthetic tests exercise the actual zero-span and undefined energy-fraction/dBFS paths:15 fixtures and all nine zero-input records pass. Zero error-energy denominators produce null fractions with explicit undefined flags, not invented percentages.

All source/input/reference hashes, exact normalized requests/readbacks, same-component attestations, rates, controls, bounds and original windows were validated before scientific scores. The unchanged current source/library renders12 unique streams,6,912,000 channel samples, with raw128 calls, fresh scoped-denormal cores and reported API latency0. Every common-dry geometric floor is inside its conservative budget. Arbitrary time-varying scalar nonlinear positives pass; the fixed active opposite-channel one-pole spectral negative is detected at both rates and knees. Analytic zero/parallel/orthogonal/very-small-vector controls pass.

The independent standard-library audit imports no runner, NumPy, DSP, generator or control helper. It reconstructs the known blend in closed form and obtains the distance from a unit-perpendicular dot product, using math.fsum. All48 full/prefix/active raw floor reductions and72 selected80-digit Decimal frame checks pass; maximum reported scalar difference is5.73e−13. This audit does not independently reconstruct the conservative perturbation budget or all nine-window fixed-waveform reductions. The latter216 records reproduce their prior metrics exactly, maximum difference0; no score or original W038/W050/W053/W060 verdict was replaced by the floors.

The pre-score freeze failed once because it attempted to hash a W055 temporary input already cleaned by its capture host. SETUP-CORRECTION.json retains the failure. The identical permanent W038 source plus exact generated/attested fullwet hash replaces only that nonexistent-path dependency; no equation, guard, window or interpretation changed. PLAN-FREEZE.json was then sealed before engineering or reference scores. The detailed RESULT.json and ENGINEERING.json remain immutable; FINAL-RESULT.json is the concise handoff.

This is seen cached development evidence from a375Hz MID/Nyquist SIDE witness. The scalar floor is an unweighted magnitude bound, not an error waveform to audition. It establishes neither audibility nor inaudibility, perceptual similarity, a practical scalar law, unique vendor architecture or an accepted correction. Negative, unbounded, discontinuous and noncausal framewise scalars are deliberately allowed in the lower-bound class. No fresh reference, full248 candidate regression, actual387/native/ARM/state/UI integration, hardware CPU/roundtrip or listening test was performed. API latency differs from causal filter/envelope phase. No FIFO, delay alignment, resampling or extra priming/reset was added.

Only this assigned lane was written. No vendor load, capture, saved generated audio, corpus, DSP/source/Git/device mutation, installation, restart or subagent occurred. Root retains ownership of candidate selection and acceptance. Reproduce with the existing Focus .venv Python: experiment.py freeze, engineering, reference; audit.py; guard_tests.py; finalize.py, each once in a clean owned lane with the same pinned inputs.
'''
    write('REPORT.md',report)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    assert not [p for p in R.rglob('*') if p.suffix in ['.npy','.f32','.f64','.wav','.aif','.aiff']]
    pins={str(p):sha(p) for p in R.iterdir() if p.is_file() and p.name!='FINAL-PINS.json'}
    write('FINAL-PINS.json',dict(complete=True,worker='W068',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_writers_completed_before_this_file=True,files=pins,
        external_plan_pins_rechecked=len(plan['pins']),external_data_and_source_unchanged=True,
        retained_audio_files=0,new_reference_calls=0,production_Git_device_actions=0,
        report='REPORT.md',concise_result='FINAL-RESULT.json',detailed_result='RESULT.json'))
    print('W068_FINALIZED',sha(R/'FINAL-PINS.json'))

if __name__=='__main__':main()
