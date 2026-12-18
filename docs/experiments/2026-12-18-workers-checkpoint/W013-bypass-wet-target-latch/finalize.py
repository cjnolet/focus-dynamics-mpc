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
result=dict(complete=True,worker='W013',verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else 'REJECT_PROSPECTIVE_TEST',
    scientific_failure=not scored['development_eligible'],setup_failure=False,development_eligible=bool(eligible),true_acceptance=False,
    hypothesis='All requested wetprocessor targets latch duringBypass; their causal states continue; Bypass/Mix remainlive; exactW010 gainclock and squarelaw blend.',
    baseline='Exact currentE056 source24b2344; W007/W010 separatelyrejected and retained.',
    oracle=oracle,engineering=engineering,nonBypass_compatibility=compat,
    canonical=dict(coverage=scored['coverage'],full248_evaluated=scored['full248_evaluated'],panel_regression_gates_pass=scored['panel_regression_gates_pass'],
        primary_target_pass=scored['primary_target_pass'],strict_losses=scored['strict_losses'],material_regressions=scored['material_regressions'],
        clipping_count_increases=scored['clipping_count_increases'],nested_means=scored['nested_means'],panel_means=panel['panel_means']),
    main_discriminator=dict(case=guard['case'],baseline=guard['baseline'],candidate=guard['candidate'],checks=guard['checks']),
    source_scope='Only lane-local source/include/focus/dynamics.hpp changed; all other frozenE056 headers exact; production/Git/wrapper/device untouched.',
    new_reference_calls=0,candidate_audio_arrays_saved=0,
    limits='SEENdevelopment only; no vendorarchitecture/audibility/identity claim, actual387/nativeFP/ARM/state/UI/hardware/freshreference acceptance notperformed.')
dump(R/'RESULT.json',result)
mm=oracle['means'];pm=panel['panel_means']
text=f'''# W013: bypass wet-control target latch

{'Development qualifier only; root acceptance remains required.' if eligible else 'Rejected for promotion.'} One globally frozen candidate extends W010 by caching sanitized wetprocessor Parameters from the last active request, or the first nonempty request when initially bypassed. While bypassed, cached Threshold, Auto Gain, Output, Speed, Knee, Priority, Tilt, frequency, shape and Priority enable feed the ordinary target computations. Requested Bypass and Mix remain live. Detectors, shelves, gain and envelope states keep running. The exact W010 20ms gain clock and squared bypass Mix law are retained. No constant, nested ceiling, detector freeze, staging, audioFIFO or added latency was introduced.

All ten existing48/96k oracle programs are SEEN development. Their primary meanABS is {mm['baseline']['absolute_rms']:.12g} → {mm['candidate']['absolute_rms']:.12g}; meanRR {mm['baseline']['relative_rms']:.12g} → {mm['candidate']['relative_rms']:.12g}. Oracle pass: {oracle['pass_gate']}; all10 outputs remain bitexact to W010: {oracle['W010_neutral_and_block_compatibility']}. Original raw128 processing and all750 full/named records remain scored; candidate arrays were discarded casewise.

The unchanged default19 canonical panel evaluated {scored['coverage']['full']} streams. Panel regression gates: {scored['panel_regression_gates_pass']}; strict losses: {len(scored['strict_losses'])}; material records: {len(scored['material_regressions'])}; clipping-count increases: {len(scored['clipping_count_increases'])}. Primary panel meanABS {pm['baseline']['absolute_rms']:.12g} → {pm['candidate']['absolute_rms']:.12g}; meanRR {pm['baseline']['relative_rms']:.12g} → {pm['candidate']['relative_rms']:.12g}. The complete strong-limiting simultaneous-control discriminator and every original window are retained in RESULT.json/currentmain-scoring. Full248 evaluated: {scored['full248_evaluated']}; no gate was waived to broaden coverage.

All {len(engineering['tests'])} engineering executables normal/ASan+UBSan pass: {engineering['pass_gate']}. The prospective latch test covers four rates, initialBypass, variable blocks1/37/128/511, bypass-only wetcontrol edits, reset versus fresh, zero-block nonmutation, finite output, APIlatency0 and process/reset allocation count0. All {compat['cases']} nonBypass canonical/procedural comparisons ({compat['channel_samples']} channel samples) are bitexact to exactE056: {compat['pass_gate']}. Oracle blocks1/37/128 are bitexact.

This is a mechanistic development test, not independent fresh acceptance or proof of the vendor's internal architecture. Actual387/nativeFP/ARM/state/UI/hardware/listening coverage was not run. ExistingW007/W010 failures remain untouched. No reference calls, production source, Git, wrapper, device or dense candidate arrays were changed/saved. PLAN-FREEZE, candidate/source/library and execution freezes preceded outputs. See RESULT.json for exact failures/metrics and FINAL-PINS.json for the closed audit.
'''
(R/'REPORT.md').write_text(text)
for p,h in read(R/'PLAN-FREEZE.json')['pins'].items():assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():assert sha(p)==h,p
files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed=True,files={str(p.relative_to(R)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
