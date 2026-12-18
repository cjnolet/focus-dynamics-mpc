"""W094 prospective root-only fresh proposal; metadata construction only."""
from pathlib import Path
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('_w094_schema',W.parent/'parallel20d/06-headroom-gain-oracle/common.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
levels=[-26.25,-18.75,-11.25,2.25,3.75,5.25,-11.2499,-11.2501,2.2499,2.2501,-23.65,13.35]
old=read(W/'W059-output-quantization/HOLDOUT-PROPOSAL.json')
assert not(set(levels)&{p['output'] for p in old['cases'][0]['controls']})
base=old['cases'][0]['controls'][0];cases=[]
for rate in [48000,96000]:
 bounds=[i*(rate//4) for i in range(len(levels)+1)];controls=[base|dict(output=v) for v in levels]
 windows={'full':[0,bounds[-1]]}
 for i,(a,z) in enumerate(zip(bounds,bounds[1:])):
  windows[f'level_{i:02d}_all']=[a,z];windows[f'level_{i:02d}_settled']=[z-rate//20,z]
 norms=[G.normalized(p) for p in controls];actual=[G.inverse(n,p) for n,p in zip(norms,controls)]
 cases.append(dict(name=f'w094-fresh-physical-halfup-r{rate:06d}',rate=rate,frames=bounds[-1],bounds=bounds,controls=controls,windows=windows,expected_normalized_readbacks=norms,actual_exposed_core_controls=actual,input='ROOT_TRANSIENT/input.npy',input_f32='ROOT_TRANSIENT/input.f32'))
payload=dict(complete=True,worker='W094',root_only=True,worker_vendor_calls_authorized=False,new_reference_stream_budget=2,cached_validation_required=1,reference_component=old['reference_component'],reference_bundle=old['reference_bundle'],reviewer_plan_sha256=sha(R/'PLAN-FREEZE.json'),cases=cases,
 generator_source=str(W/'W062-output-quantization-holdout/protocol.py'),generator_function='generate',generator_formula='Exact float32 alternating left+/-2^-7, right=-left, first nonzero0. No corpus retained.',
 prediction='ExactfrozenW094 q=f32(.1*floor(double(f32(p*10.f))+.5)), pactualpublicinverse;sourceamplitudetable;gain1reset+double20mssmoother-beforecurrentinputsample. No delay/staging/fits.',
 primary='All50 fresh full/level_all/last50ms stereo windows RR<=1e-4 ANDpeak<=1e-4;bothfullRR<=.1*continuousfullRR. Additional historicalpeak<=1e-6 and allMID/SIDE retained as diagnostics. Zero/undefined flags, finite/headroom<.9,API/onset0,exactcomponent/readbacks/inputgeneration/sourcepins.',
 diagnostics='OriginalW062 oldlawrejection17/94unchanged. NewW094 seen-cachelawstillfails11/94historicalstrong1e-6. Newfresh common-gates scope deliberate before captures; no relaxationafterresults.',
 coverage='NeutralManualThreshold0Mix100PriorityOff only;doesnotidentifyAGorderingoractiveMix/limiter. Native387/main65nodebank/QM compatibility separate.',
 prospective_metadata_only=True,no_audio_arrays_read_in_proposal=True,no_model_change=True,no_sweep_or_fallback=True,no_retries=True,no_source_Git_device_changes=True)
check=G.validate(payload,old,load_inputs=False);assert check['all_cases_valid']
payload['schema_preflight']=check
with (R/'FRESH-PROPOSAL.json').open('x') as f:json.dump(payload,f,indent=2,allow_nan=False);f.write('\n')
print('freshschema',len(cases),len(windows)*2,'exactphysicalties',sorted({p['output'] for c in cases for p in c['actual_exposed_core_controls'] if abs(p['output'])*10%1==.5}))
