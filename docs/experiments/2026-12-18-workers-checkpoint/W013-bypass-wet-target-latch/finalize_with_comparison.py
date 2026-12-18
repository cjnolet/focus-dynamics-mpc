from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *

R=Path(__file__).resolve().parent
oracle=read(R/'ORACLE-RESULT.json')
engineering=read(R/'ENGINEERING-RESULT.json')
compat=read(R/'COMPATIBILITY-RESULT.json')
scored=read(R/'currentmain-scoring/RESULT.json')
panel=read(R/'currentmain-scoring/PANEL.json')
gate=oracle['pass_gate'] and engineering['pass_gate'] and compat['pass_gate']
eligible=gate and scored['development_eligible']
guard=read(R/'currentmain-scoring/cases/fresh-knee09-limiting-mixed-guard-r96000.json')
w10=read(R.parent/'W010-bypass-gain-clock/currentmain-scoring/cases/fresh-knee09-limiting-mixed-guard-r96000.json')
failure=next(v for v in scored['material_regressions'] if v['case']==guard['case'])
record_index=failure['record']
comparison=dict(case=guard['case'],window=failure['window'],
    E056=guard['baseline']['records'][record_index],
    rejected_W010=w10['candidate']['records'][record_index],
    W013=guard['candidate']['records'][record_index],
    clipping_counts=dict(E056=guard['baseline']['unexpected_clipped_channel_samples'],
        rejected_W010=w10['candidate']['unexpected_clipped_channel_samples'],
        W013=guard['candidate']['unexpected_clipped_channel_samples']),
    interpretation='Allwet target latch partially reduces W010 failure but doesnotfixit; no vendorarchitecture proof or postresultfallback.')
source_identity=[]
for p in sorted((R/'source/include/focus').glob('*.hpp')):
    base=SOURCE/'include/focus'/p.name
    source_identity.append(dict(path=p.name,baseline_sha256=sha(base),candidate_sha256=sha(p),unchanged=sha(base)==sha(p)))
assert [v['path'] for v in source_identity if not v['unchanged']]==['dynamics.hpp']
dump(R/'SOURCE-IDENTITY-RESULT.json',dict(complete=True,only_dynamics_changed=True,headers=source_identity,
    baseline_source_pins_unchanged=all(sha(p)==h for p,h in read(R.parent/'BASELINE.json')['source_pins'].items()),
    no_candidate_arrays=not any(p.suffix in ['.npy','.f32','.f64','.wav','.aiff'] for p in R.rglob('*') if p.is_file())))
result=dict(complete=True,worker='W013',verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else 'REJECT_PROSPECTIVE_TEST',
    scientific_failure=not scored['development_eligible'],setup_failure=False,development_eligible=bool(eligible),true_acceptance=False,
    hypothesis='All requested wetprocessor targets latch duringBypass; their causal states continue; Bypass/Mix remainlive; exactW010 gainclock and squarelaw blend.',
    baseline='Exact currentE056 source24b2344; W007/W010 separatelyrejected and retained.',
    oracle=oracle,engineering=engineering,nonBypass_compatibility=compat,
    canonical=dict(coverage=scored['coverage'],full248_evaluated=scored['full248_evaluated'],panel_regression_gates_pass=scored['panel_regression_gates_pass'],
        primary_target_pass=scored['primary_target_pass'],strict_losses=scored['strict_losses'],material_regressions=scored['material_regressions'],
        clipping_count_increases=scored['clipping_count_increases'],nested_means=scored['nested_means'],panel_means=panel['panel_means']),
    main_discriminator=dict(case=guard['case'],baseline=guard['baseline'],candidate=guard['candidate'],checks=guard['checks']),
    W010_failure_comparison=comparison,
    source_scope='Only lane-local source/include/focus/dynamics.hpp changed; all other frozenE056 headers exact; production/Git/wrapper/device untouched.',
    new_reference_calls=0,candidate_audio_arrays_saved=0,
    limits='SEENdevelopment only; no vendorarchitecture/audibility/identity claim, actual387/nativeFP/ARM/state/UI/hardware/freshreference acceptance notperformed.')
