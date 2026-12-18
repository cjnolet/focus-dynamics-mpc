"""W093 fixed min-origin physical Output-bin hypothesis. No vendor loads/audio saves."""
from pathlib import Path
import argparse, ast, ctypes, datetime, difflib, hashlib, importlib.util, json, math
import shutil, subprocess, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
W=R.parent
M=W.parent
S=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST=Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(p,name):
    s=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
P=module(W/'W062-output-quantization-holdout/protocol.py','_w093_previous')
T=module(W/'W059-output-quantization/experiment.py','_w093_cached')
MODES=('min_origin_bins','old_away_negative','continuous_diagnostic')
def builtin(v):
    if isinstance(v,dict):return {str(k):builtin(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [builtin(x) for x in v]
    if isinstance(v,np.generic):return v.item()
    return v
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(builtin(v),indent=2,allow_nan=False)+'\n')
def guard():assert shutil.disk_usage(R).free>=4*1024**3

def qdb(v):
    f=np.float32
    v=f(v)
    if not np.isfinite(v):v=f(0)
    v=f(min(24.,max(-30.,float(v))))
    z=f(f(v+f(30))*f(10))
    b=min(540,max(0,math.floor(float(z)+.5)))
    return f(-30.+.1*b)

def target(p,mode):
    output=np.float32(min(24.,max(-30.,float(np.float32(p['output'])))))
    if mode=='min_origin_bins':output=qdb(output)
    elif mode=='old_away_negative':output=P.quantize(output)
    else:assert mode=='continuous_diagnostic'
    return P.amplitude(np.float32(output+T.P.makeup_db(p)))

def states(c,mode,budget=False):
    a=1.-math.exp(-1./(c['rate']*.020));g=b=1.
    gs,bs=np.empty(c['frames']),np.empty(c['frames'])
    # A-priori diagnostic forward bound for a possible binary32 recurrence:
    # table has .005dB bins, IEEE32 endpoint rounding/interpolation; binary32
    # alpha <=u relative. Each update 3 operations bounded by3u*M. Stable
    # one-pole propagates inherited target/state error causally, no fitting.
    u=2.**-24;rel_table=8*u+(math.log(10.)*.005/20.)**2/8.
    bound=0.;bud=np.empty(c['frames']) if budget else None
    for start,stop,p in zip(c['bounds'],c['bounds'][1:],c['actual_exposed_core_controls']):
        t=target(p,mode);bt=float(np.float32(p['mix']))*.01
        for n in range(start,stop):
            old=g;g+=(t-g)*a;b+=(bt-b)*a;gs[n],bs[n]=g,b
            if budget:
                bound=(1-a)*bound+a*abs(t)*rel_table+u*a*abs(t-old)+3*u*max(abs(t),abs(old))
                bud[n]=bound
    return (gs,bs,bud) if budget else (gs,bs)

def predict(c,mode):
    g,unused,bound=states(c,mode,True)
    x=P.generate(c)
    y=(x.astype(np.float64)*g[:,None]).astype(np.float32)
    # Both source/rounding errors plus final binary32 sample rounding.
    diagnostic=np.abs(x.astype(float))*bound[:,None]+2.**-24*np.abs(y.astype(float))
    return y,diagnostic

def metric(y,ref,budget=None):
    y,ref=np.asarray(y,np.float64),np.asarray(ref,np.float64)
    e=y-ref;en=float(np.sum(ref*ref));ss=float(np.sum(e*e))
    rr=math.sqrt(ss/max(en,1e-40));peak=float(np.max(np.abs(e)))
    r=dict(absolute_rms=math.sqrt(ss/e.size),relative_rms=rr,peak_error=peak,
        reference_zero_energy=en==0.,relative_rms_defined=en!=0.,
        strict=rr<=1e-4 and peak<=1e-4,historical_strong_peak1e6=rr<=1e-4 and peak<=1e-6)
    if budget is not None:
        ex=np.maximum(np.abs(e)-budget,0.)
        r['roundoff_diagnostic']=dict(budget_peak=float(np.max(budget)),max_excess=float(np.max(ex)),samples_exceeding=int(np.count_nonzero(ex)),not_an_acceptance_gate=True)
    return r

def score(c,y,ref,budget=None):
    rows=[]
    for label,(a,z) in c['windows'].items():
        for quantity in ('stereo','mid','side'):
            def project(v):
                v=v[a:z].astype(np.float64)
                return v if quantity=='stereo' else .5*(v[:,0]+(1 if quantity=='mid' else -1)*v[:,1])
            bb=None if budget is None else (budget[a:z] if quantity=='stereo' else .5*(budget[a:z,0]+budget[a:z,1]))
            rows.append(dict(label=label,bounds=[a,z],quantity=quantity,**metric(project(y),project(ref),bb)))
    return dict(records=rows,full=rows[0],all_stereo_strict=all(z['strict'] for z in rows if z['quantity']=='stereo'),
        all_quantities_strict=all(z['strict'] for z in rows),prediction_peak=float(np.max(np.abs(y))),reference_peak=float(np.max(np.abs(ref))),
        headroom_pass=max(float(np.max(np.abs(y))),float(np.max(np.abs(ref))))<.9,
        clipping={str(t):{name:int(np.count_nonzero(abs(v.astype(float))>=t)) for name,v in [('prediction',y),('reference',ref)]} for t in (.989999,.99)})

def pair_score(cm,ca,ym,ya,x,mode):
    gm,b=states(cm,mode);ga,ba=states(ca,mode)
    assert np.array_equal(b,ba)
    dry=(1.-b[:,None])*x.astype(float)
    raw=dry+(ga/gm)[:,None]*(ym.astype(float)-dry)
    y=np.clip(raw,-.99,.99).astype(np.float32)
    # Existing W055 error-budget form is retained as a separate output roundoff
    # diagnostic, not a primary test. No audio-derived gain is introduced.
    u32,u64=2.**-24,2.**-53
    budget=16*u32*(np.abs(ya.astype(float))+np.abs(raw))+128*u64*np.maximum(np.abs(raw),1e-30)
    scored=score(cm,y,ya,budget)
    prefix=next(z for z in scored['records'] if z['label']=='side_prefix' and z['quantity']=='stereo')
    a,z=3*cm['rate']//2,2*cm['rate']
    return scored|dict(prefix=prefix,settled_prefix=dict(bounds=[a,z],**metric(y[a:z],ya[a:z],budget[a:z])),
        prefix_guard_pass=prefix['strict'],targets={k:dict(actual_output=p['output'],min_origin_output=float(qdb(p['output'])),old_away_output=float(P.quantize(p['output'])),makeup_db=float(T.P.makeup_db(p)),target=target(p,mode)) for k,p in [('manual',cm['actual_exposed_core_controls'][0]),('auto',ca['actual_exposed_core_controls'][0])]},
        no_audio_derived_gain=True)

def verify():
    p=read(R/'PLAN-FREEZE.json')
    for path,d in p['pins'].items():assert sha(path)==d,path
    return p

def freeze():
    guard();ast.parse(Path(__file__).read_text());json.dumps(builtin(dict(x=np.bool_(True),y=np.float32(0),z=None)),allow_nan=False)
    assert read(R/'METADATA-AUDIT.json')['audio_arrays_read']==0
    candidate=R/'candidate/include/focus';candidate.mkdir(parents=True)
    for p in sorted((S/'include/focus').glob('*.hpp')):shutil.copyfile(p,candidate/p.name)
    header=S/'include/focus/dynamics.hpp';old=header.read_text()
    needle='        p.output=std::clamp(finite(p.output,0.f),-30.f,24.f);'
    replacement=needle+'\n        const float outputOrdinal=(p.output+30.f)*10.f;\n        const int outputBin=std::clamp(int(std::floor(double(outputOrdinal)+.5)),0,540);\n        p.output=float(-30.+.1*double(outputBin));'
    assert old.count(needle)==1
    new=old.replace(needle,replacement);(candidate/'dynamics.hpp').write_text(new)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    # Export the exact same arithmetic separately for explicit IEEE bit checks.
    probe='''#include <algorithm>\n#include <cmath>\nextern "C" float w093_q(float p) {\n p=std::clamp(std::isfinite(p)?p:0.f,-30.f,24.f);\n const float z=(p+30.f)*10.f;\n const int b=std::clamp(int(std::floor(double(z)+.5)),0,540);\n return float(-30.+.1*double(b));\n}\n'''
    (R/'probe.cpp').write_text(probe)
    common=['clang++','-std=c++17','-O3','-ffp-contract=off','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-dynamiclib']
    builds=[]
    for src,dest,inc in [(S/'tools/core_stream.cpp',R/'libcandidate.dylib',['-I'+str(R/'candidate/include')]),(R/'probe.cpp',R/'libprobe.dylib',[])]:
        argv=common+inc+[str(src),'-o',str(dest)]
        p=subprocess.run(argv,capture_output=True,text=True,timeout=120)
        builds.append(dict(argv=argv,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr));assert p.returncode==0
    dump(R/'BUILD.json',dict(complete=True,builds=builds))
    paths=[Path(__file__).resolve(),R/'METADATA-AUDIT.json',R/'SETUP-CORRECTION.json',R/'LAW-CORRECTION-BEFORE-FREEZE.json',R/'probe.cpp',R/'candidate.patch',R/'libcandidate.dylib',R/'libprobe.dylib',R/'BUILD.json',W/'CHARTER.md',W/'DISPATCH-NOTES.md',HOST,M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']
    paths+=sorted((S/'include/focus').glob('*.hpp'))+[S/'tools/core_stream.cpp',S/'plugin/processor.cpp',S/'mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp']+sorted(candidate.glob('*.hpp'))
    paths += [W/x for x in ['W059-output-quantization/experiment.py','W059-output-quantization/HOLDOUT-PROPOSAL.json','W059-output-quantization/RESULT.json','W059-output-quantization/REPORT.md','W062-output-quantization-holdout/protocol.py','W062-output-quantization-holdout/RESULT.json','W062-output-quantization-holdout/SUMMARY.json','W062-output-quantization-holdout/REPORT.md','W055-autogain-fullwet-equal-target/protocol.py','W055-autogain-fullwet-equal-target/RESULT.json','W055-autogain-fullwet-equal-target/REPORT.md','W038-autogain-scalar-mechanism/experiment.py','oracle09-output-quantization-holdout/ACQUISITION-RESULT.json','oracle08-fullwet-equal-target-attempt2/ACQUISITION-RESULT.json']]
    paths.append(M/'parallel20d/06-headroom-gain-oracle/common.py')
    for name in ['oracle09-output-quantization-holdout','oracle08-fullwet-equal-target-attempt2']:
        for rec in read(W/name/'ACQUISITION-RESULT.json')['cases']:
            paths.append(Path(rec['reference_raw']))
            assert sha(rec['reference_raw'])==rec['reference_raw_sha256']
    paths += [Path(p) for p in read(R/'METADATA-AUDIT.json')['pins']]
    cs=P.cases();pcs,pairs=T.P.cases()
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W093',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        scientific_audio_read_or_scored_before_freeze=False,experiment_count=1,hypothesis='One min-anchored physical ordinal Output snap, positive(value-min)/step, after actual public inverse and before makeup; no public-normalization claim.',
        law='p=f32(finite fallback0/clamp[-30,24]); s=f32(p+30.f); z=f32(s*10.f); b=clamp(floor(double(z)+.5),0,540); Q=f32(-30.+.1*double(b)). -ffp-contract=off. No signed exception/tolerance/normalized54.',
        ordering='Q only manual Output knob, in both AG modes, before existing float32 makeup addition. Source amplitude table/double unity-reset20ms smoother unchanged.',
        models=list(MODES),no_sweep_or_fallback=True,
        cached_order=dict(W062=[c['name'] for c in cs],W055=[p['name'] for p in pairs]),
        primary='Known-data discovery support requires all94 original W062 stereo windows RR<=1e-4 ANDpeak<=1e-4; finite/headroom<.9/onset0 plus actual candidate predictor engineering. All4 W055 neutral prefixes ordinary strict and>=90percentRR improvement vs continuous; W055 active/full residuals descriptive retained. No macroaverage waiver.',
        negative_control='Old ties-away and continuous fixed. Reproduce old W062 scores exactly and retain old17failed94,1e-6strongpeak and10xfailure; no rescinded historical verdict. Old-away new ordinary metrics descriptive only.',
        roundoff_diagnostic='A-priori u32=2^-24; relative table allowance8u+(ln(10)*.005/20)^2/8. State bound B[n]=(1-alpha)Bprev+alpha*abs(target)*tableAllowance+u*alpha*abs(target-oldGain)+3u*max(abs(target),abs(oldGain)); sample bound abs(input)*B+u*abs(prediction). Conservative possible32bit implementation forward bound, not gate or proof of vendor precision. W055 ratio/product diagnostic16u32*(abs(auto)+abs(raw))+128u64*max(abs(raw),1e-30).',
        engineering='C++quantizer bits vs Python across all541grid+540half+1080immediatefloatneighbors+all46actualevents+specials; candidate vs mathematical prediction fullW062 raw128, blocks1/37/512prefix1024 andreset;finite/API0/onset0. No audio saved.',
        prospective='Only if support prepare tinyROOTONLYnew signedtie/offgrid schema outside oldlevels; noworker vendorloads. FutureDSPpromotion requiresall248 plus propermain65nodebank/processedOutput/QM387native compatibility. Do noteditmain/QM.',
        eligibility='Seen cached class discovery only, not fresh acceptance or production promotion.',pins={str(p):sha(p) for p in sorted(set(paths))}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

def render(c,block,frames=None):
    CH=module(HOST,'_w093_core');SC=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w093_scope')
    Core=SC.make_scoped_core(CH.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    x=P.generate(c);count=c['frames'] if frames is None else frames;y=np.empty((count,2),np.float32)
    with Core(R/'libcandidate.dylib',c['rate']) as core:
        assert core.latency==0
        for a,z,p in zip(c['bounds'],c['bounds'][1:],c['actual_exposed_core_controls']):
            for n in range(a,min(z,count),block):y[n:min(n+block,z,count)]=core.process(x[n:min(n+block,z,count)],p)
        calls=core.scope_calls
    return y,calls

def engineering():
    verify();guard();lib=ctypes.CDLL(str(R/'libprobe.dylib'));lib.w093_q.argtypes=[ctypes.c_float];lib.w093_q.restype=ctypes.c_float
    values=[-30.+.1*i for i in range(541)]+[-29.95+.1*i for i in range(540)]
    for v in [-29.95+.1*i for i in range(540)]:
        values += [np.nextafter(np.float32(v),np.float32(-np.inf)),np.nextafter(np.float32(v),np.float32(np.inf))]
    values += [p['output'] for c in P.cases() for p in c['actual_exposed_core_controls']]+[-100,100,float('nan'),float('inf'),float('-inf')]
    for v in values:assert np.float32(lib.w093_q(v)).view(np.uint32)==qdb(v).view(np.uint32)
    rows=[]
    for c in P.cases():
        pred,budget=predict(c,'min_origin_bins');y,calls=render(c,128)
        error=float(np.max(abs(pred.astype(float)-y.astype(float))))
        assert np.isfinite(y).all() and error<=1e-8
        bits=bool(np.array_equal(pred.view(np.uint32),y.view(np.uint32)))
        partitions=[]
        for block in (1,37,512):
            z,unused=render(c,block,1024);assert np.array_equal(z.view(np.uint32),y[:1024].view(np.uint32));partitions.append(block)
        repeat,unused=render(c,128,1024);assert np.array_equal(repeat.view(np.uint32),y[:1024].view(np.uint32))
        onset=int(np.flatnonzero(np.any(y!=0,axis=1))[0]);assert onset==0
        events=[]
        for i,p in enumerate(c['actual_exposed_core_controls']):
            v=np.float32(p['output']);z=np.float32(np.float32(v+np.float32(30))*np.float32(10));events.append(dict(segment=i,actual_plain=float(v),ordinal=float(z),bin=min(540,max(0,math.floor(float(z)+.5))),output=float(qdb(v)),old_output=float(P.quantize(v))))
        rows.append(dict(name=c['name'],frames=c['frames'],max_predictor_error=error,predictor_bitexact=bits,API_latency=0,input_onset=0,output_onset=onset,scoped_calls=calls,prefix1024_partition_blocks=partitions,fresh_reset_bitexact=True,events=events))
        del pred,budget,y,repeat,z
    verify();dump(R/'ENGINEERING.json',dict(complete=True,all_pass=True,quantizer_bit_cases=len(values),cases=rows,vendor_loads=0,saved_audio=0))
    print('ENGINEERING_PASS',flush=True)

def analyze():
    verify();guard();assert read(R/'ENGINEERING.json')['all_pass']
    result=[];m=read(W/'oracle09-output-quantization-holdout/ACQUISITION-RESULT.json');old=read(W/'W062-output-quantization-holdout/RESULT.json')
    for c,rec,prior in zip(P.cases(),m['cases'],old['cases']):
        assert sha(rec['reference_raw'])==rec['reference_raw_sha256']
        ref=np.fromfile(rec['reference_raw'],np.float32).reshape(-1,2);assert ref.shape==(c['frames'],2) and np.isfinite(ref).all()
        models={}
        for mode in MODES:
            y,budget=predict(c,mode);models[mode]=score(c,y,ref,budget if mode=='min_origin_bins' else None)
            if mode=='old_away_negative':
                oldrows=prior['models']['output_quantized']['records']
                for a,b in zip(models[mode]['records'],oldrows):
                    assert all(a[k]==b[k] for k in ['label','bounds','quantity','absolute_rms','relative_rms','peak_error','reference_zero_energy','relative_rms_defined'])
                    assert a['historical_strong_peak1e6']==b['strict']
            del y,budget
        result.append(dict(name=c['name'],models=models,reference_onset=int(np.flatnonzero(np.any(ref!=0,axis=1))[0]),old_original_scores_exact=True))
        del ref
    pcs,pairs=T.P.cases();by={c['name']:c for c in pcs};wm=read(W/'oracle08-fullwet-equal-target-attempt2/ACQUISITION-RESULT.json');paths={r['name']:r for r in wm['cases']};pairrows={}
    for pair in pairs:
        cm,ca=[by[pair[k]] for k in ('manual','auto')];x=T.E.generate(cm);ys=[]
        for c in (cm,ca):
            rec=paths[c['name']];assert sha(rec['reference_raw'])==rec['reference_raw_sha256'];v=np.fromfile(rec['reference_raw'],np.float32).reshape(-1,2);assert v.shape==x.shape and np.isfinite(v).all();ys.append(v)
        pairrows[pair['name']]={mode:pair_score(cm,ca,*ys,x,mode) for mode in MODES}
        del x,ys,v
    neutral=all(r['models']['min_origin_bins']['all_stereo_strict'] and r['models']['min_origin_bins']['headroom_pass'] and r['reference_onset']==0 for r in result)
    paired=all(z['min_origin_bins']['prefix_guard_pass'] and z['min_origin_bins']['headroom_pass'] and z['min_origin_bins']['prefix']['relative_rms']<=.1*z['continuous_diagnostic']['prefix']['relative_rms'] for z in pairrows.values())
    support=neutral and paired
    verify();dump(R/'RESULT.json',dict(complete=True,worker='W093',experiment_count=1,plan_sha256=sha(R/'PLAN-FREEZE.json'),cases=result,W055_pairs=pairrows,
        decision=dict(status='CACHED_SUPPORT_REQUIRES_FRESH_TEST' if support else 'SCIENTIFIC_REJECTION_ON_SEEN_CACHE',cached_class_support=support,W062_94ordinary_guards=neutral,W055_four_prefix_guards=paired,
            fresh_acceptance=False,production_development_eligible=False,production_acceptance=False,old_W062_rejection_unchanged=True,old_W055_verdict_unchanged=True,no_gain_time_phase_fit=True),
        coverage=dict(cached_W062_streams=2,W062_stereo_windows=94,W062_projection_windows_per_model=282,W055_pairs=4,W055_projection_windows_per_model=sum(len(v['min_origin_bins']['records']) for v in pairrows.values()),models=3,worker_vendor_loads=0,saved_candidate_audio=0,production_or_Git_or_device_edits=0),
        limits=['Known cached class discovery, not independent/fresh acceptance.','W055 active/full scalar disagreements retained; no unique vendor architecture inferred.','No all248/main65-nodebank/processedOutput/QuickMatch/native387/ARM/state/UI/device/listening qualification.','No FIFO,delay,alignment,resampling or reference-derivedgain/time/phase.']))
    print('CACHED_SUPPORT' if support else 'SCIENTIFIC_REJECTION',flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['freeze','engineering','analyze']);args=a.parse_args();globals()[args.action]()
