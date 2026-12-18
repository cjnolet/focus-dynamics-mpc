"""Post-run independent scalar/pin audit; never renders audio or changes gates."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import tempfile

R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def close(a,b):
    return math.isclose(a,b,rel_tol=0.,abs_tol=1e-12)

plan=read(R/'PLAN-FREEZE.json')
result=read(R/'RESULT.json')
feasibility=read(R/'FEASIBILITY.json')
checks=[]
for path,expected in plan['pins'].items():
    checks.append(dict(check='frozen_pin',path=path,pass_=sha(path)==expected))
checks.append(dict(check='endpoint_authority_pin',pass_=sha(R/'FEASIBILITY.json')==result['endpoint_authority_sha256']))
rows=[read(path) for path in result['full_case_results']]
assert len(rows)==len(plan['cases'])==8
for case,row,endpoint in zip(plan['cases'],rows,feasibility['cases']):
    assert case['id']==row['id']==endpoint['id']
    checks.append(dict(check='input_determinism',case=case['id'],pass_=row['input']==endpoint['input']))
    for output,stream in endpoint['endpoints'].items():
        checks.append(dict(check='endpoint_constant_controls',case=case['id'],output=float(output),
            pass_=stream['constant_controls_unchanged'] and len(stream['clicks'])==0 and stream['initial_controls'][3]==float(output)))
    for index in [0,1,2]:
        lo=endpoint['endpoints']['-30.0']['future_windows'][index]['output_minus_input_db']
        hi=endpoint['endpoints']['24.0']['future_windows'][index]['output_minus_input_db']
        checks.append(dict(check='endpoint_bracket',case=case['id'],click=index+1,pass_=bool(lo<=0<=hi)==endpoint['window_bracketed'][index]))
    for model,stream in row['models'].items():
        for window in [stream['warm_window']]+stream['future_windows']:
            derived=10*math.log10(window['output_sum_squares']/window['input_sum_squares'])
            checks.append(dict(check='rms_db_recalculation',case=case['id'],model=model,
                bounds=window['bounds_frames'],pass_=close(derived,window['output_minus_input_db'])))
            checks.append(dict(check='all_clips_bounded',case=case['id'],model=model,
                bounds=window['bounds_frames'],pass_=0<=window['clipped_ge_0p99']<=window['clipped_ge_0p989999']<=window['channel_samples']))
        checks.append(dict(check='complete_stream_sample_count',case=case['id'],model=model,
            pass_=stream['fullstream_channel_samples']==2*case['frames']))
        for click in stream['clicks']:
            before,after=click['controls_before'],click['controls_after']
            checks.append(dict(check='only_output_mutates',case=case['id'],model=model,click=click['click'],
                pass_=all(before[j]==after[j] for j in range(12) if j!=3)))
for model,summary in result['summaries_all8'].items():
    for j,metric in enumerate(summary):
        values=[row['models'][model]['future_windows'][j] for row in rows]
        checks.append(dict(check='aggregate_mean_db',model=model,click=j+1,
            pass_=close(sum(abs(v['output_minus_input_db']) for v in values)/len(values),metric['mean_absolute_error_db'])))
        for field in ['clipped_ge_0p989999','clipped_ge_0p99']:
            checks.append(dict(check='aggregate_clipping_count',model=model,click=j+1,field=field,
                pass_=sum(v[field] for v in values)==metric[field]))
checks.append(dict(check='no_audio_files_retained',pass_=not any(R.rglob('*.npy')) and not any(R.rglob('*.wav')) and not any(R.rglob('*.f64'))))
checks.append(dict(check='no_live_owned_tempdirectories',pass_=not list(Path(tempfile.gettempdir()).glob('w023-*'))))
checks.append(dict(check='all_cleanup_contexts_verified',pass_=read(R/'TEMPORARY-CLEANUP.json')['all_removed']))
all_pass=all(row['pass_'] for row in checks)
output=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    report_type='Postrun_scalar_and_pin_audit_no_new_audio',all_pass=all_pass,checks=checks,
    scientific_outcome_unmodified=True,setup_or_gate_correction=False)
with (R/'SCALAR-AUDIT.json').open('x') as handle:
    handle.write(json.dumps(output,indent=2,allow_nan=False)+'\n')
assert all_pass
print('SCALAR_AUDIT_PASS',len(checks))
