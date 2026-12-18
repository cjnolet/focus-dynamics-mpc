from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json,datetime
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
m=read(R/'MEASURED-RESULT.json');p=read(R/'PLAN-FREEZE.json');t=read(R/'TRAINING-RESULT.json');a=read(R/'AUDIT.json');v=m['validation']
assert a['passed']
result=dict(m)
result.update(verdict=v['verdict'],development_eligible=bool(m['full_validation'] and m['full_validation']['development_eligible']),true_acceptance=False,source_promotion=False,coverage=v['coverage'],audit=a,plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),scientific_failure=not(v['primary_target_pass'] and v['panel_regression_gates_pass']),setup_failure=False,limits='Seen cached development references only. No fresh reference/native387/ARM/state/UI/hardwareCPU/listening acceptance. Conditional advanced engineering/full248 only after reserved qualification.')
dump(R/'RESULT.json',result)
tm=v['target_means'];pm=v['panel_means'];gain=100*(1-t['selected_objective']/t['baseline_objective'])
improve=lambda k:100*(1-tm['candidate'][k]/tm['baseline'][k])
report=f'''# W032 — global detector-scale calibration

The registered single-parameter model is **{v['verdict']}**. The selected search coordinate is **{m['selected_scale']:.17g}**, actual binary32 detectorScale **{m['actual_float_scale']:.17g}** (bits `{m['actual_float_bits']:08x}`), trial {m['selected_trial']} of16. No source promotion or true acceptance is claimed.

Only `static constexpr float detectorScale` changes from original `1.00953175f`. All analysis filters, transient/envelope law, coefficient tables/interpolation, curves, gain expressions, shelves, controls, routing and state remain exact source. There is no added FIFO, allocation or latency. The original literal and immutable library are reused for trial0 and reproduce all four original baseline full/named scores exactly.

The plan froze one global scalar in[.9,1.1], four48k full-stereo streams and equal-case relative MSE: two root oracle02 MID-only Threshold−42 at Speed1/25, canonical Hard/fast and Hard Manual. Sixteen evaluations are baseline, bounds, then13 golden-section evaluations. Actual float values/bits/literals/source/library hashes are retained, and exact objective ties select the earliest trial. Training objective changes {t['baseline_objective']:.12g}→{t['selected_objective']:.12g} ({gain:.6f}% reduction). This finite-budget search does not prove global optimality or vendor architecture. No per-case gain/time/phase/alignment/resampling/trimming or clipped-sample omission is used.

The frozen19 reserved streams complete {v['coverage']['full']} full, {v['coverage']['original_named']} original named and {v['coverage']['supplemental_prefix_aliases']} supplemental prefix aliases ({a['records']} total records). All original bounds, projections, reference-zero flags and both clipping conventions remain. Target44.1/96k Hard/fast mean ABS/RR reductions are {improve('absolute_rms'):.6f}% / {improve('relative_rms'):.6f}%; prospective target pass={v['primary_target_pass']}.

Unchanged protection gates find **{len(v['strict_losses'])} strict losses, {len(v['material_regressions'])} material records and {len(v['clipping_count_increases'])} increased clipping entries**. Panel regression pass={v['panel_regression_gates_pass']}. All {a['positive_delta_records']} records with any positive ABS/RR/peak delta are retained. Panel full means: ABS {pm['baseline']['absolute_rms']:.12g}→{pm['candidate']['absolute_rms']:.12g}, RR {pm['baseline']['relative_rms']:.12g}→{pm['candidate']['relative_rms']:.12g}, peak {pm['baseline']['peak_error']:.12g}→{pm['candidate']['peak_error']:.12g}. Means never override record/clipping vetoes. Full248 evaluated={bool(m['full_validation'])}; advanced engineering evaluated={m['advanced_engineering_evaluated']}.

Minimal preflight baseline/bound constants and the selected constant pass finite positive-domain/coefficients, procedural finite output, envelope/gain bounds and Threshold0 neutral onset/API0 over six rates. Scale is applied to causal detector amplitude; this can change gain trajectory/composite phase without adding signal latency. The expensive engineering suite was prospectively deferred until scientific qualification.

Novelty inventory scans {read(R/'NOVELTY-INVENTORY.json')['scanned_headers']} prior headers and finds no identical current-E056 scalar-only calibration. Prior20d16 analytic per-band center/energy/overlap normalization, detector-frequency timing and whole-bank vector projection change different mechanisms; timing-only W015/W025 retain the original scale. This experiment neither repeats nor accepts those candidates.

Independent saved-scalar/source audit reconstructs all16 optimizer positions, earliest-argmin selection, binary32 identities, every single-constant source change, all reserved gate/clip decisions and fsum means (max roundoff {a['maximum_fsum_mean_roundoff']:.3g}); other {a['unchanged_other_header_comparisons']} header comparisons are exact. This is a same-worker audit, not a second reference capture or independent-person review. Source/data/helper pins remain unchanged.

No Waves load/new reference query, Git/index action, production/UI/native-wrapper edit or device action occurred. Candidate output was discarded casewise after scalar scoring; no candidate audio or dense sample vectors were saved. These are seen development references. Fresh/native387/ARM/state/UI/hardwareCPU/listening/audible identity acceptance remains untested. RESULT.json and reserved-validation/RESULT.json retain all vetoes; FINAL-PINS.json seals writers after completion.
'''
(R/'REPORT.md').write_text(report)
local={str(q):sha(q) for q in R.rglob('*') if q.is_file() and q.name!='FINAL-PINS.json'}
external=dict(p['pins']);external.update(read(R/'CANDIDATE-FREEZE.json')['pins'])
for path,h in external.items():assert sha(path)==h,path
dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),local_files=local,external_files=external,all_writers_closed=True,candidate_audio_arrays_saved=0))
