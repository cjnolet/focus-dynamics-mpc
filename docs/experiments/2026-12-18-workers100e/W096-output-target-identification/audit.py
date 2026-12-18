"""Separate saved-scalar and raw-host metadata audit; no audio reads or loads."""
from pathlib import Path
import hashlib, json, struct
R=Path(__file__).resolve().parent
W=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
plan=read(R/'PLAN-FREEZE.json')
for p,d in plan['pins'].items():assert sha(p)==d,p
cs=read(W/'W059-output-quantization/HOLDOUT-PROPOSAL.json')['cases']
result=read(R/'RESULT.json')
rows=0
for c,s in zip(cs,result['cases']):
    host=read(W/'oracle09-output-quantization-holdout/reference'/(c['name']+'-HOST-REPORT.json'))
    assert host['complete'] and host['component']=='IDX LIVE Intelligent Dynamics Stereo'
    h=host['cases'][0]
    assert h['name']==c['name'] and h['rate']==c['rate'] and h['frames']==c['frames']
    assert h['reported_latency_samples']==0 and len(h['events'])==23
    for i,e in enumerate(h['events']):
        assert e['frame']==c['bounds'][i]
        assert e['reported_latency_before_segment']==e['reported_latency_after_segment']==0
        assert set(e['readbacks'])==set(c['expected_normalized_readbacks'][i])
        for k,v in c['expected_normalized_readbacks'][i].items():
            assert f32(v)==f32(e['readbacks'][k]['normalized_requested'])==f32(e['readbacks'][k]['normalized_readback'])
            rows+=1
    for record in s['target_records']:
        for cls,iv in record['intervals'].items():
            for mode,t in record['targets'].items():
                assert record['compatible'][cls][mode]==(iv['lower']<=t<=iv['upper'])
        iv=record['intervals']['binary32_arithmetic_envelope']
        assert all(record['adjacent_excluded'].values())
        for t in record['adjacent_targets'].values():assert not iv['lower']<=t<=iv['upper']
        assert record['primary_pass']
assert result['summary']['primary_compatible']==46
assert rows==552
out=dict(complete=True,audit_type='Same-worker independent saved-scalar/host-metadata audit',
         raw_host_readback_rows=rows,host_events=46,component='IDX LIVE Intelligent Dynamics Stereo',
         all_API_latency_reports_zero=True,all_classification_rows_reproduced=True,
         plan_sha256=sha(R/'PLAN-FREEZE.json'),result_sha256=sha(R/'RESULT.json'),
         no_reference_audio_read_by_audit=True,no_new_waveform_acceptance=True)
with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(out,indent=2,allow_nan=False)+'\n')
print('AUDIT_PASS',rows)
