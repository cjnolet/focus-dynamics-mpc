from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ctypes as ct, datetime, hashlib, importlib.util, json, math, os, shutil, statistics, struct, subprocess, traceback
import numpy as np

R=Path(__file__).resolve().parent;B=R.parent
W46=B/'W046-qm-always-bank-history';W52=B/'W052-qm-bound-qualification'
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def module(p,n):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
commands=[]
def command(name,args,env=None):
    assert shutil.disk_usage(R).free>4*1024**3
    args=[str(a) for a in args];start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:
        p=subprocess.run(args,stdout=out,stderr=err,env=env,timeout=1800)
    row=dict(name=name,argv=args,returncode=p.returncode,started_utc=start,ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    dump(R/(name+'-EXIT.json'),row);commands.append(row);assert p.returncode==0,row
    print('COMPLETE',name,flush=True);return (R/(name+'.stdout')).read_text()
def verify(plan):
    for p,h in plan['pins'].items():assert sha(p)==h,p
def strip_loss(v):
    if isinstance(v,dict):return {k:strip_loss(a) for k,a in v.items() if k!='clip_loss'}
    if isinstance(v,list):return [strip_loss(a) for a in v]
    return v
def differences(a,b,path=''):
    if isinstance(a,dict) and isinstance(b,dict):
        if a.keys()!=b.keys():return [path+':keys']
        return [x for k in a for x in differences(a[k],b[k],path+'/'+str(k))]
    if isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b):return [path+':length']
        return [x for i,(v,w) in enumerate(zip(a,b)) for x in differences(v,w,path+'/'+str(i))]
    same=(struct.pack('d',a)==struct.pack('d',b)) if isinstance(a,float) and isinstance(b,float) else a==b
    return [] if same else [path]
def panels():
    prior=module(W46/'run.py','w057_prior');history=prior.history
    plan=read(W46/'PLAN-FREEZE.json');scope,obs,meter=history.connect(plan)
    model=dict(plan['model']);model['library']=str(R/'candidate.dylib')
    rows=[];samples=0;commands_count=0
    for c in plan['cases']['history8']:
        old=read(W46/'endpoints'/(c['id']+'.json'))['candidate']
        for output in [-30,24]:
            s=history.stream(model,c,scope,obs,meter,constant_output=float(output))
            delta=differences(strip_loss(old[str(output)]),strip_loss(s))
            rows.append(dict(case=c['id'],group='endpoint',output=output,exact=not delta,mismatch_paths=delta[:32],output_sha256=s['output_raw_sha256']))
    for group,cases in plan['cases'].items():
        for c in cases:
            assert shutil.disk_usage(R).free>4*1024**3
            audio=None;history.generate=prior.original_generate
            try:
                if group!='history8':
                    if group=='known40':
                        assert sha(c['input'])==c['input_sha256'];audio=np.load(c['input'],mmap_mode='r',allow_pickle=False)
                    else:audio,_=prior.prior.generate(c)
                    history.generate=lambda at,n,rate,seed:audio[at:at+n]
                old=read(W46/'cases'/(c['id']+'.json'))['candidate']
                stream=history.stream(model,c,scope,obs,meter,click=True)
                past=[] if group=='known40' else [history.stream(model,c,scope,obs,meter,constant_output=a['controls_after'][3],stop=a['frame'],parity=True) for a in stream['clicks']]
                delta=differences(strip_loss(old),strip_loss(dict(stream=stream,past=past)))
                samples+=sum(s['meter']['channel_samples'] for s in [stream]+past)
                commands_count+=len(stream['clicks'])
                rows.append(dict(case=c['id'],group=group,exact=not delta,mismatch_paths=delta[:32],output_sha256=stream['output_raw_sha256'],
                    selected_output=[a['controls_after'][3] for a in stream['clicks']],past_streams=len(past)))
                print('PANEL',group,c['id'],not delta,flush=True)
            finally:
                history.generate=prior.original_generate
                if audio is not None:del audio
    result=dict(complete=True,all_exact=all(r['exact'] for r in rows),cases=72,clicks=commands_count,endpoint_streams=16,selected_output_past_streams=96,
        total_channel_samples=samples,excluded_field='clip_loss ONLY: storage deliberately removed, diagnostic host returns zero in former slot',rows=rows)
    dump(R/'W046-PANELS.json',result);return result
