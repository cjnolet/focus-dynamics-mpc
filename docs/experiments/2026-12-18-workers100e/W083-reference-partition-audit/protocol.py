"""W083 fixed-frame process partition audit. This module never loads Waves."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, shutil, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parent;M=W.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST=Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD=W/'oracle07-autogain-routing';ORIGINAL=M/'parallel20b/01-oracle-release'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=module(M/'parallel20d/06-headroom-gain-oracle/common.py','_w083_schema')
C=module(W/'common.py','_w083_common')
def native(x):
 if isinstance(x,dict):return {str(k):native(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [native(v) for v in x]
 if isinstance(x,np.generic):return native(x.item())
 return x
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(native(v),indent=2,allow_nan=False)+'\n')
def originals():
 specs=[(W/'oracle06-steady-side-spectrum/reference','w037-steady-side-r048000-hard-s001-probe'),
  (M/'parallel20d/root-fresh-bootstrap/reference','fresh-bootstrap-03-r096000')]
 out=[]
 for folder,name in specs:
  plan=read(folder/'capture-plan.json');c=next(c for c in plan['cases'] if c['name']==name)
  c=dict(c);c['original_plan']=str(folder/'capture-plan.json');c['original_host_report']=str(folder/'HOST-REPORT.json')
  c['original_reference_raw']=str(folder/(name+'-reference.f32'))
  c['original_reference_raw_sha256']=sha(c['original_reference_raw'])
  c['input_sha256']=sha(c['input']);c['input_f32_sha256']=sha(c['input_f32'])
  c['expected_normalized_readbacks']=[G.normalized(p) for p in c['controls']]
  c['actual_exposed_core_controls']=[G.inverse(n,p) for n,p in zip(c['expected_normalized_readbacks'],c['controls'])]
  c['original_name']=name;c['process_partition']=[128];out.append(c)
 return out
def configs(os):
 patterns=[('one',[1]),('thirtyseven',[37]),('irregular',[1,37,128,7,64,3,89,16,127])]
 return [c|dict(name='w083-'+label+'-'+c['name'],partition_label=label,process_partition=pattern) for c in os for label,pattern in patterns]
def schedule(c):
 pattern=c['process_partition'];at=0;calls=0;mini=128;maxi=0;digest=1469598103934665603;events=[]
 for a,z in zip(c['bounds'],c['bounds'][1:]):
  start=calls
  while a<z:
   n=min(pattern[at%len(pattern)],z-a);at+=1;calls+=1;a+=n;mini=min(mini,n);maxi=max(maxi,n)
   digest=((digest^n)*1099511628211)&((1<<64)-1)
  events.append(calls-start)
 return dict(process_calls=calls,minimum_process_count=mini,maximum_process_count=maxi,
  schedule_fnv1a64_decimal=str(digest),event_process_calls=events)
def validate(payload,known,load_inputs=True):
 v=G.validate(payload,known,load_inputs=load_inputs)
 for c in payload['cases']:
  p=c.get('process_partition');valid=isinstance(p,list) and bool(p) and all(type(n) is int and 1<=n<=128 for n in p)
  if not valid:v['errors'].append(dict(name=c['name'],errors=['partition:integer1..128']))
 v['all_cases_valid']=not v['errors'];return v
def check_host_case(c,h,require_schedule=True):
 assert h['complete'] and h['component']=='IDX LIVE Intelligent Dynamics Stereo'
 assert len(h['cases'])==len(h['preflight'])==1
 q=h['cases'][0];pre=h['preflight'][0]
 assert q['name']==pre['name']==c['name'] and q['rate']==c['rate'] and q['frames']==c['frames']
 assert len(q['events'])==len(pre['readbacks'])==len(c['controls'])
 for ix,(e,n) in enumerate(zip(q['events'],c['expected_normalized_readbacks'])):
  assert e['frame']==c['bounds'][ix]
  for rb in (pre['readbacks'][ix],e['readbacks']):
   for k,v in n.items():
    assert np.float32(rb[k]['normalized_requested'])==np.float32(v),(ix,k,'request')
    assert np.float32(rb[k]['normalized_readback'])==np.float32(v),(ix,k,'readback')
 if require_schedule:
  assert q['process_partition']==c['process_partition'] and q['prepare_maximum']==128
  for k,v in schedule(c).items():
   if k!='event_process_calls':assert q[k]==v,(k,q[k],v)
 return dict(final=q['reported_latency_samples'],segments=[dict(frame=e['frame'],before=e['reported_latency_before_segment'],after=e['reported_latency_after_segment']) for e in q['events']])
def onset(x,threshold):
 a=np.flatnonzero(np.any(np.abs(x.astype(float))>threshold,axis=1));return int(a[0]) if len(a) else None
def onset_record(x,y,r):
 d={}
 for t in (0.,1e-9,1e-8):
  a,b,c=onset(x,t),onset(y,t),onset(r,t)
  d[str(t)]=dict(input=a,output=b,cached128=c,output_minus_input=None if a is None or b is None else b-a,
   output_minus_cached128=None if b is None or c is None else b-c)
 return d
def delta(y,r):
 a=y.view(np.uint32);b=r.view(np.uint32);different=a!=b;frames=np.any(different,axis=1)
 ix=np.flatnonzero(frames)
 return dict(uint32_exact=not np.any(different),different_channel_samples=int(different.sum()),
  different_frames=int(frames.sum()),first_different_frame=int(ix[0]) if len(ix) else None,**C.metric(y,r))
def records(y,r,c):
 return {label:dict(bounds=bounds,**delta(y[bounds[0]:bounds[1]],r[bounds[0]:bounds[1]])) for label,bounds in c['windows'].items()}
def render(Core,c,x):
 y=np.empty_like(x);pattern=c['process_partition'];at=0;calls=0
 with Core(W/'libcurrent-main.dylib',c['rate']) as core:
  assert core.latency==0
  for a,z,p in zip(c['bounds'],c['bounds'][1:],c['actual_exposed_core_controls']):
   while a<z:
    n=min(pattern[at%len(pattern)],z-a);at+=1;y[a:a+n]=core.process(x[a:a+n],p);a+=n;calls+=1
   assert core.latency==0
  assert core.scope_calls==calls
 assert np.isfinite(y).all();return y

def verify():
 f=read(R/'PLAN-FREEZE.json')
 for p,h in f['pins'].items():assert sha(p)==h,p
 return f
def freeze():
 assert shutil.disk_usage(R).free>=4*1024**3
 for p in R.glob('*.py'):ast.parse(p.read_text())
 json.dumps(native(dict(f=np.float32(0),i=np.int64(1),b=np.bool_(True))),allow_nan=False)
 os=originals();cs=configs(os);base=read(OLD/'reference/capture-plan.json')
 proposal=dict(complete=True,reference_component=base['reference_component'],reference_bundle=base['reference_bundle'],
  cases=cs,originals=os,new_configuration_render_budget=6,cached_128_validation_budget=1,root_only=True,
  independent_new_input_programs=0)
 payload={k:v for k,v in proposal.items() if k.startswith('reference_')};payload.update(reviewer_plan_sha256='PREFLIGHT',cases=cs)
 schema=validate(payload,base);assert schema['all_cases_valid'];dump(R/'SCHEMA-PREFLIGHT.json',schema)
 for c in os:
  x=np.load(c['input'],allow_pickle=False);r=np.fromfile(c['original_reference_raw'],np.float32).reshape(-1,2)
  assert x.shape==r.shape==(c['frames'],2) and np.isfinite(x).all() and np.isfinite(r).all()
  assert np.array_equal(x.view(np.uint32),np.fromfile(c['input_f32'],np.float32).reshape(-1,2).view(np.uint32))
  oldh=read(c['original_host_report']);ix=next(i for i,q in enumerate(oldh['cases']) if q['name']==c['name'])
  h=oldh|dict(cases=[oldh['cases'][ix]],preflight=[next(q for q in oldh['preflight'] if q['name']==c['name'])])
  check_host_case(c,h,False)
 dump(R/'CAPTURE-PROPOSAL.json',proposal)
 paths=list(R.glob('*.py'))+[R/'SCHEMA-PREFLIGHT.json',R/'CAPTURE-PROPOSAL.json',R/'capture.cpp',R/'capture-host',R/'HOST-BUILD.json',
  R/'capture-partition.patch',R/'PREPROCESSED-OWN-MAIN.txt',W/'CHARTER.md',W/'DISPATCH-NOTES.md',W/'BASELINE.json',W/'common.py',
  W/'libcurrent-main.dylib',HOST,M/'parallel20d/06-headroom-gain-oracle/common.py',
  M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
  ORIGINAL/'capture.cpp',ORIGINAL/'capture-host',ORIGINAL/'physical_controls.hpp',ORIGINAL/'HOST-BUILD.json',
  W/'W066-manual-mix-linearity/root_acquire.py',W/'W082-limiter-memory-discriminator/protocol.py',OLD/'ROOT-ORACLE-FREEZE.json']
 for c in os:paths.extend(Path(c[k]) for k in ('input','input_f32','original_plan','original_host_report','original_reference_raw'))
 pins={str(p):sha(p) for p in paths}
 for p,h in read(W/'BASELINE.json')['source_pins'].items():assert sha(p)==h,p;pins[p]=h
 for p,h in read(W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
  if '/Library/Audio/Plug-Ins/VST3/' in p:assert sha(p)==h,p;pins[p]=h
 dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W083',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
  scientific_outputs_before_freeze=False,question='Does IDX Live raw fixed-frame audio/parameter response depend on process-call partition with original prepare maximum128?',
  hypothesis='Same pinned input/control program and original eventframes yield identical raw float32 audio for process patterns1,37,fixedirregular versus original128.',
  data_order=[c['name'] for c in cs],original_programs=[c['name'] for c in os],patterns=[[1],[37],[1,37,128,7,64,3,89,16,127]],
  partition_contract='Pattern advances globally once per process call, including bound-shortened calls; freshinstance eachstream; originalbounds nevermoved; noextrareset/priming/PDC/FIFO/trim/resampling/alignment/gain/time/phasefit.',
  prepare_contract='createPluginInstance,setPlayConfigDetails,prepareToPlay and allocatedmaximum remain128 in allconfigs and noaudio preflight.',
  scoring='Alloriginalrawframes and everyoriginalnamedwindow stereo, uint32diffcount/firstdiff/ABS/RR/peak/strict1e-4; fixed-onset0/1e-9/1e-8 and APIbefore/after/final reportedseparately. No outputshift.',
  verdicts='Exactinvariance if all6 uint32exact; numericalvariation if allstrict but somediffs; rawpartitiondependence if anyfixedwindow failsstrict. Also retain anyexactdifference regardlessstrict. Originalstrictcore-vendorerrors and strictlosses vs cached128 retained. API/nonzeroonset changes identify contract/transporttimingimpact, neveraDSPdelaytarget.',
  engineering='FOCUS positivepartitioninvariance on bothsameprograms/all4patterns; syntheticcausal blockdelayednegative onsetchecker; invalidschema and readback rejection; sourcereproof/preprocess ownmain.',
  new_reference_budget_root=6,cached_validation_budget_root=1,worker_vendor_loads=0,independent_new_inputs=0,
  validation='Patchedhost128 replays fullcached96k automation uint32exact plus exactoriginalreadbacks/API/schedule before sixonceonlynewconfigs.',
  limits=['Two existing programs, sixnewconfigrenders, not independentinputs or broadreferenceacceptance.',
   'NoDSPcandidate/modelsourceedit/hostdelayencoding/nativeARMUIstate/device/listening/CPU/hardwareroundtrip claim.',
   'Firstsignal latency is distinct from causal filter/envelopephase. Host may reject1frame: reportcontractfailure, neverinventmodeldelay.'],pins=pins))
 print('W083_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

def analyze(manifest,output):
 verify();assert read(R/'ENGINEERING.json')['all_pass'];m=read(manifest)
 for k in ('root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','all_control_readbacks_exact','once_only_no_retry'):assert m[k] is True,k
 assert m['new_reference_streams']==6 and m['cached_validation_streams']==1
 prop=read(R/'CAPTURE-PROPOSAL.json');cs=prop['cases'];assert [c['name'] for c in cs]==[c['name'] for c in m['cases']]
 host=module(HOST,'_w083_analysis_core');scope=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w083_analysis_scope')
 Core=scope.make_scoped_core(host.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
 rows=[]
 for c,q in zip(cs,m['cases']):
  assert sha(q['reference_raw'])==q['reference_raw_sha256'];h=read(q['host_report']);lat=check_host_case(c,h)
  cp=read(q['capture_plan'])['cases'][0]
  for k,v in c.items():assert cp[k]==v,k
  x=np.load(c['input'],allow_pickle=False);y=np.fromfile(q['reference_raw'],np.float32).reshape(-1,2)
  r=np.fromfile(c['original_reference_raw'],np.float32).reshape(-1,2);assert y.shape==r.shape==x.shape and np.isfinite(y).all()
  core=render(Core,c,x);oldrec=records(core,r,c);newrec=records(core,y,c);rr=records(y,r,c)
  losses=[label for label in oldrec if oldrec[label]['strict'] and not newrec[label]['strict']]
  original=read(c['original_host_report']);oh=dict(original,cases=[next(q for q in original['cases'] if q['name']==c['original_name'])],preflight=[next(q for q in original['preflight'] if q['name']==c['original_name'])])
  oldlat=check_host_case(c|dict(name=c['original_name']),oh,False)
  rows.append(dict(name=c['name'],original=c['original_name'],pattern=c['process_partition'],rate=c['rate'],frames=c['frames'],
   full=delta(y,r),original_windows=rr,onset=onset_record(x,y,r),API_reported=lat,API_cached128=oldlat,API_unchanged=lat==oldlat,
   core_vs_cached128=oldrec,core_vs_newpartition=newrec,original_strict_core_window_losses=losses,schedule=schedule(c)))
  del x,y,r,core
 exact=all(q['full']['uint32_exact'] for q in rows);strict=all(all(v['strict'] for v in q['original_windows'].values()) for q in rows)
 status='EXACT_PARTITION_INVARIANCE_ON_TWO_PROGRAMS' if exact else 'NUMERICAL_VARIATION_WITHIN_STRICT_ON_TWO_PROGRAMS' if strict else 'RAW_FIXEDFRAME_PARTITION_DEPENDENCE_DETECTED'
 result=dict(complete=True,worker='W083',experiment_count=1,verdict=status,all6_uint32_exact=exact,all_original_windows_strict=strict,
  API_unchanged=all(q['API_unchanged'] for q in rows),cases=rows,new_reference_configurations=6,independent_new_input_programs=0,cached_validation=1,
  worker_vendor_loads=0,development_eligible=False,production_acceptance=False,candidate_patch=False,saved_candidate_audio=0,
  acquisition_manifest=str(manifest),acquisition_sha256=sha(manifest),plan_sha256=sha(R/'PLAN-FREEZE.json'),limits=read(R/'PLAN-FREEZE.json')['limits'])
 verify();dump(output,result);print('W083_RESULT',status,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('command',choices=['freeze','analyze']);p.add_argument('--manifest');p.add_argument('--output');a=p.parse_args()
 freeze() if a.command=='freeze' else analyze(a.manifest,a.output)
