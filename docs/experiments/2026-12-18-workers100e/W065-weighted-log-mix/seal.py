from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
plan=read(R/'PLAN-FREEZE.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
assert read(R/'RESULT.json')['verdict']=='REJECT_FIXED_GEOMETRIC_WEIGHTED_BAND_MIX'
assert read(R/'SCALAR-AND-SOURCE-AUDIT.json')['all_pass']
assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64'))
files={str(p.relative_to(R)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
assert len(files)>40
value=dict(complete=True,worker='W065',all_writers_closed=True,
    frozen_plan_sha256=sha(R/'PLAN-FREEZE.json'),result_sha256=sha(R/'RESULT.json'),
    source_and_input_pins_verified_unchanged=True,new_reference_calls=0,candidate_audio_files=0,
    coverage='26 streams;944 overlapping full/named/alias scalar records;scientific rejection;no full248.',files=files)
with (R/'FINAL-PINS.json').open('x') as f:f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')
