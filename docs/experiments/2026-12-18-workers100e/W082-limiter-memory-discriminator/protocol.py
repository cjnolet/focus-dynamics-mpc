"""W082 fixed neutral-SIDE terminal-limiter memory discriminator. No vendor loads."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np
R = Path(__file__).resolve().parent
W, M = R.parent, R.parent.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD = W/'oracle07-autogain-routing'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
def module(p, name):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
G = module(M/'parallel20d/06-headroom-gain-oracle/common.py', '_w082_schema')
def native(v):
    if isinstance(v, dict): return {str(k):native(q) for k,q in v.items()}
    if isinstance(v, (tuple,list)): return [native(q) for q in v]
    if isinstance(v, np.generic): return native(v.item())
    return v
def dump(p, v):
    with Path(p).open('x') as f: f.write(json.dumps(native(v), indent=2, allow_nan=False)+'\n')
def controls():
    return dict(bypass=False, threshold=0., auto_gain='Manual ', output=0., speed=10.,
        knee='Hard ', priority=0., tilt=0., mix=100., priority_freq=1000.,
        priority_type='Bell ', priority_on_off='Off ')
def packets(rate):
    return [dict(label='single2', start=rate//4, stop=rate//4+1, amplitude=2.),
        dict(label='packet2_1ms', start=3*rate//4, stop=3*rate//4+rate//1000, amplitude=2.),
        dict(label='packet4_10ms', start=5*rate//4, stop=5*rate//4+rate//100, amplitude=4.)]
def cases():
    out=[]
    for rate in (48000,96000):
        windows = {'full':[0,2*rate], 'precontext':[0,rate//4], 'silent_tail':[19*rate//10,2*rate]}
        for p in packets(rate):
            z=p['stop']
            for label,a,b in [('first_sample',0,1),('after1_to1ms',1,rate//1000),
                ('1to5ms',rate//1000,rate//200),('5to20ms',rate//200,rate//50),
                ('20to100ms',rate//50,rate//10),('100to200ms',rate//10,rate//5),('all200ms',0,rate//5)]:
                windows[p['label']+'__'+label]=[z+a,z+b]
        p=controls(); n=G.normalized(p); actual=G.inverse(n,p)
        for context in ('quiet','overload'):
            out.append(dict(name=f'w082-{context}-r{rate:06d}',rate=rate,frames=2*rate,
                context=context,controls=[p],bounds=[0,2*rate],windows=windows,
                expected_normalized_readbacks=[n],actual_exposed_core_controls=[actual],
                input_generator='W082 protocol.generate(case)',packets=packets(rate)))
    return out
def generate(c):
    n=np.arange(c['frames'],dtype=np.int64)
    s=np.where(n%2==0,1/64,-1/64).astype(np.float32)
    s[19*c['rate']//10:]=0
    if c['context']=='overload':
        for p in c['packets']:
            s[p['start']:p['stop']]=np.where(n[p['start']:p['stop']]%2==0,p['amplitude'],-p['amplitude']).astype(np.float32)
    x=np.column_stack((s,-s))
    assert x.dtype==np.float32 and x.shape==(c['frames'],2) and np.isfinite(x).all()
    assert np.count_nonzero(x[:,0].astype(float)+x[:,1].astype(float))==0
    return x
def metric(y, r):
    y,r=np.asarray(y,np.float64),np.asarray(r,np.float64); e=y-r
    nr=float(np.linalg.norm(r)); ne=float(np.linalg.norm(e))
    return dict(absolute_rms=float(np.sqrt(np.mean(e*e))),relative_rms=ne/max(nr,1e-20),
        peak_error=float(np.max(np.abs(e))),reference_zero_energy=nr==0.,relative_rms_defined=nr>0.,
        strict=ne/max(nr,1e-20)<=1e-4 and float(np.max(np.abs(e)))<=1e-4)
def budget(yq,yo,x):
    return 2e-7+8*np.finfo(np.float32).eps*(np.abs(yq.astype(float))+np.abs(yo.astype(float))+np.abs(x.astype(float)))
def memory_record(yq,yo,x,a,z):
    d=yo[a:z].astype(float)-yq[a:z].astype(float)
    b=budget(yq[a:z],yo[a:z],x[a:z]); excess=np.maximum(np.abs(d)-b,0)
    above=np.any(np.abs(d)>b,axis=1)
    er=float(np.sqrt(np.mean(excess*excess))); peak=float(np.max(np.abs(d)))
    return dict(bounds=[a,z],frames=z-a,**metric(yo[a:z],yq[a:z]),
        above_budget_frames=int(above.sum()),above_budget_fraction=float(np.mean(above)),
        positive_excess_rms=er,maximum_budget=float(np.max(b)),
        robust_memory=er>1e-7 and peak>1e-6 and float(np.mean(above))>=.01)
def onset(x):
    nz=np.flatnonzero(np.max(np.abs(x.astype(float)),axis=1)>1e-8)
    return int(nz[0]) if len(nz) else None
def pair_score(cq,co,xq,xo,yq,yo):
    assert xq.shape==xo.shape==yq.shape==yo.shape
    assert np.isfinite(yq).all() and np.isfinite(yo).all()
    packet_mask=np.zeros(len(xq),bool)
    for p in co['packets']:packet_mask[p['start']:p['stop']]=True
    assert np.array_equal(xq[~packet_mask].view(np.uint32),xo[~packet_mask].view(np.uint32))
    statics={}
    for label,x,y in [('quiet',xq,yq),('overload',xo,yo)]:
        clip=np.clip(x.astype(float),-.99,.99).astype(np.float32)
        statics[label]=dict(records={k:dict(bounds=v,**metric(y[v[0]:v[1]],clip[v[0]:v[1]])) for k,v in cq['windows'].items()},
            input_peak=float(np.max(np.abs(x))),output_peak=float(np.max(np.abs(y))),
            clipped_counts={str(t):int(np.count_nonzero(np.abs(y.astype(float))>=t)) for t in (.989999,.99)},
            MID_peak=float(np.max(np.abs((y[:,0].astype(float)+y[:,1].astype(float))*.5))),
            input_onset=onset(x),output_onset=onset(y))
    mem={k:memory_record(yq,yo,xq,*v) for k,v in cq['windows'].items() if '__' in k}
    prefix=memory_record(yq,yo,xq,*cq['windows']['precontext'])
    return dict(rate=cq['rate'],memory=mem,prefix=prefix,static_transfer=statics,
        complete_waveform_pair_difference=metric(yo,yq),
        future_inputs_uint32_identical=True,all_raw_frames_scored=True,
        robust_memory=any(v['robust_memory'] for v in mem.values()),
        all_memory_within_budget=all(v['above_budget_frames']==0 for v in mem.values()),
        guard_pass=prefix['above_budget_frames']==0 and all(v['input_onset']==v['output_onset']==0 for v in statics.values()))
def verdict(rows):
    if not all(q['guard_pass'] for q in rows.values()): status='UNRESOLVED_GUARD_FAILURE'
    elif all(q['robust_memory'] for q in rows.values()): status='REJECT_MEMORYLESS_NEUTRAL_SIDE_BOTH_RATES'
    elif any(q['robust_memory'] for q in rows.values()): status='RATE_PARTIAL_MEMORY_EVIDENCE'
    elif all(q['all_memory_within_budget'] for q in rows.values()): status='NO_POSTCONTEXT_MEMORY_DETECTED_WITHIN_FIXED_BUDGET'
    else: status='UNRESOLVED_SUBGATE_POSTCONTEXT_DIFFERENCES'
    return dict(status=status,any_hidden_architecture_identified=False,
        exact_hardclip_full_waveform_supported=all(all(v['records']['full']['strict'] for v in q['static_transfer'].values()) for q in rows.values()))
def cached_audit():
    base=read(W/'BASELINE.json'); checked=[]
    target=controls()
    for c in base['cases']:
        ps=c['process_controls']
        if not all(all(p.get(k)==target[k] for k in target if k not in ('speed','priority_freq')) for p in ps):continue
        x=np.load(c['input'],allow_pickle=False)
        midzero=not np.any(x[:,0].astype(float)+x[:,1].astype(float))
        checked.append(dict(name=c['name'],input=c['input'],input_sha256=sha(c['input']),rate=c['rate'],
            exact_MID_zero=midzero,peak=float(np.max(np.abs(x))),overload_channel_samples=int(np.count_nonzero(np.abs(x.astype(float))>.99))))
        del x
    d06=read(M/'parallel20d/06-headroom-gain-oracle/grid/reference/capture-plan.json')
    side=[dict(name=c['name'],controls=c['controls']) for c in d06['cases'] if c['name'].startswith('E029')]
    assert not any(v['exact_MID_zero'] and v['overload_channel_samples'] for v in checked)
    return dict(complete=True,baseline_cases_inspected=len(base['cases']),baseline_exact_neutral_control_candidates=checked,
        D06_E029=side,reference_audio_samples_read=0,existing_paired_context_answer=False,
        conclusion='No baseline248 neutral Hard/Manual/Output0/Mix100/PriorityOff case contains exactMID0 overload. D06 E029 uses Output-30/Mix63 and has no ceiling contact. W001/W023 active/clipped cases confound the isolated terminal-memory question.',
        scope='Scoped baseline248 metadata/input audit plus D06 headroom and W001/W023 reports; not a claim every historical private case was searched.')
def check_host_case(c,h):
    assert h['complete'] and h['component']==read(OLD/'ROOT-ORACLE-FREEZE.json')['component']
    assert len(h['cases'])==1 and len(h['preflight'])==1
    row=h['cases'][0]; pre=h['preflight'][0]
    assert row['name']==pre['name']==c['name'] and row['frames']==c['frames'] and row['rate']==c['rate']
    assert row['reported_latency_samples']==0 and len(row['events'])==1
    e=row['events'][0]
    assert e['frame']==0 and e['reported_latency_before_segment']==e['reported_latency_after_segment']==0
    expected=c['expected_normalized_readbacks'][0]
    for group in (pre['readbacks'][0],e['readbacks']):
        n={}
        for k,v in expected.items():
            assert np.float32(group[k]['normalized_requested'])==np.float32(v)
            assert np.float32(group[k]['normalized_readback'])==np.float32(v)
            n[k]=float(np.float32(group[k]['normalized_readback']))
        assert G.inverse(n,c['controls'][0])==c['actual_exposed_core_controls'][0]
    return c['actual_exposed_core_controls']
def verify():
    f=read(R/'PLAN-FREEZE.json')
    for p,h in f['pins'].items(): assert sha(p)==h,p
    return f
def freeze():
    assert shutil.disk_usage(R).free>=4*1024**3
    for p in R.glob('*.py'):ast.parse(p.read_text())
    json.dumps(native(dict(f=np.float32(0),i=np.int64(1),b=np.bool_(True))),allow_nan=False)
    audit=cached_audit();dump(R/'CACHED-CASE-AUDIT.json',audit)
    cs=cases(); old=read(OLD/'ROOT-ORACLE-FREEZE.json')
    bundle=read(OLD/'reference/capture-plan.json')['reference_bundle']
    for c in cs:
        x=generate(c);c['input_raw_sha256']=hashlib.sha256(x.tobytes()).hexdigest();del x
    proposal=dict(complete=True,reference_component=old['component'],reference_bundle=bundle,cases=cs,
        new_stream_budget=4,cached_validation_budget=1,root_only=True,casewise_transient_inputs=True)
    known=read(OLD/'validation/capture-plan.json')
    schema=G.validate(dict(reference_component=old['component'],reference_bundle=bundle,reviewer_plan_sha256='PREFLIGHT',
        cases=[c|dict(input='CASEWISE/input.npy',input_f32='CASEWISE/input.f32') for c in cs]),known,load_inputs=False)
    assert schema['all_cases_valid'];dump(R/'SCHEMA-PREFLIGHT.json',schema);dump(R/'CAPTURE-PROPOSAL.json',proposal)
    baseline=read(W/'BASELINE.json')
    paths=list(R.glob('*.py'))+[R/'CACHED-CASE-AUDIT.json',R/'SCHEMA-PREFLIGHT.json',R/'CAPTURE-PROPOSAL.json',
        W/'CHARTER.md',W/'DISPATCH-NOTES.md',W/'BASELINE.json',W/'libcurrent-main.dylib',HOST,
        M/'parallel20d/06-headroom-gain-oracle/common.py',M/'parallel20d/06-headroom-gain-oracle/REPORT.md',
        W/'W001-heavy-forensics/REPORT.md',W/'W023-quickmatch-limiting-witness/REPORT.md',
        W/'W066-manual-mix-linearity/root_acquire.py',OLD/'ROOT-ORACLE-FREEZE.json',
        OLD/'validation/capture-plan.json',Path(old['host']),Path(old['validation_original_reference_f32']),
        M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']
    pins={str(p):sha(p) for p in paths}
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p;pins[p]=h
    assert sha(W/'libcurrent-main.dylib')==baseline['library_sha256']
    for p,h in read(W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
        if '/Library/Audio/Plug-Ins/VST3/' in p:assert sha(p)==h,p;pins[p]=h
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W082',experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_outputs_before_freeze=False,
        question='Can neutral exactMID0 SIDE overload alter later identical subceiling probes, rejecting a memoryless terminal law?',
        hypothesis='Each current sample independently hardclips at ±.99. Necessary consequence: paired identical postpacket inputs yield identical outputs within the fixed numerical budget.',
        generator='2s; s[n]=(-1)^n/64, L=s,R=-s; final[1.9,2)s silence. Overloadonly packets: n=rate/4 one sample amplitude2; n=3rate/4 for1ms amplitude2; n=5rate/4 for10ms amplitude4. All values exactdyadic; no oscillator/randomness/normalization/resampling.',
        controls=controls(),order=[c['name'] for c in cs],windows=cs[0]['windows'],
        budget='Perchannel 2e-7 +8*eps32*(abs(yquiet)+abs(yoverload)+abs(xquiet)); independent of observed residuals.',
        memory_gate='Each registered postpacket window: positiveexcessRMS>1e-7 AND rawpeak>1e-6 AND >=1% frames abovebudget. Anywindow perrate; bothrates required for replicated memory rejection. Allwithinbudget => no memorydetected at tested levels/horizon, not universal proof. Intermediate/ratepartial explicit.',
        guards='ExactMID0 input, identical paired precontexts/futures outsidepackets; exact all normalized preflight/event readbacks; finite complete shapes; precontext withinbudget; input/output firstsignal0 and API0. Statictransfer fullwave and allwindows vs exact±.99 separately, ordinary strictRR/peak1e-4; no clippedsample omission.',
        controls_and_state='Freshinstance eachstream; constants fromframe0, raw128 calls, no addedreset/priming/staging/FIFO/delay or fittedgain/time/phase/alignment.',
        engineering='Currentcore4streams plus memoryless hardclippositive and fixed50ms instantattack recoverynegative: direction/fullwave/zeroonset tests; wrongcontrolreadback rejection.',
        new_reference_budget_root=4,cached_validation_budget_root=1,worker_vendor_loads=0,
        limits=['Neutral Hard/MID0/48+96k only; failure implies causal amplitude-history dependence on this input, not uniquely a limiter or vendor architecture.',
            'No candidateDSP/sourcepromotion/full248/native387/ARM/state/UI/device/CPU/listening/sonicidentity claim.',
            'API/firstsignal0 separate from envelope/filter phase and host/hardware roundtrip.'],pins=pins))
    print('W082_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
def analyze(manifest,output):
    verify();assert read(R/'ENGINEERING.json')['all_pass']
    m=read(manifest)
    for k in ('root_serialized_capture','cached_validation_uint32_exact','component_pins_verified','all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry'):assert m[k] is True,k
    assert m['new_reference_streams']==4 and m['cached_validation_streams']==1
    cs=read(R/'CAPTURE-PROPOSAL.json')['cases'];assert [c['name'] for c in cs]==[c['name'] for c in m['cases']]
    rows={}
    for i in (0,2):
        xs=[];ys=[]
        for c,rec in zip(cs[i:i+2],m['cases'][i:i+2]):
            assert rec['input_raw_sha256']==c['input_raw_sha256']
            assert sha(rec['reference_raw'])==rec['reference_raw_sha256']
            capture=read(rec['capture_plan'])['cases'][0]
            for k,v in c.items():assert capture[k]==v,k
            assert rec['actual_process_controls']==check_host_case(c,read(rec['host_report']))
            x=generate(c);assert hashlib.sha256(x.tobytes()).hexdigest()==c['input_raw_sha256']
            y=np.fromfile(rec['reference_raw'],np.float32).reshape(-1,2)
            assert x.shape==y.shape;xs.append(x);ys.append(y)
        rows[str(cs[i]['rate'])]=pair_score(cs[i],cs[i+1],*xs,*ys)
        del xs,ys,x,y
    result=dict(complete=True,worker='W082',experiment_count=1,verdict=verdict(rows),pairs=rows,
        acquisition_manifest=str(Path(manifest).resolve()),acquisition_sha256=sha(manifest),
        new_reference_streams_root=4,cached_validation_streams_root=1,worker_vendor_loads=0,
        candidate_patch=False,development_eligible=False,production_acceptance=False,saved_candidate_audio=0,
        plan_sha256=sha(R/'PLAN-FREEZE.json'),limits=read(R/'PLAN-FREEZE.json')['limits'])
    verify();dump(output,result);print('W082_RESULT',result['verdict']['status'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['freeze','analyze']);p.add_argument('--manifest');p.add_argument('--output')
    a=p.parse_args();freeze() if a.command=='freeze' else analyze(a.manifest,a.output)