def main():
    plan=read(R/'PLAN-FREEZE.json');verify(plan)
    dump(R/'EXECUTION.json',dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
    env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1',PYTHONDONTWRITEBYTECODE='1')
    command('compile-candidate',flags+['-dynamiclib','-DQM_COVARIANCE=1',R/'host.cpp','-o',R/'candidate.dylib'])
    baseflags=[('-I'+str(W52/'source/include')) if s=='-I'+str(R/'source/include') else s for s in flags]
    command('compile-baseline',baseflags+['-dynamiclib','-DQM_COVARIANCE=1',R/'baseline-host.cpp','-o',R/'baseline.dylib'])
    for name,extra in [('engineering',[]),('engineering-sanitized',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
        command('compile-'+name,flags+extra+[R/'engineering.cpp','-o',R/name])
    command('compile-new32',flags+[R/'acceptance.cpp','-o',R/'native32'])
    command('compile-native75',flags+[R/'native75.cpp','-o',R/'native75'])
    wrapper=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
    command('compile-native-candidate',flags+['-dynamiclib',R/'source'/wrapper,'-o',R/'native-candidate.dylib'])
    command('compile-native-baseline',baseflags+['-dynamiclib',W52/'source'/wrapper,'-o',R/'native-baseline.dylib'])
    command('compile-benchmark',flags+[R/'benchmark.cpp','-o',R/'benchmark'])
    libs=[R/n for n in ['candidate.dylib','baseline.dylib','native-candidate.dylib','native-baseline.dylib']]
    dump(R/'BUILD-FREEZE.json',dict(before_any_outputs=True,library_pins={str(p):sha(p) for p in libs},commands=commands.copy()))
    engineering=[json.loads(command(n,[R/n],env)) for n in ['engineering','engineering-sanitized']]
    panel=panels()
    new32=[]
    for phase,oldfile in [('endpoints','new32-endpoints.stdout'),('native','new32-native.stdout')]:
        new=[json.loads(s) for s in command('new32-'+phase,[R/'native32',phase]).splitlines()]
        old=[json.loads(s) for s in (W52/oldfile).read_text().splitlines()]
        delta=differences(old,new)
        new32.append(dict(phase=phase,cases=len(new),exact=not delta,mismatch_paths=delta[:32],native_core_channel_samples=sum(r.get('native_core_samples',0) for r in new)))
    dump(R/'NEW32-EXACT.json',dict(complete=True,all_exact=all(r['exact'] for r in new32),phases=new32))
    baseline75=json.loads(command('native75-baseline',[R/'native75',R/'native-baseline.dylib']))
    native75=json.loads(command('native75-candidate',[R/'native75',R/'native-candidate.dylib']))
    delta75=differences(baseline75,native75);old_delta75=differences(read(W52/'native75.stdout'),native75)
    n75=dict(complete=True,cases=native75['case_count'],paired_exact=not delta75,mismatch_paths=delta75[:32],
        saved_W052_exact=not old_delta75,saved_W052_mismatch_paths=old_delta75[:32],
        native_core_channel_samples=sum(c['compared_channel_samples'] for c in native75['cases']))
    dump(R/'NATIVE75-EXACT.json',n75)
    command('nonclick248',[sys.executable,B/'SCORER.py','--plan',R/'NONCLICK-PLAN.json'])
    scored=read(R/'nonclick248/RESULT.json');checks=[]
    for case in read(B/'BASELINE.json')['cases']:
        row=read(scored['cases'][case['name']]['path']);audio=np.load(case['baseline_output'],mmap_mode='r',allow_pickle=False)
        expected=hashlib.sha256(audio.tobytes()).hexdigest();del audio
        checks.append(dict(case=case['name'],exact=expected==row['output_raw_sha256']))
    nonclick=dict(complete=True,cases=len(checks),all_exact=all(c['exact'] for c in checks),checks=checks)
    dump(R/'UNUSED248-EXACT.json',nonclick)
    parity=panel['all_exact'] and all(r['exact'] for r in new32) and n75['paired_exact'] and nonclick['all_exact'] and all(r['all_pass'] for r in engineering)
    benchmark=dict(run=False,reason='Hard parity/engineering gate failed')
    if parity:
        benchmark=json.loads(command('benchmark',[R/'benchmark',read(B/'BASELINE.json')['library'],R/'baseline.dylib',R/'candidate.dylib']))
        for p in benchmark['programs']:
            stats=[dict(median=statistics.median(a),minimum=min(a),maximum=max(a)) for a in p['ns_per_frame']]
            p['stats_E056_W046_candidate']=stats
            p['candidate_over_W046']=stats[2]['median']/stats[1]['median'];p['candidate_over_E056']=stats[2]['median']/stats[0]['median'];p['W046_over_E056']=stats[1]['median']/stats[0]['median']
        benchmark.update(run=True,local_mac_only=True,trials=9,warmup_trials=2,frames_per_trial=96000,
            active_limiting_improve=all(p['candidate_over_W046']<1 for p in benchmark['programs'] if p['program'] in [1,2]))
    dump(R/'BENCHMARK.json',benchmark)
    sizes={}
    for n in ['baseline','candidate']:
        lib=ct.CDLL(str(R/(n+'.dylib')));lib.review_object_bytes.restype=ct.c_size_t;sizes[n]=lib.review_object_bytes()
    verify(plan)
    qualifies=parity and benchmark.get('active_limiting_improve',False)
    dump(R/'RESULT.json',dict(complete=True,worker='W057',new_model_count=0,verdict='QUALIFIED_SCOPED_CPU_OPTIMIZATION_ROOT_REVIEW' if qualifies else 'NOT_QUALIFIED',
        setup_failure=False,partial_coverage=False,development_eligible=qualifies,true_acceptance=False,exact_audio_commands_guards=parity,
        candidate_header_sha256=plan['candidate_header_sha256'],baseline_header_sha256=plan['baseline_header_sha256'],object_bytes=sizes,
        removed_state_bytes=sizes['baseline']-sizes['candidate'],W046_panels_exact=panel['all_exact'],new32_exact=all(r['exact'] for r in new32),native75=n75,
        unused248_exact=nonclick['all_exact'],engineering=engineering,benchmark=benchmark,
        all_plan_pins_unchanged=True,no_audio_files_or_arrays_saved=True,no_Waves_Git_production_device_subagents=True,
        limitations=['W046/W052 recent-level and retained future limitations unchanged','Local sameprocess microbenchmark only; no MPC CPU measurement','No fresh reference, perceptual identity, ARM or new hardware acceptance; root owns integration'],commands=commands))
    print('W057 DONE',qualifies,flush=True)
if __name__=='__main__':
    try:main()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR.json').exists():dump(R/'EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc(),commands=commands))
        raise
