"""W099 prospective fixed-law fresh qualification. Never loads Waves."""
from pathlib import Path
import argparse, ast, copy, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
W=R.parent
M=W.parent
S=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST=Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
RATES=(44100,48000,96000,192000)
LEVELS=(-26.25,-18.75,-11.25,2.25,3.75,5.25,-11.2499,-11.2501,2.2499,2.2501,-23.65,13.35)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def module(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
P=module(W/'W062-output-quantization-holdout/protocol.py','_w099_prior')
G=P.G
def builtin(v):
    if isinstance(v,dict):return {str(k):builtin(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [builtin(x) for x in v]
    if isinstance(v,np.generic):return v.item()
    return v
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(builtin(v),indent=2,allow_nan=False)+'\n')
def cases():
    result=[]
    for rate in RATES:
        quarter=rate//4
        controls=[dict(bypass=False,threshold=0.,auto_gain='Manual ',output=level,speed=23.,knee='Hard ',priority=0.,tilt=0.,mix=100.,priority_freq=1000.,priority_type='Bell ',priority_on_off='Off ') for level in LEVELS]
        bounds=[i*quarter for i in range(len(controls)+1)]
        windows={'full':[0,bounds[-1]]}
        for i,(a,z) in enumerate(zip(bounds,bounds[1:])):
            windows[f'level_{i:02d}_all']=[a,z]
            windows[f'level_{i:02d}_settled']=[z-rate//20,z]
        norm=[G.normalized(p) for p in controls]
        actual=[G.inverse(n,p) for n,p in zip(norm,controls)]
        result.append(dict(name=f'w099-fresh-halfup-r{rate:06d}',rate=rate,frames=bounds[-1],bounds=bounds,controls=controls,windows=windows,
            expected_normalized_readbacks=norm,actual_exposed_core_controls=actual,input='ROOT_TRANSIENT/input.npy',input_f32='ROOT_TRANSIENT/input.f32'))
    return result
def generate(c):
    y=np.empty((c['frames'],2),np.float32)
    y[0::2,0],y[1::2,0]=2.**-7,-2.**-7;y[:,1]=-y[:,0]
    return y
def qdb(v):
    p=np.float32(min(24.,max(-30.,float(np.float32(v)))))
    scaled=np.float32(p*np.float32(10))
    b=min(240,max(-300,math.floor(float(scaled)+.5)))
    return np.float32(.1*b)
def validate(payload,known,load_inputs=True):
    # Reuse every existing schema check unchanged, admitting the two additional
    # rates explicitly. The adapted copy is metadata validation only; the real
    # capture payload is never changed, and its rate is asserted below/at host.
    shadow=copy.deepcopy(payload)
    for c in shadow['cases']:
        assert c['rate'] in RATES
        if c['rate'] not in (48000,96000):c['rate']=48000
    result=G.validate(shadow,known,load_inputs=load_inputs)
    result['rate_extension']=dict(allowed=list(RATES),actual=[c['rate'] for c in payload['cases']],all_other_checks_unchanged=True,real_capture_plan_rate_unchanged=True)
    return result
def verify():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    return plan
def predict(c,mode):
    assert mode in ('physical_halfup','continuous_negative','old_away_diagnostic')
    alpha=1.-math.exp(-1./(c['rate']*.020));gain=1.;y=generate(c);events=[]
    for i,(a,z,p) in enumerate(zip(c['bounds'],c['bounds'][1:],c['actual_exposed_core_controls'])):
        v=p['output']
        quantized=qdb(v) if mode=='physical_halfup' else P.quantize(v) if mode=='old_away_diagnostic' else np.float32(v)
        target=P.amplitude(quantized)
        for n in range(a,z):
            gain+=(target-gain)*alpha
            y[n,0]=np.float32(float(y[n,0])*gain);y[n,1]=-y[n,0]
        scaled=np.float32(np.float32(v)*np.float32(10))
        events.append(dict(segment=i,frame=a,nominal_output=c['controls'][i]['output'],actual_output=v,scaled_binary32=float(scaled),ordinal_exact_half=float(scaled)%1.==.5,
            physical_exact_decimal_half=float(v)*10.%1.==.5,model_output=float(quantized),source_target=target,last_gain=gain))
    return y,events
def score(c,y,ref):
    rows=[]
    for label,(a,z) in c['windows'].items():
        for quantity in ('stereo','mid','side'):
            def project(v):
                v=v[a:z].astype(np.float64)
                return v if quantity=='stereo' else .5*(v[:,0]+(1 if quantity=='mid' else -1)*v[:,1])
            yy,rr=project(y),project(ref);e=yy-rr
            en=float(np.sum(rr*rr));err=float(np.sum(e*e));rel=math.sqrt(err/max(en,1e-40));peak=float(np.max(np.abs(e)))
            rows.append(dict(label=label,bounds=[a,z],quantity=quantity,absolute_rms=math.sqrt(err/e.size),relative_rms=rel,peak_error=peak,
                reference_zero_energy=en==0.,relative_rms_defined=en!=0.,strict=rel<=1e-4 and peak<=1e-4,historical_strong_peak1e6=rel<=1e-4 and peak<=1e-6))
    return dict(records=rows,full=rows[0],all_stereo_strict=all(x['strict'] for x in rows if x['quantity']=='stereo'),
        historical_strong_misses=sum(not x['historical_strong_peak1e6'] for x in rows if x['quantity']=='stereo'),
        prediction_peak=float(np.max(np.abs(y))),reference_peak=float(np.max(np.abs(ref))),headroom_pass=max(float(np.max(np.abs(y))),float(np.max(np.abs(ref))))<.9,
        clips={str(t):{name:int(np.count_nonzero(abs(v.astype(float))>=t)) for name,v in [('prediction',y),('reference',ref)]} for t in (.989999,.99)})
def analyze(manifest_path,output):
    verify();assert read(R/'ENGINEERING.json')['all_pass']
    m=read(manifest_path)
    for key in ['root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry']:
        assert m[key] is True,key
    assert m['new_reference_streams']==4 and m['cached_validation_streams']==1
    assert [c['name'] for c in cases()]==[c['name'] for c in m['cases']]
    results=[]
    for c,record in zip(cases(),m['cases']):
        assert sha(record['reference_raw'])==record['reference_raw_sha256']
        assert record['actual_process_controls']==c['actual_exposed_core_controls']
        assert record['input_raw_sha256']==hashlib.sha256(generate(c).tobytes()).hexdigest()
        ref=np.fromfile(record['reference_raw'],np.float32).reshape(-1,2)
        assert ref.shape==(c['frames'],2) and np.isfinite(ref).all()
        models={};events={}
        for mode in ('physical_halfup','continuous_negative','old_away_diagnostic'):
            y,event=predict(c,mode);models[mode]=score(c,y,ref);events[mode]=event;del y
        p=models['physical_halfup'];n=models['continuous_negative']
        results.append(dict(name=c['name'],rate=c['rate'],models=models,events=events,reference_onset=int(np.flatnonzero(np.any(ref!=0.,axis=1))[0]),
            continuous_negative_detected=n['full']['relative_rms']>1e-4 and n['full']['relative_rms']>=10.*p['full']['relative_rms']))
        del ref
    passed=all(r['models']['physical_halfup']['all_stereo_strict'] and r['models']['physical_halfup']['headroom_pass'] and r['reference_onset']==0 and r['continuous_negative_detected'] for r in results)
    result=dict(complete=True,worker='W099',experiment_count=1,verdict='FRESH_COMMON_GATES_SUPPORT_FIXED_HALFUP' if passed else 'REJECT_FRESH_FIXED_HALFUP',
        fresh_common_gates_pass=passed,production_acceptance=False,original_W062_stronger_rejection_unchanged=True,
        acquisition_manifest=str(manifest_path),acquisition_sha256=sha(manifest_path),plan_sha256=sha(R/'PLAN-FREEZE.json'),cases=results,
        coverage=dict(fresh_streams=4,rates=list(RATES),segments_per_stream=12,primary_stereo_windows=100,all_model_projection_records=900,worker_vendor_loads=0,saved_candidate_audio=0),
        limits=['NeutralManualThreshold0/pureSIDE only; no active dynamics/AutoGain/Mix/limiter identity.','Common1e-4 peak gate is prospectively distinct from original W0621e-6; all stronger misses retained.','Exact internal target and recurrence precision remain unresolved; no fitted gain/delay/alignment.','Currentmain65nodeQuickMatch/native387/ARM/state/listening/device qualification separate.'])
    verify();dump(output,result);print(result['verdict'],flush=True);return result
def freeze():
    assert shutil.disk_usage(R).free>=4*1024**3
    for p in [R/'protocol.py',R/'root_acquire.py',R/'engineering.py']:ast.parse(p.read_text())
    json.dumps(builtin(dict(a=np.float32(0),b=np.bool_(True),c=None)),allow_nan=False)
    cs=cases();old=read(W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json')
    known=read(W/'oracle07-autogain-routing/validation/capture-plan.json')
    payload=dict(reference_component=old['component'],reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',reviewer_plan_sha256='PREFLIGHT',cases=cs)
    preflight=validate(payload,known,load_inputs=False);assert preflight['all_cases_valid']
    dump(R/'CAPTURE-PROPOSAL.json',payload)
    dump(R/'SCHEMA-PREFLIGHT.json',preflight)
    paths=[R/'protocol.py',R/'root_acquire.py',R/'engineering.py',R/'CAPTURE-PROPOSAL.json',R/'SCHEMA-PREFLIGHT.json',
        W/'CHARTER.md',W/'DISPATCH-NOTES.md',W/'W094-physical-output-halfup/experiment.py',W/'W094-physical-output-halfup/libcandidate.dylib',
        W/'W094-physical-output-halfup/candidate.patch',W/'W094-physical-output-halfup/FINAL-PINS.json',W/'W094-physical-output-halfup/REPORT.md',
        W/'W096-output-target-identification/REPORT.md',W/'W096-output-target-identification/FINAL-PINS.json',P.R/'protocol.py',
        M/'parallel20d/06-headroom-gain-oracle/common.py',HOST,M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json',W/'oracle07-autogain-routing/validation/capture-plan.json',Path(old['host']),Path(old['validation_original_reference_f32']),
        M/'parallel20b/01-oracle-release/capture.cpp',M/'parallel20b/01-oracle-release/physical_controls.hpp']
    paths+=sorted((S/'include/focus').glob('*.hpp'))+[S/'tools/core_stream.cpp']
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W099',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        fresh_outputs_seen=False,question='Independent four-rate prospective support test of exact frozen W094 physical Output half-up bins at new signed ties and float-biased nearby values.',
        law='p=f32(clampphysical[-30,24]); z=f32(p*10.f); b=clamp(floor(double(z)+.5),-300,240); Q=f32(.1*double(b)); sourceamplitudetable; gain1reset+double20ms event-sample recurrence. No model change or fallback.',
        data=dict(rates=list(RATES),levels=list(LEVELS),input='Exactf32 alternatingSIDE2^-7 continuously indexed;mid0',frames_per_level='rate/4',windows='full plus eachsegment all and original last50ms'),
        primary='All100 stereo records RR<=1e-4 ANDpeak<=1e-4, all finite/headroom<.9/APIonset0/exactactualreadbacks/component/inputpins. Each fullcontinuousRR>1e-4 AND>=10x primaryRR. No waiver by mean.',
        diagnostics='Originalpeak1e-6 gate retained in everyrecord and counted, not a new acceptance gate. OriginalW06217/94 rejection and W09411/94 strongmisses unchanged. MID/SIDE and oldtiesaway fixed diagnostic retained.',
        engineering='Four fullstreams currentW094core against independent sourceamplitudetable recurrence, raw128 exact;1/37/512 partitions1024/reset/onset0;independent bipolarinverse12targets and schemaallchecks; no vendorcalls.',
        rate_extension='Existing host passes arbitrarydouble rate to plugin prepare; original schema otherchecks reused unchanged with explicit44100/192000 admission; realcapturepayload nevermodified.',
        root_only=True,new_reference_stream_budget=4,cached_validation_budget=1,no_retries=True,no_postoutcome_retune=True,no_production_changes=True,
        pins={str(p):sha(p) for p in sorted(set(paths))}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--freeze',action='store_true');p.add_argument('--manifest',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.freeze:freeze()
    else:analyze(a.manifest,a.output)
