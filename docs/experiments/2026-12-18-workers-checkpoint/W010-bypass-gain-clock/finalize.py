from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast

R = Path(__file__).resolve().parent
ast.parse(Path(__file__).read_text())
baseline = read(R.parent / 'BASELINE.json')
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
freeze = read(R / 'CANDIDATE-FREEZE.json')
assert sha(R / 'PLAN-FREEZE.json') == freeze['plan_sha256']
assert sha(R / 'candidate.patch') == freeze['patch_sha256']
for p, h in freeze['source_pins'].items():
    assert sha(p) == h, p
for p, h in read(R / 'PLAN-FREEZE.json')['pins'].items():
    assert sha(p) == h, p
for n, h in read(R / 'CANDIDATE-BUILDS.json')['artifacts'].items():
    assert sha(R / n) == h, n
oracle = read(R / 'ORACLE-RESULT.json')
eng = read(R / 'ENGINEERING-RESULT.json')
scorer = read(R / 'currentmain-scoring/RESULT.json')
rates = {str(sr): read(R / f'oracle-r{sr:06d}/RESULT.json') for sr in [48000, 96000]}
assert oracle['all_train_reserved_pass'] and eng['pass_gate']
assert not scorer['development_eligible'] and not scorer['full248_evaluated']
rows = []
for sr in [48000, 96000]:
    for name, pin in rates[str(sr)]['rows'].items():
        assert sha(pin['path']) == pin['sha256']
        row = read(pin['path'])
        rows.append(row)
        assert all(b['bitexact'] for b in row['blocks'])
        assert all(a['before'] == a['after'] == 0 for a in row['latency'])
assert len(rows) == 10
assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f32')) and not list(R.rglob('*.f64'))
w7 = R.parent / 'W007-bypass-model'
w7_fail = read(w7 / 'oracle-r048000/w002-bypass-r048000-output-history.json')
w10_repair = read(R / 'oracle-r048000/w002-bypass-r048000-output-history.json')
repair = []
rejected_labels = {r['window']['label'] for r in read(w7 / 'RESULT.json')['material_regressions']}
for old, new in zip(w7_fail['candidate']['records'], w10_repair['candidate']['records']):
    if old['label'] in rejected_labels:
        repair.append(dict(label=old['label'], bounds=old['bounds'],
            w007={k: old[k] for k in ['relative_rms', 'absolute_rms', 'peak_error']},
            w010={k: new[k] for k in ['relative_rms', 'absolute_rms', 'peak_error', 'strict']}))
