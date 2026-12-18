"""Reporting-only saved-scalar/hash audit; no rerenders or acceptance changes."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from collections import Counter
import hashlib

R = Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent))
from common import dump,np,read,sha

baseline = read(R.parent/'BASELINE.json')
by = {c['name']:c for c in baseline['cases']}
result = read(R/'RESULT.json')
run = read(R/'run/RESULT.json')
rows = {name:read(value['path']) for name,value in run['cases'].items()}
identities = []
for name,row in rows.items():
    case = by[name]
    if name.startswith('speed-dev-') and all(float(p['speed']).is_integer() for p in case['process_controls']):
        assert sha(case['baseline_output']) == case['baseline_output_sha256']
        expected = np.load(case['baseline_output'],allow_pickle=False)
        identity = hashlib.sha256(expected.tobytes()).hexdigest()==row['output_raw_sha256']
        identities.append(dict(case=name,uint32_bitexact_to_baseline=identity))
        del expected
assert len(identities)==8 and all(v['uint32_bitexact_to_baseline'] for v in identities)
plateau = ['speed-dev-hard-clean-r48000-q1p0','speed-dev-hard-clean-r48000-q1p499']
assert rows[plateau[0]]['output_raw_sha256']==rows[plateau[1]]['output_raw_sha256']
summary = dict(complete=True,reporting_only_after_primary_verdict=True,no_new_audio_outputs=True,
    inputs={str(R/'RESULT.json'):sha(R/'RESULT.json'),str(R/'run/RESULT.json'):sha(R/'run/RESULT.json')},
    source=str(R/'postprocess.py'),source_sha256=sha(R/'postprocess.py'),
    primary26_percent_changes={k:100*(result['target26_means']['candidate'][k]/result['target26_means']['baseline'][k]-1)
        for k in ['absolute_rms','relative_rms','peak_error']},
    material_records_per_case=dict(Counter(v['case'] for v in result['material_regressions'])),
    all_primary_and_named_records=sum(len(row['candidate']['records']) for row in rows.values()),
    strict_records={v:sum(sum(record['strict'] for record in row[v]['records']) for row in rows.values())
        for v in ['baseline','candidate']},
    integer_anchor_actual_array_identities=identities,
    example_plateau=dict(cases=plateau,candidate_raw_sha256=rows[plateau[0]]['output_raw_sha256'],
        note='Rounding reproduces this plateau but integer1 anchor remains mismatched: q1.499 RR increases .25934444 to .28548934. Identification of a plateau does not make inaccurate model anchors accurate.'),
    retained_unexpected_clipping={name:{v:row[v]['unexpected_clipped_channel_samples'] for v in ['baseline','candidate']}
        for name,row in rows.items() if any(row['candidate']['unexpected_clipped_channel_samples'].values())})
dump(R/'REPORTING-AUDIT.json',summary)
