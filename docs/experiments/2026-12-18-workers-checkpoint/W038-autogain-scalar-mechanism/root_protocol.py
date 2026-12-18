"""Root-only materialization interface and prospective capture classifier.

This module performs no vendor loads.  materialize() writes exactly one input
inside its caller-owned temporary directory. analyze() reads existing root
captures, scores every full waveform/window, and retains scalar results only.
"""
from pathlib import Path
import argparse, ast, importlib.util, json, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w038_fixed',R/'experiment.py')
E=importlib.util.module_from_spec(s);s.loader.exec_module(E)

def materialize(case, temporary_directory):
    root=Path(temporary_directory).resolve();assert root.is_dir()
    assert set(case['controls'][0])=={'bypass','threshold','auto_gain','output','speed','knee','priority','tilt','mix','priority_freq','priority_type','priority_on_off'}
    x=E.generate(case);p=root/(case['name']+'-input.npy');raw=p.with_suffix('.f32')
    assert not p.exists() and not raw.exists();np.save(p,x);x.tofile(raw)
    return dict(case,input=str(p),input_f32=str(raw),input_sha256=E.sha(p),input_f32_sha256=E.sha(raw))

def decision(rows, engineering_pass=True):
    valid=engineering_pass and len(rows)==4 and all(x['headroom_pass'] and x['prefix_guard_pass'] for x in rows.values())
    strong=[]
    if valid:
        for knee in ['hard','soft']:
            byrate=[rows[f'{knee}-r{rate:06d}'] for rate in [48000,96000]]
            for label in E.cases()[0]['windows']:
                rr=[next(r for r in x['records'] if r['label']==label and r['quantity']=='stereo') for x in byrate]
                if all(r['strong_disagreement'] for r in rr):strong.append(dict(knee=knee,label=label))
    status=('INCONCLUSIVE_GUARD_FAILURE' if not valid else 'FALSIFIED_RESTRICTED_KNOWN_LAW_POSTSCALAR' if strong else
            'NOT_REJECTED_ON_REGISTERED_PANEL' if all(x['all_records_strict'] for x in rows.values()) else 'UNRESOLVED_INTERMEDIATE_RESIDUAL')
    return dict(status=status,interpretation_guards_pass=valid,paired_two_rate_strong_windows=strong,
        source_or_architecture_identified=False,sonic_candidate_acceptance=False)

def tests():
    E.verify_pins();cs={c['name']:c for c in E.cases()};p=E.read(R/'CAPTURE-PROPOSAL.json');models={k:{} for k in ['scalar','detector','active_profile','commuting_upstream']}
    for pair in p['pairs']:
        cm,ca=cs[pair['manual']],cs[pair['auto']];x=E.generate(cm);wet=E.toy_wet(x,cm['rate']);ym=E.route(x,wet,cm)
        # The original profile mock intentionally changed even the MIDzero
        # prefix and therefore cannot exercise the guarded falsification path.
        # This additive mock changes its upstream profile only while MID is
        # nonzero.  Original mock outcomes remain in ENGINEERING.json.
        active=(x[:,0].astype(float)+x[:,1].astype(float))!=0.
        profile=E.toy_wet(x,cm['rate'],profile=True);profile[~active]=wet[~active]
        for name,wa in [('scalar',wet),('detector',E.toy_wet(x,cm['rate'],drive=2.)),('active_profile',profile),('commuting_upstream',wet)]:
            ya=E.route(x,wa,ca);models[name][pair['name']]=E.pair_score(ym,ya,x,cm,ca)
        del x,wet,ym,profile
    verdicts={k:decision(v) for k,v in models.items()}
    for k in ['scalar','commuting_upstream']:assert verdicts[k]['status']=='NOT_REJECTED_ON_REGISTERED_PANEL'
    for k in ['detector','active_profile']:assert verdicts[k]['status']=='FALSIFIED_RESTRICTED_KNOWN_LAW_POSTSCALAR'
    assert decision(models['scalar'],False)['status']=='INCONCLUSIVE_GUARD_FAILURE'
    E.dump(R/'CLASSIFIER-TESTS.json',dict(complete=True,verdict='PASS',decisions=verdicts,models=models,
        original_profile_mock_guard_failure_retained=True,reference_calls=0,audio_files_saved=0))
    print('CLASSIFIER_PASS', {k:v['status'] for k,v in verdicts.items()},flush=True)

def analyze(manifest,out):
    """Manifest must carry exact root audit assertions and all eight captures.

    Required root booleans: root_serialized_capture,
    cached_validation_uint32_exact, component_pins_verified,
    all_control_readbacks_exact, all_API_latencies_zero, once_only_no_retry.
    Each cases[] row: name/reference/reference_sha256/actual_process_controls.
    actual_process_controls must equal the public inverse predictions already
    frozen in E056-PARITY.json; a mismatch aborts rather than changing controls.
    """
    E.verify_pins();m=E.read(manifest)
    required=['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified',
        'all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry']
    assert all(m[k] is True for k in required)
    by={x['name']:x for x in m['cases']};proposal=E.read(R/'CAPTURE-PROPOSAL.json');cs={x['name']:x for x in proposal['cases']}
    assert set(by)==set(cs) and len(m['cases'])==8
    expected={}
    for pair in E.read(R/'E056-PARITY.json')['proposed_pairs']:
        label=pair['pair'];knee,rate=label.split('-r')
        for mode,pc in zip(['manual','auto'],pair['expected_actual_process_controls']):expected[f'w038-{knee}-{mode}-r{rate}']=pc
    for name,row in by.items():
        assert E.sha(row['reference'])==row['reference_sha256']
        assert row['actual_process_controls']==expected[name],name
    rows={}
    for pair in proposal['pairs']:
        cm,ca=cs[pair['manual']],cs[pair['auto']];x=E.generate(cm)
        refs=[np.load(by[c['name']]['reference'],allow_pickle=False) for c in [cm,ca]]
        assert all(r.shape==x.shape and r.dtype==np.float32 and np.isfinite(r).all() for r in refs)
        rows[pair['name']]=E.pair_score(refs[0],refs[1],x,cm,ca,expected[cm['name']],expected[ca['name']])
        del x,refs
    result=dict(complete=True,plan_sha256=E.sha(R/'PLAN-FREEZE.json'),root_protocol_sha256=E.sha(Path(__file__)),
        capture_manifest_sha256=E.sha(manifest),new_reference_streams=8,reference_pairs=4,
        records=sum(len(x['records']) for x in rows.values()),pairs=rows,decision=decision(rows),
        input_prediction_arrays_saved=0,worker_reference_loads=0,all_frames_and_failures_retained=True,
        limits=['Registered four-second dyadic panel only; rates are correlated corroboration.',
            'Neutral law error, upstream commuting transformations and hidden equivalent architectures remain possible.',
            'Passing a transformed reference tests a necessary relation; it is not original waveform acceptance, promotion, listening or native/device validation.'])
    E.verify_pins();E.dump(out,result);print(result['decision']['status'],flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text());p=argparse.ArgumentParser();p.add_argument('command',choices=['test','analyze']);p.add_argument('--manifest',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.command=='test':tests()
    else:assert a.manifest and a.out;analyze(a.manifest,a.out)
