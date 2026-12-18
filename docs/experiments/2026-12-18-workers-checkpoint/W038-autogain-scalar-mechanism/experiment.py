"""W038 fixed forward Auto/Manual discriminator. Never loads a vendor plugin.

The source-only payload generates one transient stereo case at a time.  The
reference capture remains the root coordinator's separate responsibility.
"""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, sys, tempfile
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, x):
    with Path(p).open('x') as f: f.write(json.dumps(x, indent=2, allow_nan=False)+'\n')

def module(p, name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def metric(y, r):
    y,r=np.asarray(y,np.float64),np.asarray(r,np.float64);e=y-r
    n=float(np.linalg.norm(r));z=float(np.linalg.norm(e));rr=z/max(n,1e-20)
    peak=float(np.max(np.abs(e)))
    return dict(relative_rms=rr,absolute_rms=float(np.sqrt(np.mean(e*e))),peak_error=peak,
        reference_zero_energy=n==0.,relative_rms_defined=n>0.,relative_rms_denominator=max(n,1e-20),
        relative_rms_denominator_floored=n<1e-20,relative_rms_unfloored_value=z/n if n else None,
        strict=rr<=1e-4 and peak<=1e-4,strong_disagreement=rr>1e-3 and peak>1e-5)

def cases():
    out=[]
    for rate in [48000,96000]:
        windows={'full':[0,4*rate], 'side_prefix':[0,2*rate], 'active_all':[2*rate,15*rate//4],
            'active_first20ms':[2*rate,2*rate+rate//50],
            'active_first100ms':[2*rate,21*rate//10],
            'active_first_level_settled':[9*rate//4,5*rate//2],
            'rise_first100ms':[5*rate//2,13*rate//5],
            'fall_first100ms':[3*rate,31*rate//10],
            'mid_off_tail':[15*rate//4,4*rate]}
        for knee in ['Hard ','Soft ']:
            for ag in ['Manual ','Auto ']:
                p=dict(bypass=False,threshold=-42.,auto_gain=ag,output=-18.,speed=23.,knee=knee,
                    priority=6.,tilt=-1.3,mix=63.,priority_freq=2309.,priority_type='Bell ',priority_on_off='On ')
                out.append(dict(name=f'w038-{knee.strip().lower()}-{ag.strip().lower()}-r{rate:06d}',
                    rate=rate,frames=4*rate,controls=[p],bounds=[0,4*rate],windows=windows,
                    input_generator='generate(case)',input_formula_key=f'w038-dyadic-r{rate:06d}'))
    return out

def generate(c):
    """Exact binary MID/SIDE; no oscillator/randomness/resampling/audio files."""
    rate=c['rate'];n=np.arange(c['frames'],dtype=np.int64)
    # A rate-scaled 375 Hz square MID, separately a Nyquist SIDE witness.
    period=128*(rate//48000)
    mid_sign=np.where(n%period<period//2,1.,-1.).astype(np.float32)
    side=np.where(n%2==0,1/64,-1/64).astype(np.float32)
    a=np.zeros(c['frames'],np.float32)
    for start,stop,amp in [(2*rate,5*rate//2,1/8),(5*rate//2,3*rate,1/4),
                          (3*rate,7*rate//2,1/16),(7*rate//2,15*rate//4,3/16)]:a[start:stop]=amp
    mid=mid_sign*a;x=np.column_stack((mid+side,mid-side))
    assert x.dtype==np.float32 and x.shape==(c['frames'],2) and np.isfinite(x).all()
    assert np.array_equal((x[:,0].astype(float)+x[:,1].astype(float))*.5,mid.astype(float))
    assert np.array_equal((x[:,0].astype(float)-x[:,1].astype(float))*.5,side.astype(float))
    return x

def threshold(v):
    f=np.float32;s=np.abs(f(f(10)*f(np.clip(f(v),-48,0))));lower=np.floor(s)
    tol=f(480)*np.finfo(np.float32).eps
    q=lower+1 if abs(float(s-lower-f(.5)))<=tol else np.floor(f(s+f(.5)))
    return f(0) if q==0 else f(f(-.1)*q)

def target(p):
    """Existing independently measured law, exactly current float operations/table."""
    f=np.float32;t=threshold(p['threshold']);makeup=f(0)
    if p['auto_gain']=='Auto ':
        a,d=(f(14.4),f(3.05)) if p['knee']=='Hard ' else (f(2.4),f(4.14))
        makeup=f(max(f(0),f(f(-t-a)/d)))
    db=f(f(np.clip(f(p['output']),-30,24))+makeup)
    if db==0:return 1.
    pos=(float(np.clip(float(db),-120,60))+120)*200;index=int(pos)
    a=f(math.pow(10.,(-120+.005*index)/20.));b=f(math.pow(10.,(-120+.005*(index+1))/20.))
    return float(f(float(a)+(pos-index)*(float(b)-float(a))))

def states(c, controls=None):
    controls=c['controls'] if controls is None else controls
    k=1-math.exp(-1/(c['rate']*.020));kb=1-math.exp(-1/(c['rate']*.010))
    g=b=1.;gs=np.empty(c['frames']);bs=np.empty(c['frames'])
    for a,z,p in zip(c['bounds'],c['bounds'][1:],controls):
        if a==0 and p['bypass']:b=0.
        gt=target(p);bt=0. if p['bypass'] else float(np.float32(p['mix']))*.01
        for n in range(a,z):
            g+=(gt-g)*k;b+=(bt-b)*(kb if p['bypass'] else k);gs[n]=g;bs[n]=b
    return gs,bs

def forward(manual,x,cm,ca,pcm=None,pca=None):
    gm,b=states(cm,pcm);ga,ba=states(ca,pca);assert np.array_equal(b,ba)
    # Avoid dividing by wet signal: b and gm are positive control states here.
    dry=(1-b[:,None])*x.astype(float)
    raw=dry+(ga/gm)[:,None]*(manual.astype(float)-dry)
    return np.clip(raw,-.99,.99).astype(np.float32),raw

def pair_score(manual,auto,x,cm,ca,pcm=None,pca=None):
    pred,raw=forward(manual,x,cm,ca,pcm,pca)
    records=[]
    for label,(a,z) in cm['windows'].items():
        for quantity in ['stereo','mid','side']:
            project=lambda y:y[a:z] if quantity=='stereo' else (y[a:z,0].astype(float)+(1 if quantity=='mid' else -1)*y[a:z,1].astype(float))*.5
            records.append(dict(label=label,quantity=quantity,bounds=[a,z],**metric(project(pred),project(auto))))
    prefix=next(r for r in records if r['label']=='side_prefix' and r['quantity']=='stereo')
    headroom=all(float(np.max(np.abs(z)))<.9 for z in [manual,auto,raw])
    # Validity mask is reported solely as inversion/headroom diagnostics.
    valid=(np.max(abs(manual.astype(float)),axis=1)<.9)&(np.max(abs(auto.astype(float)),axis=1)<.9)&(np.max(abs(raw),axis=1)<.9)
    return dict(records=records,full=records[0],headroom_pass=headroom,
        prefix_guard_pass=prefix['relative_rms']<=1e-4 and prefix['peak_error']<=1e-6,
        all_records_strict=all(r['strict'] for r in records),
        diagnostic_valid_frames=int(valid.sum()),diagnostic_invalid_frames=int((~valid).sum()),
        peaks={k:float(np.max(abs(z))) for k,z in [('manual',manual),('auto',auto),('prediction',pred),('preclamp_prediction',raw)]},
        counts={str(t):{k:int(np.count_nonzero(abs(z.astype(float))>=t)) for k,z in [('manual',manual),('auto',auto),('prediction',pred)]} for t in [.989999,.99]},
        unexpected_predicted_ceiling={str(t):int(np.count_nonzero((abs(pred.astype(float))>=t)&(abs(auto.astype(float))<.9))) for t in [.989999,.99]},
        transformed_reference_is_diagnostic_only=True)

def discovery():
    baseline=read(W/'BASELINE.json');groups={}
    for c in baseline['cases']:
        ctl=[{k:v for k,v in p.items() if k not in ['auto_gain','output']} for p in c['process_controls']]
        assert sha(c['input'])==c['input_sha256']
        sig=json.dumps([c['rate'],c['frames'],c['input_sha256'],c['bounds'],ctl],sort_keys=True)
        groups.setdefault(sig,[]).append(c)
    matched=[]
    for group in groups.values():
        ag={str([p['auto_gain'] for p in c['process_controls']]) for c in group}
        if len(group)<2 or len(ag)<2:continue
        names=[c['name'] for c in group]
        reason=('Previously measured expected-ratio test; .3s silence settles the initial gain before active MID.' if names[0].startswith('live-autogain') else
                'Previously completed exact equal-target cancellation8 at common Nyquist MID/SIDE.' if names[0].startswith('auto-active') else
                'Previously captured MIDzero composition study; does not exercise active MID dynamics.' if names[0].startswith('gain-composition') else
                'Previously captured cold high-Output initialization; clipping/unknown wet reconstruction can confound inversion.')
        matched.append(dict(cases=[{k:c[k] for k in ['name','rate','frames','input','input_sha256','reference','reference_sha256','bounds','process_controls']} for c in group],
            prior_coverage=reason,used_for_new_reference_hypothesis=False))
    return dict(complete=True,baseline_cases=len(baseline['cases']),exact_matched_groups=len(matched),groups=matched,
        outputs_inspected=False,new_reference_test_needed=True,
        novelty='Separated-frequency dyadic active MID/SIDE, noncancelled AG targets, partial Mix63; one fixed forward test, not a retuned cancellation experiment.')

def freeze():
    assert not (R/'PLAN-FREEZE.json').exists()
    d=discovery();dump(R/'PAIR-DISCOVERY.json',d)
    cs=cases();pairs=[dict(name=f'{k.lower()}-r{rate:06d}',rate=rate,knee=k,
        manual=f'w038-{k.lower()}-manual-r{rate:06d}',auto=f'w038-{k.lower()}-auto-r{rate:06d}') for rate in [48000,96000] for k in ['Hard','Soft']]
    paths=[Path(__file__).resolve(),W/'CHARTER.md',W/'BASELINE.json',W/'common.py',
        W/'W001-heavy-forensics/REPORT.md',W/'W003-fast-dynamics/REPORT.md',M/'ROOT-CURRENT-STATUS-20261217.json',
        M/'parallel20d/06-headroom-gain-oracle/REPORT.md',M/'parallel20d/06-headroom-gain-oracle/EXPERIMENTS-FREEZE.json',
        M/'parallel20d/09-gain-placement/REPORT.md',M/'autogain-active-cancellation8-preparation/SOURCE-CONFIG-SEAL.json',
        M/'autogain-active-cancellation8-preparation/capture/OWNER-FROZEN-REFERENCE-SCORE.json',
        Path('/tmp/focus-idx-live-controls-20261216/analysis/root-live-gain-route-analysis.json'),
        Path('/tmp/focus-idx-live-controls-20261216/probes/FREEZE.json'),
        SOURCE/'docs/USER_GUIDE.md',SOURCE/'docs/GAIN-CONTROLS-0.3.0.md',
        M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        M/'parallel20d/06-headroom-gain-oracle/common.py',
        W/'oracle05-bypass-history/validation/capture-plan.json',W/'libcurrent-main.dylib',
        Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),R/'PAIR-DISCOVERY.json']
    baseline=read(W/'BASELINE.json');pins={str(p):sha(p) for p in paths}|baseline['source_pins']
    # Exact selected cached audio is pinned, never interpreted as new reference data.
    names={c['name'] for g in d['groups'] for c in g['cases']}
    for c in baseline['cases']:
        if c['name'] in names:
            for k in ['input','reference','baseline_output']:pins[c[k]]=c[k+'_sha256']
    old=read(M/'parallel20d/06-headroom-gain-oracle/EXPERIMENTS-FREEZE.json')
    for p,h in old['pinned_files'].items():
        if '/Library/Audio/Plug-Ins/VST3/' in p:assert sha(p)==h;pins[p]=h
    payload=dict(complete=True,reference_component=old['component'],reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',
        reference_version=old['plugin_external_version'],cases=cs,pairs=pairs,input_generation='Call generate(case), root materializes at most one case in owned TemporaryDirectory, captures once, scores, cleans input/prediction.',
        requires_root_serialized_capture=True,authorized_worker_reference_calls=0,new_stream_budget=8)
    dump(R/'CAPTURE-PROPOSAL.json',payload);pins[str(R/'CAPTURE-PROPOSAL.json')]=sha(R/'CAPTURE-PROPOSAL.json')
    plan=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W038',
        hypothesis='Restricted known-law common final wet scalar: active wet waveform independent of AG/Output. Does not assert unique vendor architecture.',
        scientific_output_before_freeze=False,new_reference_capture_by_worker=False,baseline_commit=baseline['main_commit'],
        novelty=d['novelty'],prior_groups_already_development=len(d['groups']),pairs=pairs,
        source='Exact dyadic MID period128*(fs/48000), amplitude0/1/8/1/4/1/16/3/16/0 at0/2/2.5/3/3.5/3.75/4seconds; SIDE=(-1)^n/64; L=M+S,R=M-S. All frames including prefix/tail retained.',
        calibration_law='PREEXISTING independent neutral law ONLY: float32 Hard max(0,(-quantizedThreshold-14.4)/3.05),Soft max(0,(-quantizedThreshold-2.4)/4.14); Manual0. No calibration optimization or fitted gain/time/phase. float Output+makeup and existing .005dB amplitude table.',
        state='gain=blend=1 at fresh reset. k=1-exp(-1/(fs*.020)); gain+=(target-gain)*k; blend+=(Mix*.01-blend)*k BEFORE each audio sample. No staging/delay/reset/priming. Actual public inverse float controls used for prospective E056/core prediction and reference scoring.',
        forward_equation='dry=(1-b)*x; predictAuto=clip(dry+(gAuto/gManual)*(ManualReference-dry),-.99,.99). Same b/MID/input/bounds/all other controls. Never divide by audio. No gain inferred from reference.',
        gates=dict(engineering='Finite full shape/source MID64 SIDE64 exact, schema, mock discriminator, selected24 current E056 cached SHA parity, new8 E056 scalar-forward strict. API0. All pins rechecked.',
            prefix='Every pair full prefix RR<=1e-4 and peak<=1e-6; this checks independent law without fitting it.',
            headroom='All full manual,auto,unclamped-prediction channel peaks<.9. Any failure retains all full metrics but blocks clean scalar interpretation.',
            not_rejected='All4pairs x9windows x3quantities RR<=1e-4 AND peak<=1e-4 plus engineering/prefix/headroom.',
            falsification='With all engineering/prefix/headroom guards passed, same Knee and same frozen stereo window has RR>1e-3 AND peak>1e-5 at BOTH rates. Otherwise a nonstrict result is unresolved, not a forced binary claim.',
            forbidden='No fitting/calibration from active outputs, case/window dropping, transforms counted as acceptance, resampling, alignment, new audio FIFO, production/Git/device/SDK edits.'),
        engineering_mocks='One scalar-post toy nonlinear sidechain model must pass; two fixed noncommuting alternatives (AG changes detector drive; AG adds channel-profile filter) must fail strongly at bothrates. A commuting upstream scalar mock must also pass, demonstrating architectural non-identifiability.',
        diagnostic_mask='Frame valid iff manual/auto/unclampedprediction each maxabs<.9. Counts only; never restrict any score or acceptance waveform. Preserve all clipping and zero/undefined flags.',
        outputs='ScalarJSON/source/reports/hashes only. One case temporary in memory/files; discard all generated input/prediction audio after scoring; no full corpus.',
        no_candidate_patch=True,no_fresh_or_native_or_audible_acceptance=True,pins=pins)
    dump(R/'PLAN-FREEZE.json',plan)
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'pairs',len(pairs),'prior groups',len(d['groups']),flush=True)

def verify_pins():
    p=read(R/'PLAN-FREEZE.json')
    for f,h in p['pins'].items():assert sha(f)==h,f
    return p

def toy_wet(x,rate,drive=1.,profile=False):
    x=x.astype(float);out=np.empty_like(x);env=0.;hist=np.zeros(2);k=1-math.exp(-1/(rate*.023))
    for n in range(len(x)):
        mid=.5*(x[n,0]+x[n,1]);env+=(abs(mid)*drive-env)*k
        wet=x[n]/(1+8*env)
        if profile:
            hist+=.1*(wet-hist);wet=.7*wet+.3*hist*np.array([1.,.5])
        out[n]=wet
    return out

def route(x,wet,c):
    g,b=states(c);return np.clip((1-b[:,None])*x+b[:,None]*g[:,None]*wet,-.99,.99).astype(np.float32)

def engineering():
    verify_pins();assert shutil.disk_usage(R).free>4*1024**3
    G=module(M/'parallel20d/06-headroom-gain-oracle/common.py','_w038_schema')
    known=read(W/'oracle05-bypass-history/validation/capture-plan.json')
    proposal=read(R/'CAPTURE-PROPOSAL.json');by={c['name']:c for c in proposal['cases']}
    checks=[];mock=[]
    for pair in proposal['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']];x=generate(cm)
        assert np.array_equal(x.view(np.uint32),generate(ca).view(np.uint32))
        assert {k:v for k,v in cm['controls'][0].items() if k!='auto_gain'}=={k:v for k,v in ca['controls'][0].items() if k!='auto_gain'}
        with tempfile.TemporaryDirectory(prefix='w038-schema-',dir=R) as td:
            root=Path(td);ip=root/'case.npy';raw=root/'case.f32';np.save(ip,x);x.tofile(raw)
            cc=[dict(c,input=str(ip),input_f32=str(raw)) for c in [cm,ca]]
            payload=dict(reference_component=proposal['reference_component'],reference_bundle=proposal['reference_bundle'],reviewer_plan_sha256=sha(R/'PLAN-FREEZE.json'),cases=cc)
            schema=G.validate(payload,known);assert schema['all_cases_valid'];checks.append(dict(pair=pair['name'],schema=schema,input_raw_sha256=hashlib.sha256(x.tobytes()).hexdigest(),source_exact=True,temporary_cleanup=True))
            wet=toy_wet(x,cm['rate']);ym=route(x,wet,cm)
            rows={}
            for kind,wa in [('scalar_post',wet),('detector_drive_noncommuting',toy_wet(x,cm['rate'],drive=2.)),('profile_noncommuting',toy_wet(x,cm['rate'],profile=True)),('commuting_upstream_scalar',wet)]:
                # Commuting upstream (linear) scaling has exactly the same observation.
                ya=route(x,wa,ca);s=pair_score(ym,ya,x,cm,ca)
                rows[kind]=s
                if kind in ['scalar_post','commuting_upstream_scalar']:assert s['all_records_strict'] and s['headroom_pass'] and s['prefix_guard_pass']
                else:
                    assert s['headroom_pass']
                    assert any(q['strong_disagreement'] for q in s['records'] if q['quantity']=='stereo' and q['label']=='active_all')
            mock.append(dict(pair=pair['name'],models=rows))
        assert not root.exists();del x,ym,wet
    # Strict JSON, undefined zero flags and a deliberately invalid schema test.
    zz=metric(np.zeros((4,2)),np.zeros((4,2)));assert zz['reference_zero_energy'] and not zz['relative_rms_defined']
    bad=dict(proposal,reviewer_plan_sha256=sha(R/'PLAN-FREEZE.json'),cases=[dict(proposal['cases'][0],controls=[dict(proposal['cases'][0]['controls'][0],mix=101.)])])
    rejected=G.validate(bad,known,load_inputs=False);assert not rejected['all_cases_valid']
    result=dict(complete=True,verdict='PASS_HOST_FREE_PREPARATION',schema_checks=checks,synthetic_pairs=mock,zero_fixture=zz,
        invalid_schema_rejected=rejected,temporary_audio_files_remaining=list(str(p) for p in R.rglob('*') if p.suffix in ['.npy','.f32','.f64','.wav']),
        reference_calls=0,scientific_reference_outcome='PENDING_ROOT_CAPTURE',plan_sha256=sha(R/'PLAN-FREEZE.json'))
    assert not result['temporary_audio_files_remaining'];json.dumps(result,allow_nan=False);verify_pins();dump(R/'ENGINEERING.json',result)
    print('ENGINEERING_PASS','synthetic pairs',len(mock),'schema cases',sum(len(c['schema']['checks']) for c in checks),flush=True)

def e056():
    verify_pins();assert read(R/'ENGINEERING.json')['complete']
    C=module(W/'common.py','_w038_current_common')
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w038_host')
    S=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w038_scoped')
    Core=S.make_scoped_core(H.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    G=module(M/'parallel20d/06-headroom-gain-oracle/common.py','_w038_inverse')
    baseline=read(W/'BASELINE.json');names={c['name'] for g in read(R/'PAIR-DISCOVERY.json')['groups'] for c in g['cases']}
    parity=[]
    for c in baseline['cases']:
        if c['name'] not in names:continue
        x=np.load(c['input'],allow_pickle=False);old=np.load(c['baseline_output'],allow_pickle=False)
        y,lat=C.render(Core,W/'libcurrent-main.dylib',c,x)
        exact=np.array_equal(y.view(np.uint32),old.view(np.uint32));assert exact,c['name']
        parity.append(dict(name=c['name'],uint32_bitexact=exact,raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),latencies=lat))
        del x,old,y
    proposal=read(R/'CAPTURE-PROPOSAL.json');by={c['name']:c for c in proposal['cases']};pairs=[]
    for pair in proposal['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']];x=generate(cm);outputs=[];pcs=[];latencies=[]
        for c in [cm,ca]:
            pc=[G.inverse(G.normalized(p),p) for p in c['controls']];pcs.append(pc)
            y,lat=C.render(Core,W/'libcurrent-main.dylib',dict(c,process_controls=pc),x);outputs.append(y);latencies.append(lat)
        s=pair_score(outputs[0],outputs[1],x,cm,ca,pcs[0],pcs[1]);assert s['all_records_strict'] and s['headroom_pass'] and s['prefix_guard_pass'],pair['name']
        pairs.append(dict(pair=pair['name'],expected_actual_process_controls=pcs,forward=s,latencies=latencies,
            output_raw_sha256=[hashlib.sha256(y.tobytes()).hexdigest() for y in outputs]))
        del x,outputs
    verify_pins();dump(R/'E056-PARITY.json',dict(complete=True,cached_selected_streams=len(parity),cached_streams=parity,
        proposed_streams=8,proposed_pairs=pairs,all_proposed_forward_records_strict=True,
        new_reference_calls=0,audio_arrays_saved=0,FPCR_FZ_scoped_and_restored=True,plan_sha256=sha(R/'PLAN-FREEZE.json')))
    print('E056_PASS','cached',len(parity),'new8forward allstrict',flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    p=argparse.ArgumentParser();p.add_argument('command',choices=['freeze','engineering','e056']);a=p.parse_args()
    {'freeze':freeze,'engineering':engineering,'e056':e056}[a.command]()
