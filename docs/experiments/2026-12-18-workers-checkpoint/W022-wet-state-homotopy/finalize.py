from pathlib import Path
import sys
sys.dont_write_bytecode=True
import collections,datetime,hashlib,json
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump
plan=read(R/'PLAN-FREEZE.json');measured=read(R/'MEASURED-RESULT.json');audit=read(R/'AUDIT.json');resources=read(R/'RESOURCE-RESULT.json');v=measured['validation'];t=measured['training']
assert audit['passed'] and not v['development_eligible'] and v['coverage']['full']==19
assert measured['engineering_all_pass'] and not v['primary_target_pass']
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['pins'].items():assert sha(p)==h,p
for p,h in read(R/'AUDIT-FREEZE.json')['pins'].items():assert sha(p)==h,p
result=dict(complete=True,worker='W022',experiment_count=1,verdict='REJECT_PROSPECTIVE_TEST',scientific_failure=True,setup_failure_resolved_before_calibration=True,partial_coverage=True,development_eligible=False,true_acceptance=False,
 model_class='Parallel complete acceptedE056 and physicalCayley wet cascades, globally constant convex wet blend; exact alpha0 path.',
 selected_alpha=measured['selected_alpha'],selected_trial=measured['selected_trial'],optimizer_evaluations=t['evaluations'],training_streams=plan['training_names'],training_baseline_mean_mse=t['baseline_objective'],training_selected_mean_mse=t['selected_objective'],training_mse_fraction_improvement=audit['training_fraction_improvement'],
 reserved_panel=plan['reserved_panel'],reserved_fast_targets=plan['reserved_target_cases'],coverage=v['coverage'],total_metric_records=audit['original_records']+audit['supplemental_aliases'],
 baseline_strict_records_retained=audit['baseline_strict_records_retained'],strict_losses=len(v['strict_losses']),material_regression_records=len(v['material_regressions']),material_original_records=len(v['material_regressions'])-audit['material_alias_records'],material_supplemental_aliases=audit['material_alias_records'],material_records_by_case=audit['material_records_by_case'],
 clipping_increase_cases=len({q['case'] for q in v['clipping_count_increases']}),clipping_increase_entries=v['clipping_count_increases'],positive_delta_records=len(v['all_positive_delta_records']),nonfinite_cases=len(v['invalid_cases']),
 panel_means=v['panel_means'],target_means=v['target_means'],target_fraction_improvements=audit['target_relative_improvements'],prospective_fast_target_pass=False,panel_regression_gates_pass=False,full248_evaluated=False,unevaluated_nested_groups=v['unevaluated_groups'],
 engineering=dict(normal_and_asan_ubsan_pass=True,physical_static_rows_per_build=480,physical_section_cycles_per_build=144,domain_rows_per_build=2025,endpoint_contract_per_build=dict(block=18,reset=6,neutrality=6,onset=6,api_latency_zero=True),selected_contract_and_original_live_tests_normal_and_sanitized=8,alpha0_bitexact_cached_currentE056_streams=21),
 source_scope='Only owned lane; original7otherDSPheaders incl acceptedlive_shelf unchanged. Exact physical20c04 state equation in new namespace; one added physical15shelf array and blend plumbing. No production/native-wrapper changes.',
 resources=resources,novelty='Complete output-parallel cascades; distinct from single physical replacement and Q-specific hybrid section replacement.',
 setup_correction='Original parity predicate compared raw-output SHA against .npy-file SHA. Original failure retained; additive run_v2 compares actual cached uint32 samples/raw hashes. Correction frozen before first calibration; model/gates/budget unchanged.',
 candidate_audio_arrays_saved=0,new_reference_calls=0,git_actions=0,device_actions=0,production_edits=0,native387_arm_state_ui_hardwarecpu_listening_fresh_acceptance_not_performed=True,
 evidence={n:dict(path=str(R/n),sha256=sha(R/n)) for n in ['PLAN-FREEZE.json','REPORTING-CORRECTION-FREEZE.json','TRAINING-RESULT.json','CANDIDATE-FREEZE.json','BRANCH-PREFLIGHT-V2.json','ALPHA0-E056-PARITY-V2.json','ENGINEERING-RESULT.json','reserved-validation/RESULT.json','AUDIT.json','RESOURCE-RESULT.json','candidate.patch']},final_pins=str(R/'FINAL-PINS.json'))
