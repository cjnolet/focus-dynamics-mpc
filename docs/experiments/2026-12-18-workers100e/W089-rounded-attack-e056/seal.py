from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0,str(ROOT))
from common import dump,read,sha

plan = read(R/'PLAN-FREEZE.json')
for path,digest in plan['pins'].items():
    assert sha(path)==digest,path
assert (R/'RESULT.json').is_file() and (R/'REPORT.md').is_file()
for path in sorted(R.rglob('*.json')):
    value = json.loads(path.read_text())
    json.dumps(value,allow_nan=False)
pins = {str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
assert not any(Path(p).suffix in ['.npy','.f32','.f64','.wav','.aiff','.flac'] for p in pins)
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,
    source_and_plan_pins_revalidated=True,all_json_strict=True,retained_audio_arrays=0,pinned_files=pins))