assert len(repair) == 6
decision = dict(
    complete=True, worker='W010', verdict='REJECT_CURRENTMAIN_MATERIAL_AND_CLIPPING_REGRESSION',
    scientific_outcome='Mechanism training+rate-reserve pass; broader current-main panel rejects.',
    setup_failure=False, reporting_error_corrected=True, scientific_failure=True, partial_coverage=True,
    development_eligible=False, production_acceptance=False, source_promoted=False,
    candidate_patch=str(R / 'candidate.patch'), candidate_freeze_sha256=sha(R / 'CANDIDATE-FREEZE.json'),
    library_sha256=sha(R / 'libcandidate.dylib'), baseline_commit=baseline['main_commit'],
    exact_hypothesis='Retain last-active final gain target whileBypassed; continuouslyrun existing20ms gain state towardit. Retain W00720ms Mixstate squared whileBypassed.',
    mechanism={rate: dict(means=d['means'], records=d['records'],
        strict_losses=len(d['strict_losses']), material_regressions=len(d['material_regressions']),
        clipping_increases=len(d['clip_count_increases']), pass_gate=d['pass_gate']) for rate, d in rates.items()},
    w007_segment05_repair=repair,
    currentmain=dict(coverage=scorer['coverage'], panel_means=read(R / 'currentmain-scoring/PANEL.json')['panel_means'],
        primary_target_pass=scorer['primary_target_pass'],
        primary_target='Frozen live-bypass-steps-r48000 remainsbitexacttoE056; no>=1percent targetimprovement.',
        strict_losses=scorer['strict_losses'], material_regressions=scorer['material_regressions'],
        clipping_count_increases=scorer['clipping_count_increases'], invalid_cases=scorer['invalid_cases'],
        full248_evaluated=False),
    engineering=eng,
    coverage=dict(training_streams=5, reserved_rate_streams=5, mechanism_full_plus_named_records=sum(d['records'] for d in rates.values()),
        block_partitions=[1, 37, 128], bitexact_pairwise_block_comparisons=sum(len(r['blocks']) for r in rows),
        zero_latency_event_readbacks=sum(len(r['latency']) for r in rows), reference_mid_exact_zero=all(r['reference_mid_peak'] == 0 for r in rows),
        currentmain_cases=19, all248=0, actual_native387=0, ARM=0, UI_state=0,
        new_reference_calls=0, candidate_audio_arrays_saved=0, listening=0, hardware=0),
    limits=['All48k mechanism data areseen development. Previouslyreserved96k were consumedonlyafterfrozen48k qualification; these do notestablish independentfreshacceptance.',
        'The capturehost resendsall12setters. Changed-onlydelivery remainsuntested; architectureattributionisnotunique.',
        'Canonical CAPI/nominalcontrols scope. Actual387nativeFP,ARM,UI/state,hardwareCPU, savedproject andlistening nottested.',
        'TargetlatchcoverscombinedOutput+AutoGainrequest asone quantity; theirindependentbypass-edgeauthorityisnotidentified.',
        'No candidatefallback orparameterfit. Full248 isunevaluated afterpredeclared19-panel rejection. W007remainsrejected.'],
    next_tests=[
        'Root-only prospective changed-onlysetter probes fromW007 proposal; reproduce Output-history withsamebounds toseparate gainclock fromsettercallbacks.',
        'Prospectively isolate Output/AutoGain changes exactlyonenterBypass versus1samplebefore/after, withpreexistinggainramp, constantSIDE DC andlastactiveMix58%; include manualOutput-only,AutoGain-only andcombinedtargetchanges.',
        'Separately vary simultaneousMixchange onBypass edge atfixedgain, usingoldMix58→newMix14 andtargetgaintransitions; retainfull/namedwaveforms andclipcounts.',
        'Reproduce fresh-knee09 control3 highgainAuto→lowgainManual edge withMID-only,SIDE-only andmixedsignals toseparate gainclock fromchangingwetfilter/compression; root hasreservednewdistinct allwetparameter-targetlatch andnestedceiling-between-innerMix-and-outerBypass lanes. W010 doesnotrunthesemodels.',
        'Any successor candidate mustrerun10now-seenmechanisms andstronglimitingguard beforedefaultpanel/248; root mustobtainnewindependentfreshacceptancebeforepromotion.'])
dump(R / 'RESULT.json', decision)
table = []
for row in rows:
    a, b = row['baseline']['records'][0], row['candidate']['records'][0]
    table.append(f"| {row['name']} | {a['relative_rms']:.9g} | {b['relative_rms']:.9g} |")
