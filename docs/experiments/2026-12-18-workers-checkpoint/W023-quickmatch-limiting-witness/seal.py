"""Seal W023 only after run/audit/report writers are closed."""
from pathlib import Path
import datetime
import hashlib
import json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan=json.loads((R/'PLAN-FREEZE.json').read_text())
for path,expected in plan['pins'].items():
    assert sha(path)==expected,path
assert json.loads((R/'SCALAR-AUDIT.json').read_text())['all_pass']
assert json.loads((R/'TEMPORARY-CLEANUP.json').read_text())['all_removed']
assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
files={str(p.resolve()):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
result=dict(complete=True,worker='W023',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    all_writers_closed_before_seal=True,all_scientific_frozen_pins_unchanged=True,
    scalar_audit_pass=True,temporary_audio_all_cleaned=True,audio_arrays_retained=0,
    source_candidate=False,scientific_verdict='REJECT_STRONG_CLIPPING_FUNCTIONAL_HYPOTHESIS',
    files=files,external_frozen_pins=plan['pins'])
with (R/'FINAL-PINS.json').open('x') as handle:
    handle.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
