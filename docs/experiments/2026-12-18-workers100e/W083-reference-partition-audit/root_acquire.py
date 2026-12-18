"""ROOT ONLY: one original128 validation, then6 once-only process-partition configs.
Never execute from worker. Root serializes all vendor component loads.
"""
from pathlib import Path
import argparse, ast, importlib.util, shutil, subprocess, sys, tempfile, traceback
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('_w083_protocol',Path(__file__).with_name('protocol.py'));P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
np=P.np

def launch(argv,folder):
 with (folder/'stdout').open('x') as out,(folder/'stderr').open('x') as err:r=subprocess.run(argv,stdout=out,stderr=err,timeout=180)
 P.dump(folder/'EXIT.json',dict(returncode=r.returncode));assert r.returncode==0

def acquire(destination,serialized):
 assert serialized is True;P.verify();assert P.read(P.R/'ENGINEERING.json')['all_pass']
 ready=P.read(P.R/'ROOT-READY-REQUEST.json')
 for p,h in ready['pins'].items():assert P.sha(p)==h,p
 prop=P.read(P.R/'CAPTURE-PROPOSAL.json');cs=prop['cases'];validation=prop['originals'][1]
 destination=Path(destination).resolve();assert not destination.exists(),'Fresh once-only destination; no overwrite/retry.'
 assert shutil.disk_usage(destination.parent).free>=4*1024**3
 destination.mkdir();(destination/'reference').mkdir();(destination/'validation').mkdir()
 binary=str(P.R/'capture-host');P.dump(destination/'ROOT-ORACLE-FREEZE.json',dict(complete=True,worker='W083',
  new_configuration_budget=6,cached_validation_budget=1,independent_new_input_programs=0,root_serialized=True,once_only=True,
  component=prop['reference_component'],host=binary,host_sha256=P.sha(binary),prepare_maximum=128,
  plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'),ready_sha256=P.sha(P.R/'ROOT-READY-REQUEST.json'),order=[c['name'] for c in cs]))
 def payload(c):return dict(reference_component=prop['reference_component'],reference_bundle=prop['reference_bundle'],
  reviewer_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'),cases=[c])
 vp=payload(validation);assert P.validate(vp,vp)['all_cases_valid'];P.dump(destination/'validation/capture-plan.json',vp)
 launch([binary,str(destination/'validation/capture-plan.json')],destination/'validation')
 vh=P.read(destination/'validation/HOST-REPORT.json');vlat=P.check_host_case(validation,vh)
 raw=destination/'validation'/vh['cases'][0]['output']
 assert raw.read_bytes()==Path(validation['original_reference_raw']).read_bytes(),'Patched128mustmatchcachedwholeuint32'
 original=P.read(validation['original_host_report']);oldcase=next(q for q in original['cases'] if q['name']==validation['name']);oldpre=next(q for q in original['preflight'] if q['name']==validation['name'])
 assert vh['preflight'][0]==oldpre
 for key in ('name','rate','frames','output','reported_latency_samples','events'):assert vh['cases'][0][key]==oldcase[key],key
 P.dump(destination/'VALIDATION-PASS.json',dict(complete=True,fulluint32exact=True,control_readbacks_exact=True,API_unchanged=True,API=vlat,schedule=P.schedule(validation)))
 manifest=[]
 for c in cs:
  assert shutil.disk_usage(destination).free>=4*1024**3;P.verify()
  with tempfile.TemporaryDirectory(prefix=c['name']+'-',dir=destination) as temporary:
   tmp=Path(temporary);payloadcase=payload(c);assert P.validate(payloadcase,vp)['all_cases_valid'];P.dump(tmp/'capture-plan.json',payloadcase)
   launch([binary,str(tmp/'capture-plan.json')],tmp)
   h=P.read(tmp/'HOST-REPORT.json');lat=P.check_host_case(c,h)
   out=tmp/h['cases'][0]['output'];y=np.fromfile(out,np.float32).reshape(-1,2)
   assert y.shape==(c['frames'],2) and np.isfinite(y).all()
   target=destination/'reference'/out.name;assert not target.exists();out.rename(target)
   hp=destination/'reference'/(c['name']+'-HOST-REPORT.json');cp=destination/'reference'/(c['name']+'-CAPTURE-PLAN.json')
   P.dump(hp,h);P.dump(cp,payloadcase)
   manifest.append(dict(name=c['name'],reference_raw=str(target),reference_raw_sha256=P.sha(target),capture_plan=str(cp),
    host_report=str(hp),input_raw_sha256=P.sha(c['input_f32']),frames=len(y),peak=float(np.max(np.abs(y))),API_reported=lat))
   print('CAPTURED',c['name'],'peak',manifest[-1]['peak'],flush=True);del y
 P.verify();P.dump(destination/'ACQUISITION-RESULT.json',dict(complete=True,root_serialized_capture=True,cached_validation_uint32_exact=True,
  component_pins_verified=True,all_control_readbacks_exact=True,once_only_no_retry=True,new_reference_streams=6,cached_validation_streams=1,
  independent_new_input_programs=0,cases=manifest,casewise_temporary_cleanup=True,saved_candidate_audio=0,source_or_device_changes=0))
 P.analyze(destination/'ACQUISITION-RESULT.json',destination/'REFERENCE-RESULT.json')
if __name__=='__main__':
 ast.parse(Path(__file__).read_text());p=argparse.ArgumentParser(description=__doc__);p.add_argument('--destination',type=Path,required=True)
 p.add_argument('--root-serialized',action='store_true',required=True);a=p.parse_args()
 try:acquire(a.destination,a.root_serialized)
 except BaseException as e:
  if a.destination.exists() and not (a.destination/'ERROR.json').exists():P.dump(a.destination/'ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
  raise
