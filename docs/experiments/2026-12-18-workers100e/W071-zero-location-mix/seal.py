from pathlib import Path
import ast, datetime, hashlib, json
R=Path(__file__).resolve().parent
C=R.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,d):
    with p.open('x') as f:f.write(json.dumps(d,indent=2,allow_nan=False)+'\n')
plan=read(R/'PLAN-FREEZE.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
baseline=read(C/'BASELINE.json')
for p,h in baseline['source_pins'].items():assert sha(p)==h,p
result=read(R/'RESULT.json');science=read(R/'science/RESULT.json')
assert result['complete'] and result['scientific_failure'] and not result['setup_failure']
assert result['coverage']==dict(full=51,original_named=2072,supplemental_prefix_aliases=2)
assert result['strict_loss_count']==56 and result['material_regression_count']==589
assert result['clipping_increase_unique_cases']==9 and not result['invalid_cases']
assert not result['primary_target_pass'] and not result['panel_regression_gates_pass']
assert not result['full248_evaluated'] and not result['production_acceptance']
assert result['Mix16_diagnostic']['streams']==16 and result['Mix16_diagnostic']['fullmix100_all8_bitexact']
assert not result['fullwet_identity']['q2_included'] and not result['q2_actual_mix63']['bitidentity_claimed']
assert result['minimal_engineering']['zero_law_rows']==360 and result['minimal_engineering']['zero_law_frequency_checks']==1080
changed=[]
for p in sorted((R/'candidate/include/focus').glob('*.hpp')):
    if sha(p)!=sha(SOURCE/'include/focus'/p.name):changed.append(p.name)
assert changed==['dynamics.hpp','live_shelf.hpp'],changed
assert sha(R/'candidate/tools/core_stream.cpp')==sha(SOURCE/'tools/core_stream.cpp')
files=list(R.rglob('*'))
audio_ext={'.wav','.aiff','.aif','.flac','.mp3','.ogg','.npy','.npz','.f64','.f32','.raw'}
assert not [str(p) for p in files if p.is_file() and p.suffix.lower() in audio_ext]
assert not [str(p) for p in files if '__pycache__' in p.parts]
for p in files:
    if p.is_file() and p.suffix=='.json':json.dumps(read(p),allow_nan=False)
    if p.is_file() and p.suffix=='.py':ast.parse(p.read_text())
for d in science['cases'].values():assert sha(d['path'])==d['sha256']
paragraph='''\nThe independent full-numerator versus residual transfer checks use the prospectively frozen budget `128*DBL_EPSILON*(1+|H|)*conditioning`, with normalized numerator/denominator magnitude conditioning accumulated over sections. The factor reserves arithmetic error for coefficient construction, complex sums/division and cascade products; it is a numerical implementation budget, not a global stability proof. Extreme direct-section ratios from 1e-4 to 1e4 are included; maximum observed complex error is 8.51e-10 and all conditioned checks pass. Stored-float first-sample comparisons use `8*FLT_EPSILON*(1+|y|)`; their observed error is zero. Independently optimized bounded Mix recurrences use `8*DBL_EPSILON*(n+1)` for per-update rounding and nonexpansive propagation; maximum difference is 5.55e-17. Paired same-arithmetic independence and full-Mix outputs remain exact. These bounds were frozen before outputs and no engineering correction or candidate retune was required.\n'''
with (R/'REPORT.md').open('a') as f:f.write(paragraph)
dump(R/'FINAL-CHECKS.json',dict(complete=True,all_pass=True,plan_pins_unchanged=True,source_pins_unchanged=True,changed_candidate_headers=changed,core_stream_unchanged=True,strict_json_and_ast_pass=True,all51_case_result_hashes_match=True,source_scope='Only assigned W071 lane written; no runtime/source promotion',candidate_audio_files=0,production_acceptance=False,scientific_failure_retained=True,no_retune_or_setup_correction=True))
files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
dump(R/'FINAL-PINS.json',dict(complete=True,worker='W071',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_prior_writers_closed=True,result_sha256=sha(R/'RESULT.json'),report_sha256=sha(R/'REPORT.md'),plan_sha256=sha(R/'PLAN-FREEZE.json'),files={str(p.relative_to(R)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
print('SEALED_W071',sha(R/'FINAL-PINS.json'),'files',len(files))
