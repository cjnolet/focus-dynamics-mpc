from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
m=read(R/'MEASURED-RESULT.json');p=read(R/'PLAN-FREEZE.json');t=read(R/'TRAINING-RESULT.json');a=read(R/'AUDIT.json');v=m['validation'];n=read(R/'NOVELTY-INVENTORY.json')
assert a['passed']
result=dict(m)
result.update(verdict=v['verdict'],development_eligible=bool(m['full_validation'] and m['full_validation']['development_eligible']),true_acceptance=False,source_promotion=False,coverage=v['coverage'],audit=a,plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),scientific_failure=not(v['primary_target_pass'] and v['panel_regression_gates_pass']),setup_failure=False,limits='Seen cached development references only. No fresh reference/native387/ARM/state/UI/hardwareCPU/listening acceptance. Conditional advanced engineering/full248 only after reserved qualification.')
dump(R/'RESULT.json',result)
tm=v['target_means'];pm=v['panel_means'];gain=100*(1-t['selected_objective']/t['baseline_objective'])
improve=lambda k:100*(1-tm['candidate'][k]/tm['baseline'][k])
report=f'''# W035 — global compression-exponent calibration

The registered model is **{v['verdict']}**. The selected single global exponent is **{m['selected_eta']:.17g}**, binary64 bits `{m['actual_double_bits']:016x}`, trial {m['selected_trial']} of16. This is one calibration experiment, with no source promotion or true acceptance claim.

After the unchanged Hard/Soft/interpolated-Knee shaped gain, calibrated = shaped at eta1, otherwise pow(shaped,eta). The existing ThresholdAmplitude^8 floor and final [1e-20,1] clamp follow this operation. One eta in[.5,1.25] applies to every band, rate, signal, Knee and control. The explicit eta1 branch returns original shaped; unity stays exactly unity. DetectorScale, rectification, envelope law/tables, Threshold/control smoothing, Auto Gain makeup, Priority/Tilt curves, audio shelves, Mix, limiter, routing and state are unchanged. No FIFO/allocation/signal latency was added.

Novelty inventory scans {n['scanned_headers']} prior dynamics headers and finds no exact current-E056 compression-exponent calibration. The prior Amp4 source assessment is confounded, and RMS arms alter detector state/recurrence. W032 changes detector amplitude, while W015/W025 change envelope timing. None is accepted or reclassified by this distinct downstream gain-law test. W011 early/late evidence does not uniquely identify vendor architecture.

The pre-frozen training objective is equal-case full-stereo relative MSE over the same four W02548k streams: oracle02 MID-only Threshold−42 at Speed1/25, canonical Hard/fast and Hard Manual. All16 evaluations completed in the prescribed order: eta1, lower.5, upper1.25, then13 golden-section evaluations. The objective changes {t['baseline_objective']:.12g}→{t['selected_objective']:.12g} ({gain:.6f}% reduction). Exact ties select earliest trial. Search uses binary64 coordinates/literals and does not prove a global optimum. No case-specific gain/time/phase fit, optimized alignment, resampling, trimming or clipped-sample omission occurs. Eta1 reproduces all four original baseline full/named scalar scores exactly.

The selected source/library/patch and exact eta were frozen before reserved output. The fixed19 held-out streams complete {v['coverage']['full']} full, {v['coverage']['original_named']} original named and {v['coverage']['supplemental_prefix_aliases']} supplemental prefix aliases ({a['records']} records). All original windows, projections, zero/undefined flags, q2 and both clipping conventions remain. Reserved44.1/96k Hard/fast mean ABS/RR changes are {improve('absolute_rms'):.6f}% / {improve('relative_rms'):.6f}% reductions; the prospective >=1% target passes={v['primary_target_pass']}.

The unchanged protection gates find **{len(v['strict_losses'])} strict losses, {len(v['material_regressions'])} material records and {len(v['clipping_count_increases'])} increased clipping entries**. Panel regression passes={v['panel_regression_gates_pass']}. All {a['positive_delta_records']} positive-delta records remain. Panel full means: ABS {pm['baseline']['absolute_rms']:.12g}→{pm['candidate']['absolute_rms']:.12g}; RR {pm['baseline']['relative_rms']:.12g}→{pm['candidate']['relative_rms']:.12g}; peak {pm['baseline']['peak_error']:.12g}→{pm['candidate']['peak_error']:.12g}. Means do not override individual vetoes. Full248 evaluated={bool(m['full_validation'])}; advanced engineering/RT pow-cost evaluated={m['advanced_engineering_evaluated']}.

Minimal preflight eta1/bounds and selected eta pass finite/positive/domain, exact eta1 identity and unity endpoints, procedural finite output, envelope/gain bounds and Threshold0 neutral onset/API0 over six rates. Actual eta1 CAPI matches original immutable CAPI procedurally across changing Hard/Soft and other controls before science. The explicit finite-domain argument uses shaped in[0,1] and eta>0, so pow is finite in[0,1] and preserves0/1; the unchanged floor/clamp preserves bandGain bounds. Arbitrarily huge finite audio can still overflow unchanged upstream operations. Causal gain/filter phase is distinct from API/signal latency. Expensive engineering, sanitizer suites and desktop pow cost were conditional on reserved scientific qualification.

The same-worker independent saved-scalar/source audit reconstructs all16 optimizer positions/objectives and earliest selection, binary64 identity, exact model-source edits, {a['unchanged_other_header_comparisons']} unchanged other-header comparisons, every reserved veto and fsum means (max roundoff {a['maximum_fsum_mean_roundoff']:.3g}). It is not a second reference capture or independent-person review. All source/helper/data pins remain unchanged.

Candidate audio was processed/scored/discarded one case at a time; no new candidate audio or dense vectors were saved. No Waves/reference call, production/UI/native-wrapper edit, Git/index action or device action occurred. These references are seen development data; fresh/native387/ARM/state/UI/hardwareCPU/listening/audible-identity acceptance is untested. RESULT.json retains the scalar outcome and FINAL-PINS.json seals local/external dependencies after writers close.
'''
(R/'REPORT.md').write_text(report)
local={str(q):sha(q) for q in R.rglob('*') if q.is_file() and q.name!='FINAL-PINS.json'}
external=dict(p['pins']);external.update(read(R/'CANDIDATE-FREEZE.json')['pins'])
for path,h in external.items():assert sha(path)==h,path
dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),local_files=local,external_files=external,all_writers_closed=True,candidate_audio_arrays_saved=0))
