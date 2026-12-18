"""Metadata-only converter mock; dummy files are not audio waveforms."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import importlib.util,tempfile
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w038_conversion_test',R/'analyze_host_report.py')
T=importlib.util.module_from_spec(s);s.loader.exec_module(T)
E=T.E

def run():
    T.A.verify_original();checks=[]
    with tempfile.TemporaryDirectory(prefix='w038-converter-metadata-test-',dir=R) as td:
        d=Path(td);T.A.prepare(d/'capture');plan=E.read(d/'capture/capture-plan.json')
        rows=[];sizes={}
        for c in plan['cases']:
            events=[]
            for i,p in enumerate(c['controls']):
                rb={}
                for k,v in c['expected_normalized_readbacks'][i].items():
                    r=dict(physical_request=p[k],normalized_requested=v,normalized_readback=v)
                    if k in ['threshold','output','speed','priority','tilt','mix','priority_freq']:
                        r['inverse_physical_readback']=c['actual_exposed_core_controls'][i][k]
                        r['independent_public_exact_text_parser_normalized']=v
                    rb[k]=r
                events.append(dict(frame=c['bounds'][i],readbacks=rb,reported_latency_before_segment=0,reported_latency_after_segment=0))
            raw=d/(c['name']+'-DUMMY-NOT-AUDIO.f32');raw.write_bytes(b'metadata test, not audio')
            sizes[str(raw.resolve())]=c['frames']*2*4
            rows.append(dict(name=c['name'],rate=c['rate'],frames=c['frames'],output=raw.name,reported_latency_samples=0,events=events))
        host=dict(complete=True,component=plan['reference_component'],reviewer_plan_sha256=plan['reviewer_plan_sha256'],cases=rows)
        E.dump(d/'HOST-REPORT.json',host)
        E.dump(d/'attestation.json',{k:True for k in ['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','once_only_no_retry']})
        original_stat=Path.stat
        def mock_stat(p,*a,**k):
            if str(p) in sizes:return SimpleNamespace(st_size=sizes[str(p)])
            return original_stat(p,*a,**k)
        def mock_analyze(manifest,out):
            m=E.read(manifest);assert len(m['cases'])==8
            assert all(x['actual_process_controls']==c['actual_exposed_core_controls'] for x,c in zip(m['cases'],plan['cases']))
            E.dump(out,dict(metadata_mock_only=True,original_scoring_not_called=True,cases=8));checks.append('all8_manifest_controls_and_fields')
        with patch.object(Path,'stat',mock_stat),patch.object(T.P,'analyze',mock_analyze):
            T.execute(d/'capture/capture-plan.json',d/'HOST-REPORT.json',d/'attestation.json',d/'mock-result.json')
        host['cases'][0]['reported_latency_samples']=1;E.dump(d/'BAD-HOST-REPORT.json',host)
        rejected=False
        try:
            with patch.object(Path,'stat',mock_stat),patch.object(T.P,'analyze',mock_analyze):
                T.execute(d/'capture/capture-plan.json',d/'BAD-HOST-REPORT.json',d/'attestation.json',d/'bad-result.json')
        except AssertionError:rejected=True
        assert rejected and not (d/'bad-result.json').exists();checks.append('nonzero_latency_rejected')
    assert not Path(td).exists();T.A.verify_original()
    E.dump(R/'HOST-REPORT-CONVERTER-MOCK-TEST.json',dict(complete=True,verdict='PASS_METADATA_ONLY_MOCK',checks=checks,
        dummy_files_not_audio=True,size_syscall_and_original_analyze_mocked=True,real_reference_scoring_not_claimed=True,
        no_audio_sample_vectors_created=True,all_temporary_files_cleaned=True,reference_loads=0,test_source_sha256=E.sha(Path(__file__))))
    print('CONVERTER_METADATA_MOCK_PASS')

if __name__=='__main__':run()
