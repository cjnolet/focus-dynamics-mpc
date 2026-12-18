"""Root-only private acquisition materializer. This program never loads a plugin."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import argparse,hashlib,importlib.util,json,math,tempfile
import numpy as np
R=Path(__file__).resolve().parent;M=R.parent.parent
COMMON=M/'parallel20d/06-headroom-gain-oracle/common.py'
KNOWN=M/'parallel20d/06-headroom-gain-oracle/grid/reference/capture-plan.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_common():
    sp=importlib.util.spec_from_file_location('_w002_schema',COMMON);c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c);return c
def write(p,x):
    with Path(p).open('x') as f:f.write(json.dumps(x,indent=2,allow_nan=False)+'\n')
def cases(destination):
    C=load_common();out=[]
    for rate in [48000,96000]:
        bounds=[0]+[round(t*rate)+offset for t,offset in [(.401,17),(.913,29),(1.007,43),(1.031,7),(1.071,19),(1.911,11),(2.317,37),(2.331,41),(3.731,3)]]+[round(4.1*rate)]
        assert len(bounds)==11 and all(a<z for a,z in zip(bounds,bounds[1:]))
        assert all(q%128 for q in bounds[1:-1])
        for label,mix in [('m17',17.),('m63',63.),('m100',100.),('mix-history',63.),('output-history',63.)]:
            params=dict(bypass=False,threshold=0.,auto_gain='Manual ',output=6.,speed=10.,knee='Hard ',
                        priority=0.,tilt=0.,mix=mix,priority_freq=1000.,priority_type='Bell ',priority_on_off='Off ')
            controls=[]
            for j,bypass in enumerate([False,True,True,False,True,False,True,True,False,True]):
                params=dict(params);params['bypass']=bypass
                if label=='mix-history':
                    if j==2:params['mix']=17.
                    if j==7:params['mix']=100.
                if label=='output-history':
                    if j==2:params['output']=-15.
                    if j==7:params['output']=12.
                controls.append(params)
            name=f'w002-bypass-r{rate:06d}-{label}'
            windows={'full':[0,bounds[-1]],'startup20ms':[0,round(.020*rate)],'startup100ms':[0,round(.100*rate)],
                     'pre_first_bypass_last100ms':[bounds[1]-round(.1*rate),bounds[1]]}
            for j,(a,z) in enumerate(zip(bounds,bounds[1:])):
                windows[f'segment{j:02d}']=[a,z]
                for ms in [1,5,10,20,50,100]:
                    windows[f'event{j:02d}_first{ms}ms']=[a,min(z,a+round(ms*rate/1000.))]
            norm=[C.normalized(p) for p in controls]
            out.append(dict(name=name,rate=rate,frames=bounds[-1],bounds=bounds,controls=controls,windows=windows,
                     input=str(destination/'inputs'/f'side-dc-r{rate:06d}-input.npy'),
                     input_f32=str(destination/'inputs'/f'side-dc-r{rate:06d}-input.f32'),
                     expected_normalized_readbacks=norm,
                     actual_exposed_core_controls=[C.inverse(n,p) for n,p in zip(norm,controls)],
                     source_mode='Exact SIDE DC; complete nonzero startup',source_amplitude=.015625,program=label))
    return out
def source(rate):
    x=np.empty((round(4.1*rate),2),np.float32);x[:,0]=np.float32(1./64.);x[:,1]=np.float32(-1./64.);return x
def payload(destination):
    return dict(reference_component='IDX LIVE Intelligent Dynamics Stereo',reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',
                reviewer_plan_sha256=sha(R/'ORACLE-PROPOSAL-FREEZE.json'),cases=cases(destination))
def validate_casewise():
    C=load_common();known=json.loads(KNOWN.read_text());rows=[]
    for c in cases(Path('ROOT_CAPTURE_DIR').resolve()):
        with tempfile.TemporaryDirectory(prefix='w002-schema-',dir=R) as t:
            root=Path(t);x=source(c['rate']);ip=root/'input.npy';raw=root/'input.f32';np.save(ip,x);x.tofile(raw)
            local=dict(c,input=str(ip),input_f32=str(raw))
            proposal=dict(reference_component='IDX LIVE Intelligent Dynamics Stereo',reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',reviewer_plan_sha256='preparing-root-proposal',cases=[local])
            check=C.validate(proposal,known);assert check['all_cases_valid'],check
            rows.append(dict(name=c['name'],valid=True,rate=c['rate'],frames=len(x),bounds=c['bounds'],input_npy_sha256=sha(ip),input_raw_sha256=sha(raw),
                      exact_mid_zero=bool(np.all(.5*(x[:,0].astype(float)+x[:,1].astype(float))==0.)),
                      exact_side_amplitude=True,peak=float(np.max(abs(x))),initial_nonzero_frame=0,
                      all_events_non128_aligned=all(q%128 for q in c['bounds'][1:-1]),
                      maximum_prescribed_linear_output_peak=(1./64.)*10.**(12./20.),new_reference_calls=0))
        assert not root.exists()
    write(R/'PROPOSAL-SCHEMA-VALIDATION.json',dict(complete=True,cases=rows,all10_valid=len(rows)==10 and all(r['valid'] for r in rows),
          maximum_simultaneously_materialized_audio_cases=1,all_temporary_audio_removed=True,new_reference_calls=0,
          schema_helper_sha256=sha(COMMON),known_good_payload_sha256=sha(KNOWN)))
def materialize(destination):
    f=json.loads((R/'ORACLE-PROPOSAL-FREEZE.json').read_text())
    assert sha(__file__)==f['generator_sha256'];assert not destination.exists()
    destination.mkdir();(destination/'inputs').mkdir()
    for rate in [48000,96000]:
        x=source(rate);np.save(destination/'inputs'/f'side-dc-r{rate:06d}-input.npy',x);x.tofile(destination/'inputs'/f'side-dc-r{rate:06d}-input.f32')
    proposed=payload(destination);C=load_common();check=C.validate(proposed,json.loads(KNOWN.read_text()));assert check['all_cases_valid'],check
    original=json.loads((R/'PROPOSAL-SCHEMA-VALIDATION.json').read_text())
    for c,e in zip(proposed['cases'],original['cases']):
        assert c['name']==e['name'] and sha(c['input'])==e['input_npy_sha256'] and sha(c['input_f32'])==e['input_raw_sha256']
    write(destination/'capture-plan.json',proposed);write(destination/'SCHEMA.json',check)
    write(destination/'PREPARATION.json',dict(complete=True,root_only_reference_acquisition=True,plugin_loaded=False,
          frozen_worker_proposal_sha256=sha(R/'ORACLE-PROPOSAL-FREEZE.json'),capture_plan_sha256=sha(destination/'capture-plan.json'),
          new_reference_budget=10,raw_input_files=2,shared_identical_input_per_rate=True))
    print(str(destination/'capture-plan.json'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--validate-casewise',action='store_true');p.add_argument('--destination',type=Path);a=p.parse_args()
    if a.validate_casewise:validate_casewise()
    elif a.destination:materialize(a.destination.resolve())
    else:p.error('Choose --validate-casewise or root-only --destination')
