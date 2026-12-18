"""W050: scalar-free Auto/Manual stereo invariant. No vendor loads.

Reads original cached W038 captures pairwise, generates scratch inputs, and
retains scalar reports only. This necessary-relation diagnostic never changes
or rescues W038's original inconclusive result.
"""
from pathlib import Path
import argparse, ast, ctypes, datetime, hashlib, importlib.util, json, math
import shutil, subprocess, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
ORIGINAL = W/'W038-autogain-scalar-mechanism'
ORACLE = W/'oracle07-autogain-routing'
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v, indent=2, allow_nan=False)+'\n')

def module(p, name):
    s=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m

E = module(ORIGINAL/'experiment.py', '_w050_original_equations')

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    for p in [Path(__file__),R/'probe.cpp']:
        if p.suffix == '.py': ast.parse(p.read_text())
    payload=read(ORACLE/'reference/capture-plan.json')
    host=read(ORACLE/'reference/HOST-REPORT.json')
    assert len(payload['cases'])==len(host['cases'])==8
    pins={}
    for p in [Path(__file__).resolve(), R/'probe.cpp', W/'CHARTER.md',
              W/'BASELINE.json', W/'libcurrent-main.dylib',
              ORIGINAL/'experiment.py', ORIGINAL/'PLAN-FREEZE.json',
              ORIGINAL/'REFERENCE-RESULT.json', ORIGINAL/'REFERENCE-REPORT.md',
              ORACLE/'ROOT-ATTESTATION.json', ORACLE/'ACQUISITION-RESULT.json',
              ORACLE/'reference/capture-plan.json', ORACLE/'reference/HOST-REPORT.json',
              HOST, M/'parallel20d/independent-denormal-review/scoped_core.py',
              M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']:
        pins[str(p)]=sha(p)
    pins.update(read(W/'BASELINE.json')['source_pins'])
    for c,h in zip(payload['cases'],host['cases']):
        assert c['name']==h['name']
        for key in ['input','input_f32']: pins[c[key]]=sha(c[key])
        p=ORACLE/'reference'/h['output'];pins[str(p)]=sha(p)
    plan=dict(complete=True, worker='W050', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        before_new_scientific_outputs=True, baseline_commit=read(W/'BASELINE.json')['main_commit'],
        novelty='A scalar-free stereo determinant necessary relation, rather than repeating W038 known-law forward prediction or fitting a replacement gain. Exact core target/table and input-control precision are independently audited.',
        hypothesis='At matched non-AG controls and unclipped output, common final WET scalar implies det(yM-d*x,yA-d*x)=0, d=1-blend. Any scalar gain law or scalar smoothing trajectory cancels, even when W038 neutral law is inaccurate.',
        equations=dict(u='yManual-(1-b)*x',v='yAuto-(1-b)*x',
            determinant='uL*vR-uR*vL; no audio division, fitted gain, regression, lag or phase',
            dry_sensitivity='B=xL*(yManual_R-yAuto_R)+xR*(yAuto_L-yManual_L); determinant is affine in dry coefficient, with derivative B',
            normalized_diagnostic='det/(hypot(uL,uR)*hypot(vL,vR)), only where denominator>0; zeros and undefined counts retained',
            blend='Original unity reset and before-audio b+=(Mix*.01-b)*(1-exp(-1/(fs*.020))); actual public inverse Mix, no fitting',
            float_output_budget='16*u32*(abs(y)+abs(d*x)) per channel; exact determinant product error propagated by triangle inequality',
            float_blend_budget='Independent binary32 subtract/multiply/add implementation class: alphaF=float(alpha), targetF=float(target). q=max(1-alpha,1-alphaF). A=4*u32*max(1,abs(target))+abs(alphaF-alpha)*abs(1-target)+alphaF*abs(targetF-target). delta_b(n)=A*(1-q**(n+1))/(1-q). This deliberately permits binary32 state stagnation, beyond actual double core state.',
            total_budget='product-rounding bound + abs(B)*delta_b(n) + 32*u64*(abs(uL*vR)+abs(uR*vL)+1e-30)'),
        prior_W038_result='INCONCLUSIVE_GUARD_FAILURE remains immutable; no original gate is relaxed or rerun under another name',
        tests=dict(target='Compiled actual amplitudeFromDb private access plus independent Python exact float32 formula, 2 knees x2 AG x15 Threshold x11 Output, including actual cached control targets. Exact float32 bits required; first actual process target inferred from public audio gain state within 4e-12.',
            blend_bound='Six rates8000,44100,48000,88200,96000,192000 x targets0,.01,.37,.63,.99,1; 4seconds original recurrence; every float32-state difference must fit predeclared derived bound.',
            mock='Shared wet with strongly arbitrary gain must pass; active-only channel/profile perturbation must fail at both rates; fixed dry coefficient error1e-5 must fit binary32 blend budget after2sec. No new model picked after outputs.',
            core='Eight original W038 programs at exact public inverse controls, raw128, zero reported API latency, no retained output arrays. Exact-table forward must pass original RR<=1e-4/peak<=1e-4; determinant robust budget must have zero excess frames.',
            reference='Same four original cached W038 pairs, all original9windows retained. Headroom peaks<.9 required for clean interpretation. For each knee, robust rejection requires BOTH rates active_all RMS(|D|-budget positive)>1e-7 AND >=1% active_all frames exceed budget. Otherwise unresolved/not-rejected, no forced verdict.',
            prefix='Report original full prefix and fixed final0.5second prefix separately. Decompose nominal-real exponential target, actual-controls real target, exact-float-table target; report all without selecting a replacement predictor.'),
        coverage='Four pairs x9 original windows, one invariant record perwindow. Stereo forward original full/win/quantity metrics also retained. Whole waveforms and all clips remain; no validity-mask acceptance.',
        reference_data='Already-seen cached W038, not new acceptance. No new capture is necessary for this algebraic experiment.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, audio_files_saved=0),
        limits=['Necessary common wet-scalar relation under stated dry coefficient class; cannot identify unique internal vendor architecture.',
                'Scalar-law error is canceled by determinant, so passing determinant does not show correct gain law.',
                'No candidate sonic correction, full248, fresh/native/ARM/UI/MPC/CPU/listening acceptance.'], pins=pins)
    dump(R/'PLAN-FREEZE.json',plan)

def verify():
    p=read(R/'PLAN-FREEZE.json')
    for f,h in p['pins'].items(): assert sha(f)==h,f
    return p

def builds():
    verify()
    argv=['clang++','-std=c++17','-O3','-isysroot','SDKROOT',
          '-isystem','SDKROOT/usr/include/c++/v1',
          '-I'+str(SOURCE/'include'),'-dynamiclib',str(R/'probe.cpp'),'-o',str(R/'libprobe.dylib')]
    p=subprocess.run(argv,capture_output=True,text=True)
    dump(R/'BUILD.json',dict(argv=argv,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr))
    assert p.returncode==0,p.stderr

def target_real(p):
    makeup=max(0.,(-p['threshold']-(14.4 if p['knee']=='Hard ' else 2.4))/(3.05 if p['knee']=='Hard ' else 4.14)) if p['auto_gain']=='Auto ' else 0.
    return 10.**((p['output']+makeup)/20.)

def target_test():
    verify();l=ctypes.CDLL(str(R/'libprobe.dylib'))
    for n in ['w050_target','w050_process_target']:
        f=getattr(l,n);f.argtypes=[ctypes.c_float,ctypes.c_int,ctypes.c_float,ctypes.c_int]
        f.restype=ctypes.c_float if n=='w050_target' else ctypes.c_double
    thresholds=[-48.,-42.,-36.,-30.,-24.,-18.,-14.4,-14.35,-12.,-6.,-2.4,-2.35,-1.6,-.05,0.]
    outputs=[-30.,-29.9975,-18.,-12.,-6.,-.0025,0.,.0025,6.,18.,24.]
    rows=[];worst=0.;bad=[]
    for knee in ['Hard ','Soft ']:
        for ag in ['Manual ','Auto ']:
            for th in thresholds:
                for out in outputs:
                    p=dict(threshold=th,auto_gain=ag,output=out,knee=knee)
                    py=E.target(p);cpp=float(l.w050_target(th,ag=='Auto ',out,knee=='Soft '))
                    actual=float(l.w050_process_target(th,ag=='Auto ',out,knee=='Soft '))
                    exact=np.float32(py).view(np.uint32).item()==np.float32(cpp).view(np.uint32).item()
                    err=abs(actual-cpp);worst=max(worst,err)
                    row=dict(controls=p,python=py,actual_table=cpp,actual_process_target=actual,
                             exact_float32_bits=exact,process_error=err)
                    rows.append(row)
                    if not exact or err>4e-12:bad.append(row)
    result=dict(complete=True,rows=rows,checks=len(rows),max_process_target_error=worst,
                failures=bad,all_pass=not bad)
    dump(R/'TARGET-TEST.json',result);assert not bad

def blend(c):
    _,b=E.states(c,c['actual_exposed_core_controls'])
    return b

def blend_budget(rate,target,n):
    u=np.finfo(np.float32).eps*.5
    a=1-math.exp(-1/(rate*.020));af=float(np.float32(a));tf=float(np.float32(target))
    q=max(1-a,1-af)
    A=4*u*max(1.,abs(target))+abs(af-a)*abs(1-target)+af*abs(tf-target)
    return A*(-np.expm1((np.arange(n,dtype=float)+1)*math.log(q)))/(1-q)

def blend_test():
    rows=[]
    for rate in [8000,44100,48000,88200,96000,192000]:
        for target in [0.,.01,.37,.63,.99,1.]:
            a=1-math.exp(-1/(rate*.020));af=np.float32(a);tf=np.float32(target)
            real=1.;f=np.float32(1.);worst=0.;maxratio=0.;bad=0
            budget=blend_budget(rate,target,4*rate)
            for n in range(4*rate):
                real+=(target-real)*a
                f=np.float32(f+np.float32(np.float32(tf-f)*af))
                err=abs(float(f)-real);worst=max(worst,err)
                maxratio=max(maxratio,err/max(budget[n],1e-300))
                bad+=err>budget[n]
            rows.append(dict(rate=rate,target=target,frames=4*rate,max_error=worst,
                             final_bound=float(budget[-1]),max_fraction_of_bound=maxratio,failures=bad))
    result=dict(complete=True,rows=rows,all_pass=all(r['failures']==0 for r in rows))
    dump(R/'BLEND-TEST.json',result);assert result['all_pass']

def invariant(ym,ya,x,c):
    bm=blend(c);dry=(1-bm[:,None])*x.astype(float)
    u=ym.astype(float)-dry;v=ya.astype(float)-dry
    D=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    B=x[:,0].astype(float)*(ym[:,1].astype(float)-ya[:,1].astype(float))+x[:,1].astype(float)*(ya[:,0].astype(float)-ym[:,0].astype(float))
    uf=np.finfo(np.float32).eps*.5;ud=np.finfo(float).eps*.5
    em=16*uf*(np.abs(ym.astype(float))+np.abs(dry))
    ea=16*uf*(np.abs(ya.astype(float))+np.abs(dry))
    arithmetic=(abs(u[:,0])*ea[:,1]+abs(v[:,1])*em[:,0]+em[:,0]*ea[:,1]+
                abs(u[:,1])*ea[:,0]+abs(v[:,0])*em[:,1]+em[:,1]*ea[:,0])
    db=blend_budget(c['rate'],float(np.float32(c['actual_exposed_core_controls'][0]['mix']))*.01,len(x))
    budget=arithmetic+abs(B)*db+32*ud*(abs(u[:,0]*v[:,1])+abs(u[:,1]*v[:,0])+1e-30)
    denominator=np.hypot(u[:,0],u[:,1])*np.hypot(v[:,0],v[:,1])
    sine=np.divide(D,denominator,out=np.zeros_like(D),where=denominator>0)
    records=[]
    for label,(a,z) in c['windows'].items():
        d=D[a:z];b=budget[a:z];excess=np.maximum(abs(d)-b,0.)
        records.append(dict(label=label,bounds=[a,z],frames=z-a,
            determinant_rms=float(np.sqrt(np.mean(d*d))),determinant_peak=float(np.max(abs(d))),
            maximum_rounding_budget=float(np.max(b)),rms_positive_excess=float(np.sqrt(np.mean(excess*excess))),
            excess_frames=int(np.count_nonzero(excess>0)),excess_fraction=float(np.mean(excess>0)),
            normalized_sine_rms=float(np.sqrt(np.mean(sine[a:z]**2))),normalized_sine_peak=float(np.max(abs(sine[a:z]))),
            zero_denominator_frames=int(np.count_nonzero(denominator[a:z]==0)),
            robust_rejection=bool(float(np.sqrt(np.mean(excess*excess)))>1e-7 and np.mean(excess>0)>=.01)))
    return dict(records=records,headroom_pass=max(float(np.max(abs(ym))),float(np.max(abs(ya))))<.9,
                all_exact_budget_pass=all(r['excess_frames']==0 for r in records),
                all_finite=bool(np.isfinite(D).all()),full_frames=len(x))

def mock_test():
    rows=[]
    for rate in [48000,96000]:
        c=next(c for c in read(ORACLE/'reference/capture-plan.json')['cases'] if c['rate']==rate and 'hard-manual' in c['name'])
        x=E.generate(c);wet=E.toy_wet(x,rate)
        b=blend(c);d=(1-b[:,None])*x
        n=np.arange(len(x),dtype=float)
        gm=.2+.03*np.sin(2*math.pi*3*n/rate)
        ga=.5+.07*np.cos(2*math.pi*7*n/rate)
        ym=(d+b[:,None]*gm[:,None]*wet).astype(np.float32)
        ya=(d+b[:,None]*ga[:,None]*wet).astype(np.float32)
        shared=invariant(ym,ya,x,c)
        altered=wet.copy();altered[2*rate:,0]*=1.25
        bad=(d+b[:,None]*ga[:,None]*altered).astype(np.float32)
        noncommon=invariant(ym,bad,x,c)
        shifted=(d+1e-5*x+b[:,None]*ga[:,None]*wet).astype(np.float32)
        dry_error=invariant(ym,shifted,x,c)
        a=next(r for r in noncommon['records'] if r['label']=='active_all')
        q=next(r for r in dry_error['records'] if r['label']=='active_all')
        assert shared['all_exact_budget_pass'] and a['robust_rejection']
        assert q['excess_frames']==0
        rows.append(dict(rate=rate,scalar_arbitrary_gain=shared,active_channel_profile=noncommon,
                         dry_error_1e_minus5=dry_error))
    dump(R/'MOCK-TEST.json',dict(complete=True,all_pass=True,rows=rows))

def state_variant(c, target_kind):
    p=c['controls'][0] if target_kind=='nominal_real' else c['actual_exposed_core_controls'][0]
    gt=E.target(p) if target_kind=='actual_float_table' else target_real(p)
    a=1-math.exp(-1/(c['rate']*.020));g=1.;b=1.;bt=float(np.float32(p['mix']))*.01
    gs=np.empty(c['frames']);bs=np.empty(c['frames'])
    for n in range(c['frames']):
        g+=(gt-g)*a;b+=(bt-b)*a;gs[n]=g;bs[n]=b
    return gs,bs

def prefix_decomposition(ym,ya,x,cm,ca):
    out={};rate=cm['rate']
    for kind in ['nominal_real','actual_real','actual_float_table']:
        gm,b=state_variant(cm,kind);ga,ba=state_variant(ca,kind)
        assert np.array_equal(b,ba)
        dry=(1-b[:,None])*x
        prediction=(dry+(ga/gm)[:,None]*(ym.astype(float)-dry)).astype(np.float32)
        out[kind]={label:E.metric(prediction[a:z],ya[a:z]) for label,(a,z) in
                   {'original_prefix':[0,2*rate],'last_half_second_prefix':[3*rate//2,2*rate]}.items()}
    return out

def core_test():
    verify()
    H=module(HOST,'_w050_host')
    S=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w050_scope')
    Core=S.make_scoped_core(H.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    payload=read(ORACLE/'reference/capture-plan.json');by={c['name']:c for c in payload['cases']}
    rows={}
    for pair in read(ORIGINAL/'CAPTURE-PROPOSAL.json')['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']];x=E.generate(cm);outputs=[];calls=[]
        for c in [cm,ca]:
            parts=[]
            with Core(W/'libcurrent-main.dylib',c['rate']) as core:
                assert core.latency==0
                for at in range(0,len(x),128):parts.append(core.process(x[at:at+128],c['actual_exposed_core_controls'][0]))
                y=np.concatenate(parts);calls.append(core.scope_calls)
            outputs.append(y)
        inv=invariant(outputs[0],outputs[1],x,cm)
        forward=E.pair_score(outputs[0],outputs[1],x,cm,ca,cm['actual_exposed_core_controls'],ca['actual_exposed_core_controls'])
        rows[pair['name']]=dict(invariant=inv,forward=forward,
            output_hashes=[hashlib.sha256(y.tobytes()).hexdigest() for y in outputs],
            API_latency=0,scope_calls=calls)
        assert inv['all_exact_budget_pass'] and forward['all_records_strict']
        del x,outputs,parts
    dump(R/'CORE-TEST.json',dict(complete=True,pairs=rows,all_pass=True,cases=8,
                                candidate_audio_arrays_saved=0,reference_calls=0))

def references():
    verify();payload=read(ORACLE/'reference/capture-plan.json');host=read(ORACLE/'reference/HOST-REPORT.json')
    by={c['name']:c for c in payload['cases']};hb={h['name']:h for h in host['cases']};rows={}
    for pair in read(ORIGINAL/'CAPTURE-PROPOSAL.json')['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']];x=E.generate(cm)
        ys=[np.fromfile(ORACLE/'reference'/hb[c['name']]['output'],np.float32).reshape(-1,2) for c in [cm,ca]]
        assert all(y.shape==x.shape and np.isfinite(y).all() for y in ys)
        inv=invariant(ys[0],ys[1],x,cm)
        rows[pair['name']]=dict(invariant=inv,prefix_precision=prefix_decomposition(ys[0],ys[1],x,cm,ca),
            exact_target_manual=E.target(cm['actual_exposed_core_controls'][0]),
            exact_target_auto=E.target(ca['actual_exposed_core_controls'][0]),
            original_W038_forward=E.pair_score(ys[0],ys[1],x,cm,ca,cm['actual_exposed_core_controls'],ca['actual_exposed_core_controls']),
            reference_hashes=[sha(ORACLE/'reference'/hb[c['name']]['output']) for c in [cm,ca]])
        del x,ys
    rejection={}
    for knee in ['hard','soft']:
        records=[next(r for r in rows[f'{knee}-r{rate:06d}']['invariant']['records'] if r['label']=='active_all') for rate in [48000,96000]]
        rejection[knee]=all(r['robust_rejection'] for r in records)
    guards=all(v['invariant']['headroom_pass'] for v in rows.values())
    result=dict(complete=True,pairs=rows,two_rate_rejections=rejection,headroom_guards=guards,
        verdict='REJECT_COMMON_WET_SCALAR_RELATION_WITHIN_REGISTERED_DRY_NUMERICS_CLASS' if guards and any(rejection.values()) else
                'NOT_REJECTED_OR_UNRESOLVED_COMMON_WET_SCALAR_RELATION',
        original_W038_verdict_retained=read(ORIGINAL/'REFERENCE-RESULT.json')['decision']['status'],
        all_original_windows_retained=True,records=sum(len(v['invariant']['records']) for v in rows.values()),
        reference_calls=0,new_reference_data=False,worker='W050',experiment_count=1,
        candidate_patch=False,development_eligible=False,production_acceptance=False,
        stored_audio_arrays=0,source_changes=0,architecture_identified=False)
    dump(R/'REFERENCE-DISCRIMINATOR.json',result)

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['freeze','build','target','blend','mock','core','reference']);a=p.parse_args()
    ast.parse(Path(__file__).read_text())
    {'freeze':freeze,'build':builds,'target':target_test,'blend':blend_test,'mock':mock_test,'core':core_test,'reference':references}[a.command]()

if __name__=='__main__':main()
