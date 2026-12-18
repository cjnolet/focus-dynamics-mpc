"""Convert an existing root HOST-REPORT to the frozen W038 analyze manifest.

No captures or DSP renders. Raw reference f32 is read pairwise without retaining
an NPY output corpus. All scoring equations/gates remain in root_protocol.py.
Root attestation JSON must assert true: root_serialized_capture,
cached_validation_uint32_exact, component_pins_verified, once_only_no_retry.
The converter independently checks every new-stream readback/latency/shape.
"""
from pathlib import Path
import argparse,ast,importlib.util,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w038_adapter',R/'root_capture_adapter.py')
A=importlib.util.module_from_spec(s);s.loader.exec_module(A)
P,E=A.P,A.E

def execute(capture_plan,host_report,attestation,output):
    A.verify_original();plan=E.read(capture_plan);host=E.read(host_report);att=E.read(attestation)
    assert host['complete'] and host['component']==plan['reference_component']
    assert plan['reviewer_plan_sha256']==host['reviewer_plan_sha256']==E.sha(R/'PLAN-FREEZE.json')
    for k in ['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','once_only_no_retry']:assert att[k] is True,k
    assert len(plan['cases'])==len(host['cases'])==8
    rows=[];checks=[]
    for c,h in zip(plan['cases'],host['cases']):
        assert c['name']==h['name'] and c['rate']==h['rate'] and c['frames']==h['frames']
        assert h['reported_latency_samples']==0 and len(h['events'])==len(c['controls'])
        actual=[]
        for i,event in enumerate(h['events']):
            assert event['frame']==c['bounds'][i]
            assert event['reported_latency_before_segment']==event['reported_latency_after_segment']==0
            inv=dict(c['controls'][i])
            for key,want in c['expected_normalized_readbacks'][i].items():
                r=event['readbacks'][key]
                assert np.float32(r['normalized_requested'])==np.float32(want),(c['name'],key,'request')
                assert np.float32(r['normalized_readback'])==np.float32(want),(c['name'],key,'readback')
                assert r['physical_request']==c['controls'][i][key]
                if 'inverse_physical_readback'in r:inv[key]=float(np.float32(r['inverse_physical_readback']))
                if 'independent_public_exact_text_parser_normalized'in r:
                    assert np.float32(r['independent_public_exact_text_parser_normalized'])==np.float32(want)
            assert inv==c['actual_exposed_core_controls'][i],(c['name'],'inverse',inv,c['actual_exposed_core_controls'][i])
            actual.append(inv)
        raw=(Path(host_report).resolve().parent/h['output']).resolve()
        assert raw.parent==Path(host_report).resolve().parent and raw.stat().st_size==c['frames']*2*4
        rows.append(dict(name=c['name'],reference=str(raw),reference_sha256=E.sha(raw),actual_process_controls=actual))
        checks.append(dict(name=c['name'],events=len(h['events']),all_readbacks_exact=True,all_latency_zero=True,raw_bytes=raw.stat().st_size))
    output=Path(output).resolve();assert not output.exists()
    manifest=output.with_name(output.stem+'-MANIFEST.json');assert not manifest.exists()
    E.dump(manifest,dict(complete=True,**{k:att[k] for k in ['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','once_only_no_retry']},
        all_control_readbacks_exact=True,all_API_latencies_zero=True,cases=rows,
        capture_plan=str(Path(capture_plan).resolve()),capture_plan_sha256=E.sha(capture_plan),
        host_report=str(Path(host_report).resolve()),host_report_sha256=E.sha(host_report),root_attestation_sha256=E.sha(attestation),checks=checks))
    class RawReferenceReader:
        def __getattr__(self,k):return getattr(np,k)
        def load(self,path,allow_pickle=False):
            if str(path).endswith('.f32'):
                y=np.fromfile(path,dtype=np.float32).reshape(-1,2)
                assert np.isfinite(y).all();return y
            return np.load(path,allow_pickle=allow_pickle)
    # Replace this module binding only, never numpy globally. The original
    # immutable scorer runs its exact checks/equations on the same float32 data.
    original=P.np;P.np=RawReferenceReader()
    try:P.analyze(manifest,output)
    finally:P.np=original
    A.verify_original()
    print('MANIFEST',manifest,flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text());p=argparse.ArgumentParser(description=__doc__)
    for k in ['capture-plan','host-report','attestation','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();execute(a.capture_plan,a.host_report,a.attestation,a.output)
