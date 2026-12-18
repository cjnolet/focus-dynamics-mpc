from pathlib import Path
import datetime
import hashlib
import json

R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
assert not (R/'FINAL-PINS.json').exists()
plan = read(R/'PLAN-FREEZE.json')
for p, h in plan['pins'].items():
    assert sha(p) == h, p
assert read(R/'INDEPENDENT-SCALAR-AUDIT.json')['all_pass']
assert not read(R/'RESULT.json')['development_eligible']
files = sorted(p for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json')
assert not any(p.suffix.lower() in {'.npy','.f64','.wav','.flac','.mp3','.aif','.aiff'} for p in files)
result = dict(worker='W046', complete=True,
    sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    all_scientific_writers_closed=True, all_original_pins_unchanged=True,
    verdict='FUNCTIONAL_PASS_BUT_FROZEN_NUMERICAL_VALIDATION_FAILS_NOT_MERGE_READY',
    development_eligible=False, true_acceptance=False,
    files={str(p):sha(p) for p in files})
with (R/'FINAL-PINS.json').open('x') as f:
    f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
print('SEALED', len(files), sha(R/'FINAL-PINS.json'))