dump(R/'RESULT.json',result)
report=f'''# W022 — parallel complete-cascade wet-state homotopy

The single registered global blend is **rejected**. The calibrated coefficient `{measured['selected_alpha']:.17g}` lowers two-stream training mean MSE by {100*audit['training_fraction_improvement']:.6f}%, but reserved Hard/fast analogue mean ABS/RR improves only {100*audit['target_relative_improvements']['absolute_rms']:.6f}% versus the prospective 1% target. The unchanged reserved protection gates also fail. No conditional all248 extension or source promotion occurred.

The model runs two complete 15-shelf, sixth-order audio cascades. Branch A keeps accepted current E056 exactly, including its unity-history rules. Branch B uses prior20c04 physical Cayley states with exactly the same current crossover, canonical Q, pole ratio and common top-band attenuation. Both share the one original 16-band analysis/envelope/bandGain path. Their final wet outputs are combined as `(1-alpha)*wetA + alpha*wetB` before the unchanged master/Mix/ceiling path. The alpha0 branch explicitly returns wetA unchanged. There is no per-band/signal/rate/control selector, Bypass change, FIFO, staging delay or dynamics retune.

This is distinct from replacing the whole audio branch with physical states and from choosing a realization by Q section. At constant coefficients both branches have the same bilinear LTI transfer. For each physical section, with `A0=[[-k,-1],[1,0]]`, `g=zero*ratio` and `h=1/ratio`, `(I-g*A0)*vnew=(I+g*A0)*vold+g*[1,0]*(xprev+x)`, and output is `x+k*(h-1)*v1new+(h²-1)*v2new`. The zero-forcing physical state energy difference is `-g*k*(v1new+v1old)²<=0`. This proves the isolated homogeneous state property, rather than arbitrary forced full-cascade output boundedness or vendor architecture.

The plan froze model, source template, endpoint libraries, engineering binaries, partitions, objective, gates and a14-evaluation budget before test outputs. Evaluation order was alpha0, alpha1, then12 golden-section evaluations on[0,1] (two initial interiors plus10 updates). The objective equally weights whole-stereo waveform MSE from the two complete original48k training programs: `live-active-bus-hard-fast-r48000` (96000 frames) and `auto-active-hard-manual-r048000` (144000 frames). No gain/time/phase fit, trimming, resampling, alignment or clipped-sample exclusion occurs. Every adaptive trial's exact library/source was pinned before its two renders; the selected trial12 library/source and engineering binaries were pinned before reserved output. This is one calibration experiment and one worker, not14 workers. Golden section supplies an observed minimum, not a global optimum proof.

| Training whole-stream MSE | E056 | Selected |
| --- | ---: | ---: |
| Hard/fast48k | 0.000465028496736 | 0.000460408338643 |
| Hard/Manual48k | 1.47127623776e-7 | 1.47127620292e-7 |
| Equal-stream mean | {t['baseline_objective']:.12g} | {t['selected_objective']:.12g} |

The reserved set is the default19 union the three W003 rate analogues, explicitly deduplicated to21, then excluding the two training streams: **19 unique reserved streams**. Its fast targets are the44.1k and96k analogues; the48k counterpart is training. These are rate analogues of one multitone generator, not independent music. Every original window, zero-energy flag, control boundary and both clipping conventions is retained. Coverage is19 full records,721 original named records and2 supplemental prefix aliases:740 original records/742 including aliases. All57 baseline strict records remain strict;12 zero-reference records remain flagged.

| Reserved whole-stream means | E056 | Selected |
| --- | ---: | ---: |
| Panel ABS | {v['panel_means']['baseline']['absolute_rms']:.12g} | {v['panel_means']['candidate']['absolute_rms']:.12g} |
| Panel RR | {v['panel_means']['baseline']['relative_rms']:.12g} | {v['panel_means']['candidate']['relative_rms']:.12g} |
| Fast analogue ABS | {v['target_means']['baseline']['absolute_rms']:.12g} | {v['target_means']['candidate']['absolute_rms']:.12g} |
| Fast analogue RR | {v['target_means']['baseline']['relative_rms']:.12g} | {v['target_means']['candidate']['relative_rms']:.12g} |

There are **0 strict losses,56 material record regressions (55 original plus1 supplemental alias), and2 cases with increased unexpected clipping**. Both conventions agree: mixed Knee guard09 rises4292→4485 channel samples; Soft192k Auto guard rises2978→3093. The case08 first480 interval RR worsens0.0368002000483→0.0442559906860 and peak0.273612357676→0.312783002853. Its two original named aliases and supplemental alias remain separately reported, rather than treated as three independent defects. Thirty-nine material records occur in Priority/Tilt automation. All467 records with any positive ABS/RR/peak delta are retained. No nonfinite output occurs. Mandatory q2 remains clip-free but its RR worsens0.220600723414→0.222522848302. Panel ABS/RR means worsen, so no aggregate or target benefit can waive the failures. Nested193/195/199/224/248 means remain unevaluated.

Normal and ASan+UBSan physical preflight both pass480 static-transfer/reset/onset rows,144 switching-state cycles and2025 domain checks. Maximum static error is9.81180647841e-9, at most0.236736 of the frozen `1e-8+1e-8*acceptedPeak` limit; maximum squared transition singular value is1.0000000000000007. Endpoint1 custom contracts pass18 block-partition comparisons,6 resets,6 exact Threshold0 neutrality cases and6 input-relative onset cases over six rates in each build. The selected model repeats those contracts and the original Live dynamics/observed-controls/stability tests, all normal+sanitized. API latency is0. These checks establish the defined implementation's engineering properties on that coverage, not sonic acceptance, global LTV stability or hardware CPU behavior.

The alpha0 endpoint reproduces all21 training/reserved-union cached E056 streams uint32-exactly. The first parity guard instead compared a raw sample SHA with a `.npy` file SHA and incorrectly flagged every case. The original error and false predicate results are preserved. `REPORTING-CORRECTION-FREEZE.json` precedes all calibration outputs and authorizes only an additive corrected runner comparing actual cached uint32 samples and matching raw hashes. No model, partition, budget, tolerance or failed result was replaced. The completed same-worker independent scalar/source audit rechecks all14 golden positions, objectives, selection, source/library pins, every742 record's protection decisions, clipping counts, flags, means and resource evidence. Independent `math.fsum` means differ by at most6.94e-18; it is not a second reference capture.

This model has real cost: **two complete synthesis audio-filter branches**,45 extra stereo physical sections plus their per-sample coefficient/state work and two wet weighted sums, while sharing the detector. Apple arm64 `sizeof(Dynamics)` rises245136→250896 bytes, **+5760 bytes**. No hardwareCPU measurement was performed. Added processing allocates no per-sample memory and adds no audio FIFO.

Only this owned lane was written. All seven other original DSP headers, including accepted `live_shelf.hpp`, remain byte-identical. No Waves/reference load, production/UI/native-wrapper edit, Git/index action, device/install/restart or global-plugin change occurred. All renders were casewise and discarded after scalar scoring; no audio/sample arrays were saved. No fresh reference, actual387native/ARM/state/UI, hardwareCPU, listening or identity acceptance is claimed. The patch remains a rejected private experiment.
'''
(R/'REPORT.md').write_text(report)
# All producer processes/logs are closed before this final seal. Do not edit lane files afterward.
pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W022',all_writers_closed=True,files=len(pins),total_file_bytes=sum((R/p).stat().st_size for p in pins),pins=pins))
