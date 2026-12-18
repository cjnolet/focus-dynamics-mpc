from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
R = Path(__file__).resolve().parent
o = read(R/'ORACLE-RESULT.json')
e = read(R/'ENGINEERING-RESULT.json')
a = read(R/'COMPATIBILITY-RESULT.json')
panel = R/('currentmain-scoring' if (R/'currentmain-scoring').exists() else 'currentmain-panel-only')
c = read(panel/'RESULT.json')
eligible = bool(o['pass_gate'] and e['pass_gate'] and a['pass_gate'] and c['development_eligible'])
parent_failures = {name:dict(path=str(R.parent/name/'RESULT.json'), sha256=sha(R.parent/name/'RESULT.json'), verdict=read(R.parent/name/'RESULT.json')['verdict']) for name in ['W010-bypass-gain-clock','W013-bypass-wet-target-latch','W019-bypass-detector-pause']}
result = dict(complete=True, worker='W021', verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_PROSPECTIVE_TEST', development_eligible=eligible, true_acceptance=False,
    hypothesis='Literal union EXACT W013 wet Parameters latch plus EXACT W019 analysis/envelope/bandGain pause; W010 combined gain-target latch and squared Bypass blend retained.',
    oracle=o, engineering=e, active_identity=a, canonical=c, parent_rejections_preserved=parent_failures,
    guard_chronology='control-3-post20ms184992..186912 is LEAVE Bypass; Bypass128352..184992.',
    coverage_limits='Seen development only. W018/05 not read by worker; no new oracle/native387/ARM/UI/state/hardware/listening acceptance.',
    candidate_audio_arrays_saved=0, new_reference_calls=0, production_git_device_changes=0)
dump(R/'RESULT.json', result)
failures = '\n'.join(f"- {v['case']} / {v['window']['label']} {v['window']['bounds']}: RR {v['baseline']['relative_rms']:.12g} -> {v['candidate']['relative_rms']:.12g}; peak {v['baseline']['peak_error']:.12g} -> {v['candidate']['peak_error']:.12g}." for v in c['material_regressions']) or '- None.'
clipping = '\n'.join(f"- {v['case']} threshold {v['convention']}: {v['baseline']} -> {v['candidate']} channel samples." for v in c['clipping_count_increases']) or '- None.'
report = f'''# W021: literal wet-target latch and detector-pause interaction

{'Development qualifier; independent root review remains required.' if eligible else 'Rejected for development promotion.'} One globally frozen candidate is the literal union of exact W013 and W019: hold sanitized wet Parameters during requested Bypass and pause the entire analysis/envelope/bandGain loop. Exact W010 combined gain-target latch and squared bypass Mix remain. Audio shelves, gain and meter clocks continue; Threshold/Knee states and Speed/curve setters use held W013 Parameters. No custom constants, variants, reset, case selector, audio-filter pause, FIFO, staging or added latency were introduced. The source differs from W013 by the single exact W019 loop guard.

All18 seen neutral oracle01+04 programs and {o['records']} full/named records were retained. Oracle01 meanABS {o['oracle01']['means']['baseline']['absolute_rms']:.12g} -> {o['oracle01']['means']['candidate']['absolute_rms']:.12g}; meanRR {o['oracle01']['means']['baseline']['relative_rms']:.12g} -> {o['oracle01']['means']['candidate']['relative_rms']:.12g}. Its >=1percent ABS/RR useful gate is {o['oracle01']['target1percent']}. Oracle01 regression gate {o['oracle01']['regression_gates_pass']}; oracle04 regression gate {o['oracle04']['regression_gates_pass']}. Oracle04 meanRR {o['oracle04']['means']['baseline']['relative_rms']:.12g} -> {o['oracle04']['means']['candidate']['relative_rms']:.12g}. All36 block1/37-versus128 comparisons pass: {o['oracle01']['block_pass'] and o['oracle04']['block_pass']}.

Canonical coverage {c['coverage']['full']} streams; full248 {c['full248_evaluated']}. Panel regression gate {c['panel_regression_gates_pass']}; strict losses {len(c['strict_losses'])}; material records {len(c['material_regressions'])}; clipping-count increases {len(c['clipping_count_increases'])}. Material failures:

{failures}

Clipping failures (two thresholds are reporting conventions of the same waveform):

{clipping}

The strong-limiting control-3-post20ms frames184992..186912 guard is LEAVE Bypass, with simultaneous Output/Auto/Mix/other control edits; requested Bypass spans128352..184992. Every original alias/window and the rejected W010/W013/W019 parent evidence remain. Mean improvements do not override individual gates, and no fallback or model variant was tried.

All10 engineering executables normal/ASan+UBSan pass: {e['pass_gate']}. The exact W013 latch test and union internal-state test cover cached wet Parameters, analysis/energy/bandGain hold, audio filters and held-target control/gain clocks continuing, initially bypassed state, resume first active sample, blocks1/37/128/511, reset/fresh identity, zero-block nonmutation, finite output, allocations0 and APIlatency0. Existing core/controls/stability pass normally and sanitized. All{a['cases']} nonBypass canonical/procedural comparisons ({a['channel_samples']} channel samples) are bitexact E056: {a['pass_gate']}.

The exact model/source/patch/library/gates were frozen before scientific outputs; W018/05 new references were not read. Original raw128 full waveforms and windows were scored without alignment, fitted gain/time/phase, masking, resampling, resets/priming or clipped-sample omission. Only scalar JSON, hashes, source and private executables remain; candidate audio was discarded casewise. No new Waves/reference load, Git/device/production edit, native387/ARM/UI/state/hardware/listening acceptance or vendor-architecture/sonic-identity claim. See RESULT.json and FINAL-PINS.json.
'''
(R/'REPORT.md').write_text(report)
for p, h in read(R/'PLAN-FREEZE.json')['pins'].items():
    assert sha(p) == h, p
for p, h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p) == h, p
pins = {str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
dump(R/'FINAL-PINS.json', dict(complete=True, all_writers_closed=True, pins=pins))
