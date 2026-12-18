from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast

R = Path(__file__).resolve().parent
ast.parse(Path(__file__).read_text())
plan = read(R/'PLAN-FREEZE.json')
for p,h in plan['pins'].items():
    assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p)==h,p
for n,h in read(R/'CANDIDATE-BUILDS.json')['artifacts'].items():
    assert sha(R/n)==h,n
for p,h in read(R.parent/'BASELINE.json')['source_pins'].items():
    assert sha(p)==h,p
oracle=read(R/'ORACLE-RESULT.json')
engineering=read(R/'ENGINEERING-RESULT.json')
compat=read(R/'COMPATIBILITY-RESULT.json')
canonical=read(R/'currentmain-scoring/RESULT.json')
panel=read(R/'currentmain-scoring/PANEL.json')
guard=read(R/'currentmain-scoring/cases/fresh-knee09-limiting-mixed-guard-r96000.json')
def select(label):
    return {v:next(z for z in guard[v]['records'] if z['label']==label) for v in ['baseline','candidate']}
assert oracle['pass_gate'] and engineering['pass_gate'] and compat['pass_gate']
assert len(canonical['strict_losses'])==len(canonical['material_regressions'])==0
assert len(canonical['clipping_count_increases'])==2
assert canonical['coverage']['full']==19 and not canonical['full248_evaluated']
external={}
external_pins={}
for name in ['W016','W010']:
    root=R.parent/('oracle04-'+name+'-replay')
    execution=read(root/'EXECUTION-FREEZE.json')
    for p,h in execution['pins'].items():
        assert sha(p)==h,p
    external[name]=read(root/'RESULT.json')
    for p in [root/'EXECUTION-FREEZE.json',root/'RESULT.json']:
        external_pins[str(p)]=sha(p)
