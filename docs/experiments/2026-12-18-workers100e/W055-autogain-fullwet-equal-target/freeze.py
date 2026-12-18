"""Freeze W055 metadata/equations before any model/scientific outputs."""
from pathlib import Path
import ast, datetime, importlib.util, json, shutil, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w055_freeze_protocol', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

def main():
    assert not (P.R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(P.R).free >= 4*1024**3
    cs, pairs = P.cases()
    old = P.read(P.W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json')
    known = P.read(P.W/'oracle07-autogain-routing/validation/capture-plan.json')
    payload = dict(reference_component=old['component'],
                   reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',
                   reviewer_plan_sha256='METADATA_PREFLIGHT_ONLY',
                   cases=[c | dict(input='ROOT-CASEWISE/input.npy', input_f32='ROOT-CASEWISE/input.f32') for c in cs])
    schema = P.G.validate(payload, known, load_inputs=False)
    assert schema['all_cases_valid'] and schema['cases'] == 8
    paths = [P.R/n for n in ['protocol.py', 'root_acquire.py', 'tests.py', 'freeze.py']]
    paths += [P.W/n for n in ['CHARTER.md', 'DISPATCH-NOTES.md', 'common.py', 'BASELINE.json', 'libcurrent-main.dylib',
        'W038-autogain-scalar-mechanism/experiment.py', 'W038-autogain-scalar-mechanism/PLAN-FREEZE.json',
        'W050-autogain-neutral-discriminator/REPORT.md', 'W053-autogain-postblend/REPORT.md',
        'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json', 'oracle07-autogain-routing/validation/capture-plan.json']]
    paths += [P.M/n for n in ['parallel20d/06-headroom-gain-oracle/common.py',
        'parallel20d/independent-denormal-review/scoped_core.py', 'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        'autogain-active-cancellation8-preparation/SOURCE-CONFIG-SEAL.json']]
    paths += [Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),
              Path(old['host']), Path(old['validation_original_reference_f32'])]
    paths += list((P.SOURCE/'include/focus').glob('*.hpp')) + [P.SOURCE/'tools/core_stream.cpp']
    for path in paths:
        if path.suffix == '.py':
            ast.parse(path.read_text())
    pins = {str(p): P.sha(p) for p in paths}
    for path, digest in P.read(P.W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
        if '/Library/Audio/Plug-Ins/VST3/' in path:
            assert P.sha(path) == digest
            pins[path] = digest
    proposal = dict(complete=True, worker='W055', reference_component=old['component'],
        reference_bundle=payload['reference_bundle'], new_stream_budget=8, cached_validation_budget=1,
        cases=cs, pairs=pairs, requires_root_serialized_capture=True,
        input_policy='Original W038 exact dyadic generator, one program per root-owned TemporaryDirectory; clean input before next program. Only authorized raw reference outputs retained.')
    P.dump(P.R/'CAPTURE-PROPOSAL.json', proposal)
    pins[str(P.R/'CAPTURE-PROPOSAL.json')] = P.sha(P.R/'CAPTURE-PROPOSAL.json')
    P.dump(P.R/'SCHEMA-PREFLIGHT.json', schema)
    pins[str(P.R/'SCHEMA-PREFLIGHT.json')] = P.sha(P.R/'SCHEMA-PREFLIGHT.json')
    plan = dict(complete=True, worker='W055', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        hypothesis='Full-wet matched combined gain targets should preserve the same wet waveform across Auto Gain/Output settings if their effect is restricted to a common final scalar. Same W038 source and all non-Mix/Auto/Output controls.',
        novelty='Unlike prior equal-target Nyquist-MID/silent-Priority cancellation, use exact W038 375Hz dyadic MID + Nyquist SIDE, Priority+6/Tilt-1.3/Bell2309. Unlike W038/W050 partialMix noncancelled targets and W053 postblend prediction, remove dry path at Mix100 and nearly cancel final targets.',
        prior_failures_retained=['W038 INCONCLUSIVE_GUARD_FAILURE', 'W050 common-wet-scalar relation rejected at partialMix', 'W053 postblend whole-output scalar rejected'],
        pairs=pairs, source='Exact pinned W038 generate(case),4s at48/96k;0-2s pure NyquistSIDE; active MID amplitudes1/8,1/4,1/16,3/16 then MIDoff3.75s; allframes retained.',
        fixed_controls='W038 controls, Mix100 constant; AutoOutput-18; ManualOutput=float32(actualAutoOutput + preexisting float32 Threshold/Knee makeup). No output-derived fitting or control sweeps.',
        encoding_correction='Hard table targets exactly equal; Soft public normalized roundtrip differs one float32 target quantum. PredictAuto=float32(clip((gAuto/gManual)*ManualReference,-.99,.99)); g states use exact actual-inverse controls, pinned existing amplitude table law, unity reset and20ms one-pole updated before eachsample. This is a fixed public-encoding correction, not a gain fit. Raw pair scores separately retained.',
        numerical_allowance='Perchannel output budget16*u32*(abs(Auto)+abs(unclampedPrediction))+128*u64*max(abs(unclampedPrediction),1e-30); descriptive only, formal waveform classifier uses strict/strong gates below.',
        scientific_outputs_before_freeze=False, cases=8, rates=[48000,96000], knees=['Hard','Soft'],
        gates=dict(engineering='All8core programs shape/finite/API0/scopedFPCR; corrected108 full/named records allRRANDpeak<=1e-4; positive mock allstrict; active waveform-changing negative mock strongly rejected atbothrates; exactschema/controlroundtrip/source checks.',
                   prefix='Everypair side_prefix stereoRR<=1e-4 ANDpeak<=1e-6; no later guard relaxation.',
                   headroom='Allfull Manual/Auto/unclampedprediction channel peaks<.9. Retain everyfullframe/clipcount evenifguardfails.',
                   not_rejected='Withengineering,prefix,headroom guards, all108 correctedrecords RRANDpeak<=1e-4.',
                   falsification='Withallguards, sameKnee/window/quantity RR>1e-3 ANDpeak>1e-5 atboth48/96k. Else unresolved intermediate or inconclusiveguardfailure.',
                   forbidden='No fittedgain/delay/phase/clock/coefficient, optimizedalignment/resampling, extrareset/preroll/audioFIFO, clipped omission, production/Git/device action or workerWavesload.'),
        order=[c['name'] for c in cs], new_reference_calls_by_worker=0,
        root_capture='Root-only root_acquire.py uses reused verifiedhost; one mandatorycachedfulluint32validation before8newonceonlystreams. Casewiseinputcleanup, rootretainsauthorizedreference only.',
        limits=['Necessary relation only, not identification of vendor architecture.',
                'Passing fullwet may localize difference to Mix-dependent routing/processing but does not prove one placement.',
                'Failing fullwet can reflect Auto/Output-dependent internal nonlinear/waveform state; no single cause inferred.',
                'No newmodelpatch, full248/native/ARM/state/device/CPU/listening/audibleacceptance.'], pins=pins)
    json.dumps(plan, allow_nan=False)
    P.dump(P.R/'PLAN-FREEZE.json', plan)
    print('W055_FROZEN', P.sha(P.R/'PLAN-FREEZE.json'), flush=True)

if __name__ == '__main__':
    main()
