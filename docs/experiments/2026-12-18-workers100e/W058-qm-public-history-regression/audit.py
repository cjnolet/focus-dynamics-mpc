"""Independent scalar/source-pin reduction, without importing the C++ harness."""
from pathlib import Path
import hashlib
import json
import math

R = Path(__file__).resolve().parent
read = lambda name: json.loads((R / name).read_text())
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
plan = read('PLAN-FREEZE.json')
for path, digest in plan['pins'].items():
    assert sha(path) == digest, path
summary = {}
all_failures = {}
for name in ['baseline', 'candidate', 'candidate-sanitized']:
    data = read(name + '.json')
    rows = data['cases']
    assert len(rows) == 24
    assert {row['rate'] for row in rows} == {48000, 96000}
    assert len({(row['name'], row['rate']) for row in rows}) == 24
    failures = []
    futures = []
    for row in rows:
        assert len(row['clicks']) == 3
        if 'lead' in row['name']:
            lead = 600 if '600ms' in row['name'] else 50
            assert row['history_event_frame'] == row['rate'] * (5000-lead) // 1000
        else:
            assert row['history_event_frame'] == 0
        for i, click in enumerate(row['clicks']):
            assert all(math.isfinite(click[key]) for key in
                       ['output_db', 'endpoint_low_db', 'endpoint_high_db',
                        'recent_error_db', 'future_error_db'])
            assert -30 <= click['output_db'] <= 24
            assert click['bracketed'] == (click['endpoint_low_db'] <= 0 <= click['endpoint_high_db'])
            item = dict(case=row['name'], rate=row['rate'], click=i+1,
                        output_db=click['output_db'], error_db=click['recent_error_db'])
            if abs(click['recent_error_db']) > .1:
                failures.append(item)
            if abs(click['future_error_db']) > .1:
                futures.append(dict(item, error_db=click['future_error_db']))
    assert data['recent_checks'] == 72
    assert data['recent_failures'] == len(failures)
    assert data['future_diagnostic_failures'] == len(futures)
    assert data['unreachable_checks'] == 0
    assert data['reset_pairs'] == 24 and data['partition_pairs'] == 24
    assert data['future_errors_are_diagnostic_only']
    assert (R / (name + '.stderr')).read_text() == ''
    if name == 'baseline':
        assert not data['all_pass'] and failures
    else:
        assert data['all_pass'] and not data['failures'] and not failures
    summary[name] = dict(recent_checks=72, recent_failures=len(failures),
                         max_abs_recent_db=max(abs(c['recent_error_db']) for row in rows for c in row['clicks']),
                         future_diagnostic_failures=len(futures),
                         max_abs_future_db=max(abs(c['future_error_db']) for row in rows for c in row['clicks']))
    all_failures[name] = dict(recent=failures, future_diagnostic=futures)
normal = read('candidate.json')
sanitized = read('candidate-sanitized.json')
assert normal == sanitized, 'normal/sanitized public scalars differ'
base = read('baseline.json')
assert [(r['name'], r['rate']) for r in base['cases']] == [(r['name'], r['rate']) for r in normal['cases']]
for old, new in zip(base['cases'], normal['cases']):
    for x, y in zip(old['clicks'], new['clicks']):
        # Button-unused endpoint audio is unchanged by the new matching bank.
        assert x['endpoint_low_db'] == y['endpoint_low_db']
        assert x['endpoint_high_db'] == y['endpoint_high_db']
        assert not (abs(x['recent_error_db']) <= .1 < abs(y['recent_error_db']))
result = dict(all_pass=True, summary=summary, exact_normal_sanitized_public_JSON=True,
              all_endpoint_errors_exact_between_DSPs=True, no_baseline_recent_pass_lost=True,
              failures=all_failures, no_new_audio_render=True)
(R / 'SCALAR-AUDIT.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
print(json.dumps(dict(all_pass=True, summary=summary), allow_nan=False))
