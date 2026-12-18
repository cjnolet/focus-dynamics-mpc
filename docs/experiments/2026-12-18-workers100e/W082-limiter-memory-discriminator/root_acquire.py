"""ROOT ONLY: W082 cached validation then four once-only casewise streams.
Worker must not execute this file. Root independently authorizes serialized use.
"""
from pathlib import Path
import argparse, ast, importlib.util, shutil, subprocess, sys, tempfile, traceback
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('_w082_protocol',Path(__file__).with_name('protocol.py'))
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
np=P.np

def launch(argv,folder):
    with (folder/'stdout').open('x') as o,(folder/'stderr').open('x') as e:
        r=subprocess.run(argv,stdout=o,stderr=e,timeout=120)
    P.dump(folder/'EXIT.json',dict(returncode=r.returncode));assert r.returncode==0

def acquire(destination,serialized):
    assert serialized is True
    P.verify();assert P.read(P.R/'ENGINEERING.json')['all_pass']
    ready=P.read(P.R/'ROOT-READY-REQUEST.json')
    for p,h in ready['pins'].items():assert P.sha(p)==h,p
    expected=P.read(P.R/'CAPTURE-PROPOSAL.json');cs=expected['cases']
    old=P.read(P.OLD/'ROOT-ORACLE-FREEZE.json')
    destination=Path(destination).resolve()
    assert not destination.exists(),'Fresh once-only destination; no overwrite or silent retry.'
    assert shutil.disk_usage(destination.parent).free>=4*1024**3
    destination.mkdir();(destination/'reference').mkdir();(destination/'validation').mkdir()
    pinpaths=[P.R/'PLAN-FREEZE.json',P.R/'CAPTURE-PROPOSAL.json',P.R/'ENGINEERING.json',
        P.R/'protocol.py',Path(__file__).resolve(),Path(old['host']),
        P.OLD/'validation/capture-plan.json',Path(old['validation_original_reference_f32'])]
    pins={str(p):P.sha(p) for p in pinpaths}
    P.dump(destination/'ROOT-ORACLE-FREEZE.json',dict(complete=True,worker='W082',
        new_reference_budget=4,validation_budget=1,component=old['component'],host=old['host'],
        source_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'),root_serialized=True,once_only=True,
        casewise_transient_inputs=True,case_order=[c['name'] for c in cs],pins=pins))
    vplan=P.read(P.OLD/'validation/capture-plan.json')
    P.dump(destination/'validation/capture-plan.json',vplan)
    launch([old['host'],str(destination/'validation/capture-plan.json')],destination/'validation')
    vh=P.read(destination/'validation/HOST-REPORT.json')
    assert vh['complete'] and vh['component']==old['component'] and len(vh['cases'])==1
    assert vh['cases'][0]['reported_latency_samples']==0
    vraw=destination/'validation'/vh['cases'][0]['output']
    assert vraw.read_bytes()==Path(old['validation_original_reference_f32']).read_bytes()
    # Mandatory replay transport/readbacks must also match its original known-good report.
    oldh=P.read(P.W/'oracle07-autogain-routing/validation/HOST-REPORT.json')
    for k in ('component','preflight','cases'):assert vh[k]==oldh[k],k
    P.dump(destination/'VALIDATION-PASS.json',dict(complete=True,fulluint32exact=True,API0=True,readbacks_exact=True))
    manifest=[]
    for c in cs:
        assert shutil.disk_usage(destination).free>=4*1024**3
        with tempfile.TemporaryDirectory(prefix=c['name']+'-',dir=destination) as temporary:
            tmp=Path(temporary);x=P.generate(c)
            assert P.hashlib.sha256(x.tobytes()).hexdigest()==c['input_raw_sha256']
            ip,raw=tmp/'input.npy',tmp/'input.f32';np.save(ip,x);x.tofile(raw)
            case=c|dict(input=str(ip),input_f32=str(raw),input_sha256=P.sha(ip),input_f32_sha256=P.sha(raw))
            payload=dict(reference_component=old['component'],reference_bundle=expected['reference_bundle'],
                reviewer_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'),cases=[case])
            schema=P.G.validate(payload,vplan);assert schema['all_cases_valid'] and schema['cases']==1
            P.dump(tmp/'capture-plan.json',payload)
            launch([old['host'],str(tmp/'capture-plan.json')],tmp)
            h=P.read(tmp/'HOST-REPORT.json');actual=P.check_host_case(c,h)
            output=tmp/h['cases'][0]['output'];y=np.fromfile(output,np.float32).reshape(-1,2)
            assert y.shape==x.shape and np.isfinite(y).all()
            target=destination/'reference'/output.name;assert not target.exists();output.rename(target)
            hp=destination/'reference'/(c['name']+'-HOST-REPORT.json')
            cp=destination/'reference'/(c['name']+'-CAPTURE-PLAN.json')
            P.dump(hp,h);P.dump(cp,payload)
            manifest.append(dict(name=c['name'],reference_raw=str(target),reference_raw_sha256=P.sha(target),
                capture_plan=str(cp),host_report=str(hp),input_raw_sha256=case['input_f32_sha256'],
                frames=len(y),peak=float(np.max(np.abs(y))),actual_process_controls=actual))
            print('CAPTURED',c['name'],'peak',manifest[-1]['peak'],flush=True)
            del x,y
    for p,h in pins.items():assert P.sha(p)==h,p
    P.verify()
    P.dump(destination/'ACQUISITION-RESULT.json',dict(complete=True,root_serialized_capture=True,
        cached_validation_uint32_exact=True,component_pins_verified=True,all_control_readbacks_exact=True,
        all_API_latencies_zero=True,once_only_no_retry=True,new_reference_streams=4,cached_validation_streams=1,
        cases=manifest,casewise_transient_inputs_cleaned=True,candidate_audio_saved=0,source_or_device_changes=0))
    P.analyze(destination/'ACQUISITION-RESULT.json',destination/'REFERENCE-RESULT.json')
if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--root-serialized',action='store_true',required=True);a=p.parse_args()
    try:acquire(a.destination,a.root_serialized)
    except BaseException as e:
        if a.destination.exists() and not (a.destination/'ERROR.json').exists():
            P.dump(a.destination/'ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
        raise
