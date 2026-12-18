from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent))
from common import dump,read,sha

assert read(R/'RESULT.json')['complete']
assert read(R/'AUDIT.json')['all_pass']
assert (R/'REPORT.md').exists()
plan=read(R/'PLAN-FREEZE.json')
for path,digest in plan['pins'].items():assert sha(path)==digest,path
files={str(p):sha(p) for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json'}
dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
     sealed_after_all_experiment_audit_and_report_writers_closed=True,lane_files=files,
     external_pins={p:h for p,h in plan['pins'].items() if not Path(p).is_relative_to(R)},
     candidate_audio_files=0))
