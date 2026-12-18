from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
plan=read(R/'PLAN-FREEZE.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
baseline=read(R.parent/'BASELINE.json')
for p,h in baseline['source_pins'].items():assert sha(p)==h,p
for p in R.rglob('*.py'):ast.parse(p.read_text())
for p in R.rglob('*.json'):json.loads(p.read_text(),parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
for p in R.rglob('*'):assert p.suffix not in ['.npy','.f64','.f32','.wav','.flac','.aif','.aiff'],p
summary=read(R/'RESULT.json')
assert summary['coverage']['full']==24 and not summary['full248_evaluated']
assert not summary['development_eligible'] and summary['scientific_verdict']=='REJECT_PROSPECTIVE_TEST'
assert len(summary['strict_losses'])==0 and len(summary['material_regressions'])==1 and len(summary['clipping_count_increases'])==0
files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
value=dict(complete=True,worker='W078',all_writers_closed_before_seal=True,source_and_plan_pins_reverified=True,strict_json_syntax_valid=True,candidate_audio_saved=0,files=files)
with (R/'FINAL-PINS.json').open('x') as f:f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')
print('SEALED',sha(R/'FINAL-PINS.json'),'files',len(files))
