from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
R=Path(__file__).resolve().parent
o=read(R/'ORACLE-RESULT.json');e=read(R/'ENGINEERING-RESULT.json');a=read(R/'COMPATIBILITY-RESULT.json')
panel=R/('currentmain-scoring' if (R/'currentmain-scoring').exists() else 'currentmain-panel-only')
c=read(panel/'RESULT.json');eligible=bool(o['pass_gate'] and e['pass_gate'] and a['pass_gate'] and c['development_eligible'])
result=dict(complete=True,worker='W019',verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_PROSPECTIVE_TEST',development_eligible=eligible,true_acceptance=False,hypothesis='W010 combined-target latch plus paused analysis/envelope/bandGain during requestedBypass; continuous wet audio/control states.',oracle=o,engineering=e,active_identity=a,canonical=c,coverage_limits='Seen development only; no W018 references/new oracle/native387/ARM/UI/state/hardware/listening acceptance.',candidate_audio_arrays_saved=0,new_reference_calls=0,production_git_device_changes=0)
dump(R/'RESULT.json',result)
m=c.get('panel_means',read(panel/'PANEL.json')['panel_means'] if (panel/'PANEL.json').exists() else {})
report=f'''# W019: pause the detector during requested Bypass

{'Development qualifier; independent root review remains required.' if eligible else 'Rejected for development promotion.'} One fixed global model retains exact W010 combined gain-target latch and squared requested-Bypass blend, while skipping only the entire 16-band sidechain analysis/envelope/bandGain loop during requested Bypass. Analysis filter memories, energy and bandGain hold. ThresholdDrive/Amplitude/Knee smoothers, Speed/curve setters, audio shelves, held-target gain smoother and meters continue. Initially bypassed bandGain remains unity. No wet-control latch, nested ceiling, audio-filter pause, reset, added constant, FIFO, staging or delay was introduced.

All18 previously seen neutral oracle programs were scored with original full waveforms and named windows; {o['records']} records total. Oracle01>=1percent ABS/RR useful improvement gate: {o['oracle01']['target1percent']}. Oracle01 regression gate: {o['oracle01']['regression_gates_pass']}; oracle04 regression gate: {o['oracle04']['regression_gates_pass']}. All records strict: oracle01 {o['oracle01']['all_records_strict']}, oracle04 {o['oracle04']['all_records_strict']}. Oracle01 meanRR {o['oracle01']['means']['baseline']['relative_rms']:.12g} -> {o['oracle01']['means']['candidate']['relative_rms']:.12g}; oracle04 {o['oracle04']['means']['baseline']['relative_rms']:.12g} -> {o['oracle04']['means']['candidate']['relative_rms']:.12g}. All36 block1/37-versus128 comparisons pass: {o['oracle01']['block_pass'] and o['oracle04']['block_pass']}.

Canonical coverage {c['coverage']['full']} streams; full248 {c['full248_evaluated']}. Panel regression gate {c['panel_regression_gates_pass']}; strict losses {len(c['strict_losses'])}; material records {len(c['material_regressions'])}; clipping-count increases {len(c['clipping_count_increases'])}. Every original failure and named window, including the simultaneous-control LEAVE-Bypass guard, remains in RESULT.json and the canonical scalar files. Mean improvements never override individual gates.

Engineering executables pass: {e['pass_gate']}. All{a['cases']} nonBypass canonical/procedural comparisons ({a['channel_samples']} channel samples) are bitexact currentE056: {a['pass_gate']}. The dedicated pause test checks actual internal analysis filter states/envelopes/bandGain hold, initialBypass unity, audio filters and control/mastergain clocks continue, resume on first active sample, zero blocks, partitions1/37/128/511, reset/fresh identity, process/reset allocations0 and CAPIlatency0, normally and ASan+UBSan. Existing core/controls/stability also run normally and sanitized. Scientific CAPI latency remains0 at every original event.

The exact plan/model/source/library/gates were frozen before scientific output, without reading W018's new MID-history references. Full waveforms use freshcore raw128 at original boundaries; no alignment/gain/time/phase fitting, masks, resampling, resets/priming or clipped-sample omission. Candidate audio was discarded casewise; only scalar metrics and hashes remain. No Waves/reference loads, Git/device/production edits or native387/ARM/UI/state/hardware/listening acceptance. Vendor architecture and audible identity are unproved. See RESULT.json for full failures and FINAL-PINS.json for the closed audit.
'''
(R/'REPORT.md').write_text(report)
for p,h in read(R/'PLAN-FREEZE.json')['pins'].items():assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():assert sha(p)==h,p
pins={str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed=True,pins=pins))