report = '''# W010: continuous gain state with bypass-held target

Rejected for promotion. The one frozen global target-latch model repairs W007's rapid Output-history reversal and preserves its Mix improvements in all ten mechanism programs. It then fails the frozen current-main19 panel on one strong-limiting event, with increased error and 469 additional unexpectedly clipped channel samples. No fallback or full248 run followed.

The hypothesis changes what Bypass holds. A scalar `heldGainTarget`, reset to unity, accepts the ordinary Output+AutoGain target only while active. The existing 20ms linear-gain smoother keeps running toward that target on every sample, including Bypass. The ordinary 20ms Mix state targets zero during Bypass, and its square is the effective bypass blend; active blend remains unsquared. This retains W007's Mix law and replaces its rejected whole-state gain freeze. No fitted parameter, audio FIFO, audio delay, sample staging or allocation was introduced. Only lane-local current-E056 source was changed.

The source-independent48k descriptor motivates the distinction: after23.25ms active at Output-15dB, segment04 spends40.25ms bypassed at unchanged Output. Continued gain motion toward the prior active request explains why freezing the state failed on leave. This motivated one model before candidate output; it is not proof of the vendor's internal architecture.

| Program | Current E056 RR | W010 RR |
| --- | ---: | ---: |
''' + '\n'.join(table) + '''

All375 full/named records at48k and all375 at the conditionally released96k rate pass the original strict/material/clipping gates. The five-program meanRR is .0108113153→.00000177673405 at48k and .0108190881→.00000398426104 at96k. MeanABS is .000268473796→4.56122703e-8 and .000268665069→1.02150834e-7 respectively. W007's six segment05 material aliases become strict passes. W007 remains a separately rejected experiment.

The current-main19 panel has zero strict losses but one material record in `fresh-knee09-limiting-mixed-guard-r96000`, `control-3-post20ms`, bounds184992..186912. RR grows .3162141068→.3807753624 and peak error .469323501→.594745427. Unexpected clipping at both .989999 and .99 grows4292→4761 channel samples. This event enters Bypass while simultaneously changing Output18.4→-5.6, Auto→Manual, Mix58→14 and other compression/curve controls. The old high gain target persists in this candidate; the experiment does not isolate which simultaneous request the reference honors at that edge. The panel means improve slightly, which does not override the explicit event and clipping failures. The frozen current-main target `live-bypass-steps-r48000` is unchanged and also fails its>=1percent improvement requirement. The predeclared gate therefore stops coverage at19;248 is not tested.

Engineering passes: existing core, control and stability tests normally and under ASan+UBSan, ten finite mechanism streams, twenty bit-exact block1/37 comparisons against128, zero API latency at every original control event. No native387/ARM/UI/state/hardware/listening test was run. No new reference/plugin load, Git/device/production/wrapper change or candidate audio file was made.

`PLAN-FREEZE.json`, exact source patch, candidate source/build freeze and library preceded every scientific candidate output. `ORACLE-EXECUTION-FREEZE.json` records conditional rate release; `SCORER-PLAN.json` was frozen before the mechanism run. All ten full waveforms and named windows are scored without per-case gain/time/phase fitting, alignment, resets, masks or clipped-sample omission; only scalar metrics and output hashes remain. Licensed source data stay in their existing read-only locations. The capturehost's all12-setter delivery is still a confound; changed-onlysetter tests are root-only and unexecuted here.

Next tests are identification rather than a fallback patch: separate simultaneous entering-Bypass Output/AutoGain/Mix changes from edits one sample before and after, with a preexisting gain ramp; compare changed-only setter delivery; then separate MID/SIDE and strong-limiting behavior. Root has reserved distinct all-wet-parameter target-latch and nested-ceiling lanes; neither was tested here. Every successor must retain this failure and rerun both rates plus the limiting guard before broader regression and genuinely fresh acceptance. See RESULT.json for exact next-test definitions, coverage and limits.

A finalization-only reporting assertion initially counted seven segment05 aliases while expecting the six that had actually failed W007; the extra alias was first1ms. The original finalizer and exact error are retained. The corrected report selects the six labels from W007's sealed material-regression list. No waveform, model, gate, decision or scientific runner was changed by this reporting correction.
'''
(R / 'REPORT.md').write_text(report)
for p in R.rglob('*.json'):
    # Enforce strict standards serialization on every retained scalar report.
    json.dumps(read(p), allow_nan=False)
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
# All previous runners/log writers have closed before final file pins. Nothing in
# this lane is appended after this final manifest is written.
files = {str(p.relative_to(R)): dict(sha256=sha(p), bytes=p.stat().st_size)
    for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
dump(R / 'FINAL-PINS.json', dict(complete=True, worker='W010', all_writers_closed=True,
    source_promoted=False, verdict=decision['verdict'], files=files))
