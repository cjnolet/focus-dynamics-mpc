"""Seal only after all W028 scientific/report/audit writers have closed."""
from pathlib import Path
import datetime
import hashlib
import json

R = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


plan = read(R/'PLAN-FREEZE.json')
audit_plan = read(R/'SCALAR-AUDIT-PLAN-v2.json')
for path, value in (plan['pins'] | audit_plan['pins']).items():
    assert sha(path) == value, path
result = read(R/'RESULT.json')
audit = read(R/'INDEPENDENT-SCALAR-AUDIT.json')
split = read(R/'FUTURE-RECENT-SPLIT.json')
assert result['complete'] and all(result['gates'].values())
assert audit['complete'] and audit['all_pass'] and audit['checks'] == 913
assert len(split['rows']) == 24
assert all(row['output_clip_energy_future_is_exact_from_ceiling_counts'] for row in split['rows'])
assert (R/'REPORT.md').exists()
paths = sorted(path for path in R.rglob('*') if path.is_file() and path.name != 'FINAL-PINS.json')
assert not any(path.suffix.lower() in ['.npy', '.f64', '.f32', '.wav', '.aiff', '.flac', '.mp3', '.raw'] for path in paths)
for path in paths:
    if path.suffix == '.json':
        read(path)
payload = dict(complete=True, worker='W028',
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    all_writers_closed=True, all_frozen_external_pins_unchanged=True,
    primary_scientific_setup_failure=False, original_scalar_audit_setup_failure_retained=True,
    scalar_audit_correction_resolved=True, scientific_data_or_gate_changes=0,
    no_model_changes=True, no_audio_arrays_retained=True,
    files={str(path.relative_to(R)): dict(sha256=sha(path), bytes=path.stat().st_size) for path in paths},
    external_scientific_pins=plan['pins'],
    result_sha256=sha(R/'RESULT.json'), report_sha256=sha(R/'REPORT.md'),
    independent_audit_sha256=sha(R/'INDEPENDENT-SCALAR-AUDIT.json'))
with (R/'FINAL-PINS.json').open('x') as handle:
    handle.write(json.dumps(payload, indent=2, allow_nan=False)+'\n')
