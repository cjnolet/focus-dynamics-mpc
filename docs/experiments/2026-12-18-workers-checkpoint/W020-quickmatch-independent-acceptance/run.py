from pathlib import Path
import sys
sys.dont_write_bytecode=True
import concurrent.futures,datetime,hashlib,json,subprocess,time
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,x):
 with (R/name).open('x') as f:f.write(json.dumps(x,indent=2,allow_nan=False)+'\n')
def run(variant,phase):
 name=variant+'-'+phase;lib=R/variant/'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib';argv=[str(R/(variant+'-fresh')),str(lib),phase];start=time.monotonic()
 with (R/(name+'.json')).open('x') as out,(R/(name+'.stderr')).open('x') as err:p=subprocess.run(argv,stdout=out,stderr=err,timeout=1200)
 row=dict(name=name,argv=argv,returncode=p.returncode,seconds=time.monotonic()-start);dump(name+'-EXIT.json',row);assert p.returncode==0,row
 return row
plan=json.loads((R/'PLAN-FREEZE.json').read_text())
for rel,h in plan['pins'].items():assert sha(R/rel)==h,rel
dump('EXECUTION-FREEZE.json',dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),runner_sha256=sha(__file__),plan_sha256=sha(R/'PLAN-FREEZE.json'),maximum_parallel_jobs=2))
commands=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:commands+=list(pool.map(lambda v:run(v,'endpoints'),['baseline','source']))
endpoints={v:json.loads((R/(v+'-endpoints.json')).read_text()) for v in ['baseline','source']}
rows=[]
for i,c in enumerate(plan['cases']):
 b=endpoints['baseline']['cases'][i];s=endpoints['source']['cases'][i];assert b['name']==s['name']==c['name']
 windows=[]
 for k in [0,2]:
  low=s['runs'][0]['windows'][k]['output_minus_input_db'];high=s['runs'][1]['windows'][k]['output_minus_input_db'];windows.append(dict(click=k+1,low_output_error_db=low,high_output_error_db=high,bracketed=low<=0<=high))
 rows.append(dict(name=c['name'],windows=windows,unused_button_baseline_candidate_hashes_equal=all(x['output_hash']==y['output_hash'] for x,y in zip(b['runs'],s['runs']))))
dump('BRACKET-BEFORE-CLICKS.json',dict(complete=True,all32_bracketed=all(w['bracketed'] for r in rows for w in r['windows']),rows=rows,endpoint_outputs_pins={v:sha(R/(v+'-endpoints.json')) for v in endpoints},click_outputs_exist=any((R/(v+'-clicks.json')).exists() for v in endpoints)))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:commands+=list(pool.map(lambda v:run(v,'clicks'),['baseline','source']))
start=time.monotonic()
with (R/'focused.stdout').open('x') as out,(R/'focused.stderr').open('x') as err:p=subprocess.run([str(R/'focused')],stdout=out,stderr=err,timeout=120)
commands.append(dict(name='independent-focused-rerun',returncode=p.returncode,seconds=time.monotonic()-start));assert p.returncode==0
for rel,h in plan['pins'].items():assert sha(R/rel)==h,rel
dump('EXECUTION.json',dict(complete=True,commands=commands,all_commands_zero=True,all_frozen_pins_unchanged=True))
