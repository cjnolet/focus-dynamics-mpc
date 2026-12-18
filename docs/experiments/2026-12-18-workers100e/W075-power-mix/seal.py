from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan=json.loads((R/'PLAN-FREEZE.json').read_text())
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in json.loads((R.parent/'BASELINE.json').read_text())['source_pins'].items():assert sha(p)==h,p
files={str(p):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
with (R/'FINAL-PINS.json').open('x') as f:f.write(json.dumps(dict(complete=True,worker='W075',all_prior_writers_closed=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),generated_audio_retained=0,files=files),indent=2,allow_nan=False)+'\n')
