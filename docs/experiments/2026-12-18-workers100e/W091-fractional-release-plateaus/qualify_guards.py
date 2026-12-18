"""Supplementary fixed guard qualification; no oracle or saved audio."""
from pathlib import Path
import ast, copy, importlib.util, sys
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('_w091_guard_protocol',Path(__file__).with_name('protocol.py'))
P=importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
np=P.np

def main():
    P.verify()
    c=P.cases()[0]
    rb={key:dict(physical_request=c['controls'][0][key],normalized_requested=value,normalized_readback=value)
        for key,value in c['expected_normalized_readbacks'][0].items()}
    h=dict(complete=True,component=P.COMPONENT,
        preflight=[dict(name=c['name'],readbacks=[copy.deepcopy(rb)])],
        cases=[dict(name=c['name'],rate=c['rate'],frames=c['frames'],reported_latency_samples=0,
            events=[dict(frame=0,reported_latency_before_segment=0,reported_latency_after_segment=0,readbacks=copy.deepcopy(rb))])])
    P.A.check_case(c,h)
    caught=[]
    for location in ('preflight','event'):
        for key in rb:
            wrong=copy.deepcopy(h)
            row=wrong['preflight'][0]['readbacks'][0] if location=='preflight' else wrong['cases'][0]['events'][0]['readbacks']
            row[key]['normalized_readback']=.25 if row[key]['normalized_readback']!=.25 else .75
            rejected=False
            try: P.A.check_case(c,wrong)
            except AssertionError: rejected=True
            assert rejected,(location,key)
            caught.append(dict(location=location,key=key,rejected=True))
    y=np.full((256,2),.25,np.float32)
    windows={key:[0,len(y)] for key in c['windows']}
    for key,changed in [('below_budget',np.nextafter(y,np.float32(1.))),('above_budget',y+np.float32(.002))]:
        row=P.difference(y,changed,windows)
        assert all(v['plateau']==(key=='below_budget' or v['quantity']=='SIDE') for v in row['records'])
    zero=P.difference(np.zeros_like(y),np.zeros_like(y),windows)
    assert all(v['reference_zero_energy'] and not v['relative_rms_defined'] and v['denominator_floored'] for v in zero['records'])
    assert P.waveform_guard(np.zeros_like(y))['onset_matches_input'] is False
    shifted=y.copy();shifted[:1]=0
    assert P.waveform_guard(shifted)['onset_matches_input'] is False
    loud=y.copy();loud[0,0]=.91
    assert P.waveform_guard(loud)['headroom'] is False
    nonfinite=y.copy();nonfinite[0,0]=np.nan
    assert P.waveform_guard(nonfinite)['finite'] is False
    template=P.read(P.R/'ENGINEERING.json')['classifiers']['hard-r048000/both']
    for name,bad in [('zero',np.zeros_like(y)),('shifted',shifted),('loud',loud),('nan',nonfinite)]:
        guards={'bad':P.waveform_guard(bad)}
        answer=P.classify(template['pairs'],guards)
        assert answer['status']=='UNRESOLVED_GUARD_FAILURE'
    P.dump(P.R/'GUARD-QUALIFICATION.json',dict(complete=True,all_pass=True,
        readback_negative_checks=caught,readback_negatives=len(caught),numerical_below_and_above_budget=True,
        zero_energy_flags_preserved=True,zero_onset_guard=True,shifted_onset_guard=True,
        headroom_guard=True,nonfinite_guard=True,guard_failures_veto_classifier=True,
        vendor_loads=0,saved_candidate_audio=0,protocol_sha256=P.sha(P.R/'protocol.py')))
    print('GUARDS_PASS',len(caught),flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
