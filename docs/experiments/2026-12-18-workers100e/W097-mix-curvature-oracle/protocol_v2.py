"""W097 fixed five-level Mix curvature. Contains no vendor loads."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
W,M=R.parent,R.parent.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST=Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD=W/'oracle07-autogain-routing'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);o=importlib.util.module_from_spec(s);s.loader.exec_module(o);return o
G=module(M/'parallel20d/06-headroom-gain-oracle/common.py','_w097_controls')
A=module(W/'W060-mix-linearity/experiment.py','_w097_schema')
S=module(R/'schema.py','_w097_schema_v2')
def check_case(c,report):return S.check_case(c,report,G)
def native(v):
 if isinstance(v,dict):return {str(k):native(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [native(x) for x in v]
 if isinstance(v,np.generic):return native(v.item())
 return v
def dump(p,o):
 with Path(p).open('x') as f:f.write(json.dumps(native(o),indent=2,allow_nan=False)+'\n')
def generate(c):
 n=np.arange(c['frames'],dtype=np.int64);rate=c['rate']
 a=np.zeros(c['frames'],np.float32)
 for lo,hi,amp in [(2*rate,5*rate//2,1/8),(5*rate//2,3*rate,1/4),(3*rate,7*rate//2,1/16),(7*rate//2,15*rate//4,3/16)]:a[lo:hi]=amp
 mid=np.where(n%128<64,1.,-1.)*a
 side=np.where(n%2==0,1/64,-1/64)
 x=np.column_stack((mid+side,mid-side)).astype(np.float32)
 assert np.array_equal(.5*(x[:,0].astype(float)+x[:,1].astype(float)),mid)
 assert np.array_equal(.5*(x[:,0].astype(float)-x[:,1].astype(float)),side)
 return x
def make_cases():
 out=[];rate=48000;frames=4*rate
 for mix in (0,25,50,75,100,'transition'):
  values=[25.,75.] if mix=='transition' else [float(mix)]
  ps=[dict(bypass=False,threshold=-30.,auto_gain='Manual ',output=-18.,speed=10.,knee='Hard ',priority=0.,tilt=0.,mix=v,priority_freq=1000.,priority_type='Bell ',priority_on_off='Off ') for v in values]
  ns=[G.normalized(p) for p in ps]
  c=dict(name=f'w097-mix{mix}-hard-manual-r048000',rate=rate,frames=frames,bounds=[0,11*rate//4,frames] if mix=='transition' else [0,frames],controls=ps,expected_normalized_readbacks=ns,actual_exposed_core_controls=[G.inverse(n,p) for n,p in zip(ns,ps)],input_formula_key='w097-dyadic375-mid-plus-Nyquist-side',windows=dict(full=[0,frames],neutral_prefix=[0,2*rate],active=[2*rate,15*rate//4],first_level_late=[9*rate//4,5*rate//2],second_level_preevent=[21*rate//8,11*rate//4],transition20ms=[11*rate//4,11*rate//4+rate//50],second_level_postevent=[23*rate//8,3*rate],tail=[15*rate//4,frames]))
  x=generate(c);c['input_f32_sha256']=hashlib.sha256(x.tobytes()).hexdigest();del x
  assert all(p['output']==-18. and p['priority_on_off']=='Off ' and p['threshold']==-30. for p in c['actual_exposed_core_controls'])
  out.append(c)
 return out
def cases():return read(R/'CAPTURE-PROPOSAL.json')['cases']
def blend(c):
 b=1.;a=1.-math.exp(-1./(c['rate']*.020));z=np.empty(c['frames'])
 for segment,p in enumerate(c['actual_exposed_core_controls']):
  for n in range(c['bounds'][segment],c['bounds'][segment+1]):b+=(.01*p['mix']-b)*a;z[n]=b
 return z
def verify():
 d=read(R/'PLAN-FREEZE.json')
 for p,h in read(R/'PRECAPTURE-CORRECTION-FREEZE.json')['new_execution_pins'].items():assert sha(p)==h,p
 for p,h in d['pins'].items():assert sha(p)==h,p
 return d
def freeze():
 assert not (R/'PLAN-FREEZE.json').exists()
 assert shutil.disk_usage(R).free>=4*1024**3
 for p in R.glob('*.py'):ast.parse(p.read_text())
 cs=make_cases();known=read(OLD/'validation/capture-plan.json');old=read(OLD/'ROOT-ORACLE-FREEZE.json')
 payload=dict(reference_component=old['component'],reference_bundle=known['reference_bundle'],reviewer_plan_sha256='SCHEMA_PREFLIGHT',cases=[c|dict(input='CASEWISE/input.npy',input_f32='CASEWISE/input.f32') for c in cs])
 schema=G.validate(payload,known,load_inputs=False);assert schema['all_cases_valid'] and schema['cases']==6
 dump(R/'SCHEMA-PREFLIGHT.json',schema)
 dump(R/'CAPTURE-PROPOSAL.json',dict(complete=True,worker='W097',reference_component=old['component'],reference_bundle=known['reference_bundle'],new_stream_budget=6,cached_validation_budget=1,root_only=True,cases=cs))
 libraries={}
 for key,p in [('parallel',W/'libcurrent-main.dylib'),('internal_amplitude',W/'W067-mix-bypass-separation/libcandidate.dylib'),('detector_drive',W/'W095-mix-detector-identity/libcandidate.dylib')]:
  target=R/(key+'.dylib');shutil.copy2(p,target);libraries[key]=dict(library=str(target),sha256=sha(target),source_library=str(p),source_sha256=sha(p))
 dump(R/'PROXY-LIBRARIES.json',dict(complete=True,libraries=libraries,production_candidates=False))
 paths=list(R.glob('*.py'))+list(R.glob('*.dylib'))+[R/'CAPTURE-PROPOSAL.json',R/'SCHEMA-PREFLIGHT.json',R/'PROXY-LIBRARIES.json',W/'CHARTER.md',W/'DISPATCH-NOTES.md',W/'BASELINE.json',W/'W060-mix-linearity/REPORT.md',W/'W066-manual-mix-linearity/REPORT.md',W/'W067-mix-bypass-separation/candidate.patch',W/'W095-mix-detector-identity/candidate.patch',HOST,Path(G.__file__),Path(A.__file__),M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',OLD/'ROOT-ORACLE-FREEZE.json',OLD/'validation/capture-plan.json',Path(old['host']),Path(old['validation_original_reference_f32'])]
 pins={str(p):sha(p) for p in paths};pins.update(read(W/'BASELINE.json')['source_pins'])
 for p,h in read(W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
  if '/Library/Audio/Plug-Ins/VST3/' in p:pins[p]=h
 for p,h in pins.items():assert sha(p)==h,p
 dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W097',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_reference_outputs_before_freeze=False,question='Five-level Mix curvature and one independent control-history transition distinguish fixed shared-wet, internal amplitude and detector-drive model signatures, without fitting.',novelty='Earlier W060/W066 test one63/100necessary relation. This fixes the entire0/25/50/75/100curvature profile plus25to75history contrast and compares three preregistered global proxy signatures. No unique vendor architecture inference.',source='Exact dyadic375Hz squareMID plusNyquistSIDE1/64, same input across allsix48kHardstreams; MID0before2s,1/8[2,2.5),1/4[2.5,3),1/16[3,3.5),3/16[3.5,3.75),0tail; no extra prime/reset/alignment.',controls='ManualOutput-18 grid,Threshold-30,Speed10,PriorityOff,Tilt0; transition at2.75s whileMIDamplitudeconstant. No AutoGain/makeup/offgridOutput or changed detector controls.',witnesses='C25=y0-2*y25+y50; C50=y25-2*y50+y75; C75=y50-2*y75+y100; D=ytransition-x-b_transition*(y100-x), b unity-reset20ms event-first. Fullstereo/MID/SIDE, all8windows retained.',budget='u=2^-24. Curvature budget128u*(abs(ylo)+2abs(ymid)+abs(yhi)+4abs(x))+1e-10; D budget128u*(abs(ytransition)+abs(x)+abs(b*y100)+abs(b*x))+1e-10. These are declared numerical classes, not a theorem of vendor arithmetic. Pair-proxy budget is sum of each witness budget. No outcome-dependent tolerance.',resolution='Atleast2of3proxy fullactive curvature signatures must differ with positive-excessRMS>1e-5, >100times RMSbudget, peakexcess>1e-4; otherwise stop beforecaptures. Parallel witnesses allwithin budget; internal and detector signatures each nonzero/resolved. Same6proxywindows/headroom/onset/API guards required.',reference_classification='Compatible with a registeredproxy only if ALL fullwitness stereochannel samples within sum reference+proxy budgets, plus every guard. Multiple/none means unresolved. Distances to allproxies reported descriptively, never optimized or production acceptance. Positive-excessRMS>1e-6 ANDfractionabovebudget>.01 on active rejects the parallelzero-curvatureclass; no percasegain/time/phasefit.',guards='Allactualandproxyframesfinite,headroom<.9,API0,onset0; all12normalized requested/readbacks/publicinverse exact, six inputs exactsamehash. Neutralprefixcurvature withinbudget; no clippedsampleomission. Fixed4sframes/8windows/3projections retained; no audioFIFO.',acquisition='ROOTONLY1cacheduint32exact validation then6once-onlyraw128streams, freshplugin/case, transientinputcasewisecleanup,private referencesonly. Rootdriver timeout120s; no vendor calls byworker.',limits=['OneHard48kproceduralsource/controlset,notuniversal Mixlaw; models have other known errors.', 'No freshmodelacceptance,DSPcorrection,native387/ARM/state/UI/MPC/CPU/listening/sonicidentity claim.', 'API/onset0doesnotremove causalfilter/envelopephase or measurehardwarelatency.'],pins=pins))
 print('W097_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
def render(Core,library,c):
 x=generate(c);assert hashlib.sha256(x.tobytes()).hexdigest()==c['input_f32_sha256'];y=np.empty_like(x)
 with Core(library,c['rate']) as core:
  assert core.latency==0
  for segment,p in enumerate(c['actual_exposed_core_controls']):
   for at in range(c['bounds'][segment],c['bounds'][segment+1],128):
    stop=min(at+128,c['bounds'][segment+1]);y[at:stop]=core.process(x[at:stop],p)
  assert core.latency==0
 return y
def guard(y):
 ix=np.flatnonzero(np.any(abs(y)>1e-12,axis=1));onset=int(ix[0]) if len(ix) else None
 return dict(finite=bool(np.isfinite(y).all()),peak=float(np.max(abs(y))),headroom=bool(np.max(abs(y))<.9),onset=onset,onset0=onset==0,clipping={str(t):int(np.count_nonzero(abs(y)>=t)) for t in (.9,.989999,.99)})
def witnesses(loader):
 cs=cases();x=generate(cs[0]).astype(float);b=blend(cs[-1])[:,None]
 shape=x.shape;w={k:np.zeros(shape) for k in ['C25','C50','C75','D']};budget={k:np.zeros(shape) for k in w};guards={}
 weights=[[1,0,0,0],[-2,1,0,0],[1,-2,1,0],[0,1,-2,0],[0,0,1,0],[0,0,0,1]]
 u=128*2.**-24
 for i,c in enumerate(cs):
  y=np.asarray(loader(c),float);assert y.shape==shape;guards[c['name']]=guard(y)
  for j,k in enumerate(w):
   coefficient=weights[i][j]
   if coefficient:w[k]+=coefficient*y;budget[k]+=u*abs(coefficient)*abs(y)
  if i==4:w['D']-=b*y;budget['D']+=u*abs(b*y)
  del y
 for k in ['C25','C50','C75']:budget[k]+=u*4*abs(x)+1e-10
 w['D']+=-x+b*x;budget['D']+=u*(abs(x)+abs(b*x))+1e-10
 return w,budget,guards
def projections(y):return dict(stereo=y,MID=.5*(y[:,0]+y[:,1]),SIDE=.5*(y[:,0]-y[:,1]))
def compare(a,b,budget):
 rows=[];pa,pb=projections(a),projections(b);bud=dict(stereo=budget,MID=np.mean(budget,axis=1),SIDE=np.mean(budget,axis=1))
 for label,(lo,hi) in cases()[0]['windows'].items():
  for q in ('stereo','MID','SIDE'):
   e=pa[q][lo:hi]-pb[q][lo:hi];bound=bud[q][lo:hi];excess=np.maximum(abs(e)-bound,0.);ref=pb[q][lo:hi];norm=float(np.linalg.norm(ref));above=int(np.count_nonzero(excess));n=e.size
   rows.append(dict(label=label,bounds=[lo,hi],quantity=q,absolute_rms=float(np.sqrt(np.mean(e*e))),relative_rms=float(np.linalg.norm(e))/max(norm,1e-20),relative_rms_defined=norm>0,reference_zero_energy=norm==0,denominator_floored=norm<1e-20,peak_error=float(np.max(abs(e))),excess_rms=float(np.sqrt(np.mean(excess*excess))),excess_peak=float(np.max(excess)),above_budget_channel_samples=above,total_channel_samples=n,above_budget_fraction=above/n,budget_rms=float(np.sqrt(np.mean(bound*bound))),within_budget=above==0))
 return rows
def active(rows):return next(v for v in rows if v['label']=='active' and v['quantity']=='stereo')
def goodguards(g):return all(v['finite'] and v['headroom'] and v['onset0'] for v in g.values())
def engineering():
 verify();h=module(HOST,'_w097_core');sc=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w097_scope');Core=sc.make_scoped_core(h.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
 libs=read(R/'PROXY-LIBRARIES.json')['libraries'];data={};results={}
 for key,row in libs.items():
  data[key]=witnesses(lambda c:render(Core,row['library'],c));ws,bs,gs=data[key]
  zero={k:compare(ws[k],np.zeros_like(ws[k]),bs[k]) for k in ws}
  results[key]=dict(guards=gs,zero_witnesses=zero,all_guards=goodguards(gs))
 pairs={}
 keys=list(data)
 for i,key in enumerate(keys):
  for other in keys[i+1:]:
   a,ab,_=data[key];b,bb,_=data[other]
   records={k:compare(a[k],b[k],ab[k]+bb[k]) for k in a}
   selected=[active(records[k]) for k in ['C25','C50','C75']]
   resolved=any(v['excess_rms']>1e-5 and v['excess_rms']>100*v['budget_rms'] and v['excess_peak']>1e-4 for v in selected)
   pairs[key+'/'+other]=dict(records=records,resolved=resolved)
 guards=all(v['all_guards'] for v in results.values())
 parallelzero=all(v['within_budget'] for records in results['parallel']['zero_witnesses'].values() for v in records)
 prefixzero=all(next(v for v in records if v['label']=='neutral_prefix' and v['quantity']=='stereo')['within_budget'] for result in results.values() for records in result['zero_witnesses'].values())
 # Require every pair resolvable: no acquisition merely to distinguish the already
 # rejected parallel model from two equivalent proposed alternatives.
 ready=guards and parallelzero and prefixzero and all(v['resolved'] for v in pairs.values())
 dump(R/'ENGINEERING.json',dict(complete=True,all_pass=ready,core_streams=18,proxy_results=results,pairwise=pairs,all_guards=guards,parallel_zero=parallelzero,neutral_prefix_zero=prefixzero,reference_calls=0,candidate_audio_saved=0))
 verify();print('ENGINEERING',ready,flush=True)
def analyze(manifest_path,output):
 verify();assert read(R/'ENGINEERING.json')['all_pass']
 manifest=read(manifest_path)
 for key in ['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry']:assert manifest[key] is True,key
 assert manifest['new_reference_streams']==6 and manifest['cached_validation_streams']==1
 records={v['name']:v for v in manifest['cases']};assert list(records)==[c['name'] for c in cases()]
 def load(c):
  v=records[c['name']];assert sha(v['reference_raw'])==v['reference_raw_sha256'];assert v['input_raw_sha256']==c['input_f32_sha256'];assert v['actual_process_controls']==c['actual_exposed_core_controls'];check_case(c,read(v['host_report']));return np.fromfile(v['reference_raw'],np.float32).reshape(-1,2)
 ws,bs,gs=witnesses(load);zero={k:compare(ws[k],np.zeros_like(ws[k]),bs[k]) for k in ws}
 prefixes=all(next(v for v in rows if v['label']=='neutral_prefix' and v['quantity']=='stereo')['within_budget'] for rows in zero.values())
 guardspass=goodguards(gs) and prefixes
 h=module(HOST,'_w097_core2');sc=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w097_scope2');Core=sc.make_scoped_core(h.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
 comparisons={};compatible=[]
 for key,row in read(R/'PROXY-LIBRARIES.json')['libraries'].items():
  pw,pb,pg=witnesses(lambda c:render(Core,row['library'],c));rr={k:compare(ws[k],pw[k],bs[k]+pb[k]) for k in ws};ok=guardspass and goodguards(pg) and all(v['within_budget'] for rows in rr.values() for v in rows)
  comparisons[key]=dict(records=rr,compatible_all_samples=ok)
  if ok:compatible.append(key)
  del pw,pb
 rejection=all(active(zero[k])['excess_rms']>1e-6 and active(zero[k])['above_budget_fraction']>.01 for k in ['C25','C50','C75']) and guardspass
 status='GUARD_FAILURE_UNRESOLVED' if not guardspass else 'ONE_REGISTERED_PROXY_COMPATIBLE' if len(compatible)==1 else 'NO_REGISTERED_PROXY_COMPATIBLE' if not compatible else 'MULTIPLE_REGISTERED_PROXIES_COMPATIBLE'
 dump(output,dict(complete=True,worker='W097',experiment_count=1,verdict=status,shared_wet_zero_curvature_rejected=rejection,compatible_registered_proxies=compatible,unique_vendor_algorithm_identified=False,all_guards_pass=guardspass,guards=gs,zero_witnesses=zero,proxy_comparisons=comparisons,coverage=dict(reference_streams=6,proxy_streams=18,witnesses=4,windows=8,quantities=3,records_per_signature=96),new_reference_streams_root=6,cached_validation_streams_root=1,worker_vendor_loads=0,saved_candidate_audio=0,candidate_patch=False,development_eligible=False,production_acceptance=False,plan_sha256=sha(R/'PLAN-FREEZE.json'),limits=verify()['limits']))
 print('W097_RESULT',status,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('command',choices=['freeze','engineering','analyze']);p.add_argument('--manifest',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
 if a.command=='freeze':freeze()
 elif a.command=='engineering':engineering()
 else:analyze(a.manifest,a.output)