assert read(R.parent/'oracle04-W016-replay/EXECUTION-FREEZE.json')['candidate_library_sha256']==sha(R/'libcandidate.dylib')
assert external['W016']['regression_gates_pass'] and not external['W016']['all_candidate_records_strict']
assert external['W010']['regression_gates_pass'] and external['W010']['all_candidate_records_strict']
assert not [p for p in R.rglob('*') if p.is_file() and p.suffix.lower() in ['.npy','.f32','.f64','.wav','.aif','.aiff','.flac']]
result=dict(
    complete=True,worker='W016',verdict='REJECT_CLIPPING_REGRESSION_AND_ROOT_MECHANISM_CONTRADICTION',
    scientific_failure=True,setup_failure=False,partial_coverage=True,development_eligible=False,
    accepted=False,fresh_acceptance=False,
    baseline_commit=plan['baseline_commit'],hypothesis=plan['hypothesis'],
    exact_model=plan['exact_model'],chronology_correction=plan['chronology_correction'],
    frozen_candidate=dict(library=str(R/'libcandidate.dylib'),sha256=sha(R/'libcandidate.dylib'),
        plan_sha256=sha(R/'PLAN-FREEZE.json'),source_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json')),
    initial_oracle=oracle,
    canonical=dict(coverage=canonical['coverage'],full248_evaluated=False,
        strict_losses=canonical['strict_losses'],material_regressions=canonical['material_regressions'],
        clipping_count_increases=canonical['clipping_count_increases'],invalid_cases=canonical['invalid_cases'],
        panel_regression_gates_pass=False,primary_target_pass=canonical['primary_target_pass'],
        means=panel['panel_means'],target=panel['target_means'],
        bypass_entry_20ms=select('control-2-post20ms'),bypass_exit_20ms=select('control-3-post20ms'),
        bypass_segment=select('segment-3'),postexit_segment=select('segment-4'),
        conditional_stop='Full248 not earned: percase unexpectedclipcount4292->4447, +155 at both reporting conventions.'),
    engineering=engineering,nonbypass_compatibility=compat,
    independent_root_mechanism=dict(
        outside_original_initial_gates=True,read_only_after_candidate_freeze=True,owner='root',
        interpretation='New8 SIDE-only AG/Threshold/Knee-duringBypass programs contradict pureOutput-only target gating: W016 improves E056 but is not allstrict; exactW010 combinedtarget gating is allstrict on SAME8. This does not accept W010, which retains its canonical limiting failure, or prove vendor internals.',
        W016=external['W016'],W010=external['W010'],pins=external_pins),
    original_failures_preserved=['W007','W010','W013','W014'],
    next_scope='Root owns subsequent active-MID/strong-limiter and setter-delivery identification. No fallback model tested here.',
    source_api_limits='Nominal CAPI only; no native387/ARM/state/UI/hardwareCPU/roundtrip/listening acceptance. Public wrapper/UID/IDs/state/version unchanged because no wrapper/production edits.',
    new_reference_calls=0,candidate_audio_arrays_saved=0,production_source_changes=0,git_mutations=0,device_changes=0)
dump(R/'RESULT.json',result)
report='''# W016: hold manual Output only during Bypass

Rejected for development promotion. The frozen candidate passes the ten existing neutral mechanism probes but fails the unchanged current-main19 clipping gate. Root's separate eight-probe discrimination also contradicts this pure manual-Output-only latch as the reference mechanism. No fallback or full248 run followed.

The candidate starts from exact current E056 and holds one sanitized manual Output dB value, reset to0dB and updated only on active requests. AutoGain makeup continues to use current requested Threshold/Knee/AutoGain. The existing20ms linear-amplitude gain state runs continuously toward amplitude(heldOutput+currentMakeup). EXACT W01020ms blend and squared requested-Bypass blend remain; all wet controls/states otherwise remain live. There is no wet-control latch, nested ceiling, changed constant, staging, audioFIFO, added delay or process allocation.

Chronology is explicit in the pre-output plan: Bypass runs128352..184992 in fresh-knee09-limiting-mixed-guard-r96000. At128352, requested control index3 enters Bypass and Auto becomes Manual. At184992, requested control index4 LEAVES Bypass and Manual becomes Auto. Thus control-3-post20ms184992..186912 is a bypass EXIT. Original W010/W013 reports that call it entry remain untouched; this lane corrects that description rather than rewriting evidence.

All ten original48/96k oracle01 programs (750 full/named records) pass unchanged strict/material/clipping/mean gates and the external>=1percent ABS/RR useful gate. Outputs are bitexact W010, as expected because those probes keep makeup zero. MeanABS .000268569432211 ->7.38815519819e-8; meanRR .010815201682 ->2.88049754364e-6. Twenty block1/37-versus128 comparisons are bitexact, finite and APIlatency0. This establishes no distinction between the two target-latch models.

The default19 panel retains825 original named records and2 supplemental aliases. It has zero strict losses, zero material records and improving primary means: ABS .0348632736672 ->.0348450386049; RR .111691866842 ->.111656787137. Canonical live-bypass target metrics are unchanged and pass the predeclared zero-fraction requirement. However, unexpected clipped channel samples in fresh-knee09 increase4292 ->4447, +155 at both .989999 and legacy .99 conventions. These are two conventions for one physical percase failure; improved means do not override it. Full248/nested groups were not released.

At the correct bypass-exit20ms window, RR .316214106803 ->.317780753266, ABS .183153240674 ->.184060652362, peak .469323500991 ->.437273830175. The small RR increase stays below the original material bound. At bypass-entry20ms, RR improves .310787420904 ->.0755796725632 and peak .333210766315 ->.0531359335873. This partly reduces the old failure but does not meet the clipping gate. The report does not infer the location of the added clipped samples from these aggregate windows.

All eight engineering executables pass normally and under ASan+UBSan. The prospective Output-latch test completes32881 checks per build, zero failures and zero process/reset allocations. It covers44.1/48/96/192kHz, initially active/bypassed streams, blocks1/37/128/511, bypass-only Output edits, live makeup changes, zero-block nonmutation, reset versus fresh and APIlatency0. Independent SIDE-only transfer algebra has maximum error0 at all four rates. All25 nonBypass canonical/procedural streams (6,896,590 channel samples) are bitexact exactE056.

Separately, after this candidate was frozen, root replayed eight new SIDE-only programs with AutoGain on/off, Threshold and Knee changes while bypassed. W016 passes their ordinary regression gates versus E056 and improves meanRR .0326818697438 ->.0201994018503, but is not allstrict. ExactW010 combined-target gating on the SAME eight programs is allstrict with meanRR5.96733889930e-6. This contradicts the pure manual-Output-only explanation despite W016's partial improvement versus E056. These root-owned outcomes are pinned as an external mechanism addendum, not substituted into this lane's original initial gates. W010 retains its own canonical limiting failure and is not accepted by this comparison; vendor internals and setter-delivery confounds remain distinct questions.

Exact model/equations/source/data/order/gates and library were frozen before candidate output. Full waveforms and original windows were scored without fitting gain/time/phase, alignment, masks, resampling, added resets/priming or clipped-sample omission. Candidate audio was discarded casewise and never saved. No reference/plugin loads, Git/production/wrapper/device changes, native387/ARM/state/UI/hardware/listening tests were performed by this lane. Engineering success, partial regression improvement and model identity are separate findings. See RESULT.json and FINAL-PINS.json for closed scalar evidence and hashes.
'''
(R/'REPORT.md').write_text(report)
for p in R.rglob('*.json'):
    json.dumps(read(p),allow_nan=False)
for p in R.glob('*.py'):
    ast.parse(p.read_text())
files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,
    candidate_audio_arrays_saved=0,files=files,external_pins=external_pins,
    original_source_pins_verified=True,plan_pins_verified=True))