dump(R/'RESULT.json',result)
mm=oracle['means'];pm=panel['panel_means']
text=f'''# W013: bypass wet-control target latch

{'Development qualifier only; root acceptance remains required.' if eligible else 'Rejected for promotion.'} One globally frozen candidate extends W010 by caching sanitized wetprocessor Parameters from the last active request, or the first nonempty request when initially bypassed. While bypassed, cached Threshold, Auto Gain, Output, Speed, Knee, Priority, Tilt, frequency, shape and Priority enable feed the ordinary target computations. Requested Bypass and Mix remain live. Detectors, shelves, gain and envelope states keep running. The exact W010 20ms gain clock and squared bypass Mix law are retained. No constant, nested ceiling, detector freeze, staging, audioFIFO or added latency was introduced.

All ten existing48/96k oracle programs are SEEN development. Their primary meanABS is {mm['baseline']['absolute_rms']:.12g} → {mm['candidate']['absolute_rms']:.12g}; meanRR {mm['baseline']['relative_rms']:.12g} → {mm['candidate']['relative_rms']:.12g}. Oracle pass: {oracle['pass_gate']}; all10 outputs remain bitexact to W010: {oracle['W010_neutral_and_block_compatibility']}. Original raw128 processing and all750 full/named records remain scored; candidate arrays were discarded casewise.

The unchanged default19 canonical panel evaluated {scored['coverage']['full']} streams. Panel regression gates: {scored['panel_regression_gates_pass']}; strict losses: {len(scored['strict_losses'])}; material records: {len(scored['material_regressions'])}; clipping-count increases: {len(scored['clipping_count_increases'])}. Primary panel meanABS {pm['baseline']['absolute_rms']:.12g} → {pm['candidate']['absolute_rms']:.12g}; meanRR {pm['baseline']['relative_rms']:.12g} → {pm['candidate']['relative_rms']:.12g}. The complete strong-limiting simultaneous-control discriminator and every original window are retained in RESULT.json/currentmain-scoring. Full248 evaluated: {scored['full248_evaluated']}; no gate was waived to broaden coverage.

The one physical failure is `fresh-knee09-limiting-mixed-guard-r96000`, `control-3-post20ms`, frames184992..186912. RR increases .316214106803 → .335978818164 (allowed increase .0158107053402; actual .0197647113607). Peak error improves .469323500991 → .445684164762. Unexpected clipped channel samples grow4292 →4461 at both .989999 and .99 conventions:169additional samples, two reporting conventions of one failure. RejectedW010 had RR.380775362442 and4761clipped samples in this same case. W013 partially reduces the W010 failure but still fails the original gates; mean improvement does not override it.

All {len(engineering['tests'])} engineering executables normal/ASan+UBSan pass: {engineering['pass_gate']}. The prospective latch test covers four rates, initialBypass, variable blocks1/37/128/511, bypass-only wetcontrol edits, reset versus fresh, zero-block nonmutation, finite output, APIlatency0 and process/reset allocation count0. All {compat['cases']} nonBypass canonical/procedural comparisons ({compat['channel_samples']} channel samples) are bitexact to exactE056: {compat['pass_gate']}. Oracle blocks1/37/128 are bitexact.

This is a mechanistic development test, not independent fresh acceptance or proof of the vendor's internal architecture. Actual387/nativeFP/ARM/state/UI/hardware/listening coverage was not run. ExistingW007/W010 failures remain untouched. No reference calls, production source, Git, wrapper, device or dense candidate arrays were changed/saved. PLAN-FREEZE, candidate/source/library and execution freezes preceded outputs. See RESULT.json for exact failures/metrics and FINAL-PINS.json for the closed audit.
'''
(R/'REPORT.md').write_text(text)
for p,h in read(R/'PLAN-FREEZE.json')['pins'].items():assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():assert sha(p)==h,p
files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed=True,files={str(p.relative_to(R)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
