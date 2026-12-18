"""W091 prospective fractional-release discriminator. No vendor calls here."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, subprocess, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W, M = R.parent, R.parent.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD = W/'oracle07-autogain-routing'
COMPONENT = 'IDX LIVE Intelligent Dynamics Stereo'
SPEEDS = (10., 10.49, 10.51, 11.)
PAIRS = (('within_low',10.,10.49),('within_high',10.51,11.),('cross_half',10.49,10.51))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def module(path, name):
    spec = importlib.util.spec_from_file_location(name,path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

G = module(M/'parallel20d/06-headroom-gain-oracle/common.py','_w091_controls')
A = module(W/'W060-mix-linearity/experiment.py','_w091_host_schema')

def native(v):
    if isinstance(v,dict): return {str(k):native(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [native(x) for x in v]
    if isinstance(v,np.generic): return native(v.item())
    return v

def dump(path,obj):
    with Path(path).open('x') as f:
        f.write(json.dumps(native(obj),indent=2,allow_nan=False)+'\n')

def generate(c):
    rate, frames = c['rate'], c['frames']
    n = np.arange(frames,dtype=np.int64)
    amp = np.where((n>=rate//2)&(n<3*rate//2),.35,.005)
    mid = amp*np.cos((2.*math.pi*1000./rate)*n)
    side = np.where(n%2==0,1./64.,-1./64.)
    return np.column_stack((mid+side,mid-side)).astype(np.float32)

def cases():
    return read(R/'CAPTURE-PROPOSAL.json')['cases']

def make_cases():
    cs=[]
    for rate in (48000,96000):
        for knee in ('Hard ','Soft '):
            for speed in SPEEDS:
                frames=5*rate//2
                p=dict(bypass=False,threshold=-30.,auto_gain='Manual ',output=-12.,speed=speed,
                    knee=knee,priority=0.,tilt=0.,mix=100.,priority_freq=1000.,
                    priority_type='Bell ',priority_on_off='Off ')
                norm=G.normalized(p)
                c=dict(name=f'w091-{knee.strip().lower()}-r{rate:06d}-s{str(speed).replace(".","p")}',
                    rate=rate,frames=frames,bounds=[0,frames],controls=[p],
                    expected_normalized_readbacks=[norm],actual_exposed_core_controls=[G.inverse(norm,p)],
                    public_inverse_speed=math.exp(norm['speed']*math.log(400.)),
                    input_formula_key='w091-quiet-loud-quiet-cos1000-NyquistSide',
                    windows=dict(full=[0,frames],quiet=[rate//4,rate//2],
                        attack_first0p25ms=[rate//2,rate//2+rate//4000],
                        attack_first40ms=[rate//2,rate//2+rate//25],
                        postfall_first200ms=[3*rate//2,17*rate//10],
                        postfall_full=[3*rate//2,frames],late=[23*rate//10,frames]))
                x=generate(c)
                c.update(input_f32_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                    input_peak=float(np.max(abs(x))),expected_input_onset=0)
                assert c['input_peak']<.9 and np.isfinite(x).all()
                assert c['actual_exposed_core_controls'][0]['threshold']==-30.
                # -12 is not binary32 normalized-exact. Every stream has the SAME
                # public inverse and the headroom guard prevents limiting confounds.
                cs.append(c)
                del x
    assert len(cs)==16
    for rate in (48000,96000):
        family=[c for c in cs if c['rate']==rate]
        assert len({c['input_f32_sha256'] for c in family})==1
        assert len({c['actual_exposed_core_controls'][0]['output'] for c in family})==1
    return cs

def verify():
    p=read(R/'PLAN-FREEZE.json')
    for path,digest in p['pins'].items(): assert sha(path)==digest,path
    return p

def freeze():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    for path in R.glob('*.py'): ast.parse(path.read_text())
    json.dumps(native(dict(f=np.float32(0),i=np.int64(1),b=np.bool_(True),n=None)),allow_nan=False)
    cs=make_cases()
    old=read(OLD/'ROOT-ORACLE-FREEZE.json')
    known=read(OLD/'validation/capture-plan.json')
    payload=dict(reference_component=COMPONENT,reference_bundle=known['reference_bundle'],
        reviewer_plan_sha256='PREFLIGHT_ONLY',cases=[c|dict(input='ROOT-CASEWISE/input.npy',input_f32='ROOT-CASEWISE/input.f32') for c in cs])
    schema=G.validate(payload,known,load_inputs=False)
    assert schema['all_cases_valid'] and schema['cases']==16
    dump(R/'SCHEMA-PREFLIGHT.json',schema)
    dump(R/'CAPTURE-PROPOSAL.json',dict(complete=True,worker='W091',reference_component=COMPONENT,
        reference_bundle=known['reference_bundle'],new_stream_budget=16,cached_validation_budget=1,
        root_only=True,casewise_transient_inputs=True,cases=cs))
    original=(SOURCE/'include/focus/dynamics.hpp').read_text()
    target='''        const float at=value-1.f;const auto index=std::size_t(at);const auto next=std::min(std::size_t(399),index+1);const float t=at-float(index);
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][index]+t*(attackTable[b][next]-attackTable[b][index]);
            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);
        }
'''
    assert original.count(target)==1
    compiler=['clang++','-std=c++17','-stdlib=libc++','-isysroot','SDKROOT',
        '-isystem','SDKROOT/usr/include/c++/v1','-O3',
        '-fvisibility=hidden','-fvisibility-inlines-hidden','-dynamiclib']
    builds={}
    shutil.copy2(SOURCE/'tools/core_stream.cpp',R/'core_stream.cpp')
    (R/'core_host.cpp').write_text('#include <focus/dynamics.hpp>\n#pragma GCC visibility push(default)\n#include "core_stream.cpp"\n#pragma GCC visibility pop\n')
    for mode in ('attack_only','both'):
        folder=R/mode
        shutil.copytree(SOURCE/'include',folder/'include')
        addition='''        const double normalized=double(float(std::log(double(value))/std::log(400.)));
        const double physical=std::exp(normalized*std::log(400.));
        const auto rounded=std::size_t(std::clamp(std::floor(physical+.5),1.,400.))-1;
'''
        changed=addition+target.replace('attackTable[b][index]+t*(attackTable[b][next]-attackTable[b][index])','attackTable[b][rounded]')
        if mode=='both': changed=changed.replace('releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index])','releaseTable[b][rounded]')
        (folder/'include/focus/dynamics.hpp').write_text(original.replace(target,changed))
        command=compiler+['-I'+str(folder/'include'),str(R/'core_host.cpp'),'-o',str(folder/'libproxy.dylib')]
        r=subprocess.run(command,text=True,capture_output=True,timeout=120)
        (folder/'compile.stdout').write_text(r.stdout)
        (folder/'compile.stderr').write_text(r.stderr)
        assert r.returncode==0,r.stderr
        builds[mode]=dict(library=str(folder/'libproxy.dylib'),command=command,
            pins={str(p):sha(p) for p in folder.rglob('*') if p.is_file()})
    builds['continuous']=dict(library=str(W/'libcurrent-main.dylib'))
    dump(R/'BUILD.json',dict(complete=True,builds=builds,scientific_outputs_started=False))
    base=read(W/'BASELINE.json')
    pins=dict(base['source_pins'])
    for path,digest in pins.items(): assert sha(path)==digest,path
    paths=list(R.glob('*.py'))+[R/'core_host.cpp',R/'core_stream.cpp',R/'BUILD.json',R/'CAPTURE-PROPOSAL.json',
        R/'SCHEMA-PREFLIGHT.json',W/'CHARTER.md',W/'DISPATCH-NOTES.md',W/'BASELINE.json',W/'libcurrent-main.dylib',
        W/'W088-speed-precision-discriminator/REPORT.md',W/'W088-speed-precision-discriminator/IDENTIFIABILITY-ADDENDUM.md',
        M/'parallel20d/CHARTER.md',M/'parallel20d/HARNESS-PREFLIGHT.md',HOST,Path(G.__file__),Path(A.__file__),
        M/'parallel20d/independent-denormal-review/scoped_core.py',M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        OLD/'ROOT-ORACLE-FREEZE.json',OLD/'validation/capture-plan.json',Path(old['host']),Path(old['validation_original_reference_f32'])]
    for path in paths: pins[str(path)]=sha(path)
    for b in builds.values():
        pins.update(b.get('pins',{}))
    for path,digest in read(W/'W038-autogain-scalar-mechanism/PLAN-FREEZE.json')['pins'].items():
        if '/Library/Audio/Plug-Ins/VST3/' in path:
            assert sha(path)==digest,path
            pins[path]=digest
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W091',experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_outputs_before_freeze=False,
        question='Above5ms release-floor region, do within-nearest-ms Speed pairs plateau through postfall release? Attack-only rounding versus both rounding, continuous control retained as a guard.',
        novelty='W0881..4ms cannot separate attack-only/both because release max(10,2ms) is flat. No production model trial or tuning here.',
        source='2.5s procedural float32 L=M+S,R=M-S; M=amplitude*cos(2pi1000*n/rate), amplitude .005 before.5s, .35 on[.5,1.5), .005 afterward; S=(-1)^n/64 throughout. No silence/extra reset/priming.',
        rates=[48000,96000],knees=['Hard ','Soft '],speeds=SPEEDS,pairs=PAIRS,
        fixed_controls='Threshold-30,ManualOutput-12,Mix100,PriorityOff; allothercontrols normalized/exposed equal; actualOutput inverse retained (not silently snapped).',
        numerical_budget='32*2^-24*(abs(A)+abs(B))+1e-12 per stereochannel; MID/SIDE budget half sum channelbounds; no fittedgain/time/phase/alignment/resampling/FIFO.',
        plateau='Every sample of full stereo within numerical budget. Also report each fixedwindow/quantity and uint32 equality.',
        resolved='Fixedwindow stereo RMS(max(abs(diff)-budget,0))>1e-8 AND peak excess>1e-7 AND fractionabovebudget>.001.',
        classification='Perfamily: BOTH-compatible if bothwithin pairs full plateau and crosshalf attack40ms AND postfall200ms resolved. Release-continuous if bothwithin postfall200ms resolved and crosshalf attack40ms AND postfall200ms resolved. Otherwise unresolved. Early0p25ms attack records separate attack-only/continuous proxy signature, but vendor inference of exact attack algorithm is not forced. Agreement all4 guardedfamilies required for corroborated release outcome.',
        proxy_guard='All3 fixedglobal proxies must be finite/headroom/API0/onset0, BOTH within fullplateau/crossresolved and ATTACK_ONLY+CONTINUOUS within postfallresolved. Distinct attack-only/continuous early attack behavior is reported; absence does not invent binary attack conclusion. If no release contrast, stop before vendorcapture; no input tuning afterrefs.',
        guards='Allframes finite/peak<.9; onset0 at abs>1e-12; no.9/.989999/.99 clipping; exactall13 normalized preflight/event readbacks and control/publicinverse/sourcehashes; API0; standalone corezero/reset checks. Guardfailure=>unresolved, retainallzero/undefinedflags.',
        acquisition='RootONLY1cachedfulluint32validation then16once-onlyserialized freshplugin streams raw128; transientinput percase TemporaryDirectory; authorizedrawrefs only. No worker vendorloads/retries.',
        coverage=dict(streams=16,families=4,pairs=12,windows=7,quantities=3,records=252),
        candidate_patch=False,production_acceptance=False,no_audio_FIFO=True,pins=pins))
    print('W091_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

def projections(y):
    y=np.asarray(y,np.float64)
    return dict(stereo=y,MID=.5*(y[:,0]+y[:,1]),SIDE=.5*(y[:,0]-y[:,1]))

def difference(a,b,windows):
    a,b=np.asarray(a,np.float64),np.asarray(b,np.float64)
    bound=32*2.**-24*(abs(a)+abs(b))+1e-12
    budgets=dict(stereo=bound,MID=np.mean(bound,axis=1),SIDE=np.mean(bound,axis=1))
    pa,pb=projections(a),projections(b)
    rows=[]
    for label,(start,end) in windows.items():
        for q in ('stereo','MID','SIDE'):
            left,right,budget=pa[q][start:end],pb[q][start:end],budgets[q][start:end]
            e=left-right
            excess=np.maximum(abs(e)-budget,0.)
            norm=float(np.linalg.norm(right))
            rr=float(np.linalg.norm(e))/max(norm,1e-20)
            peak=float(np.max(abs(e)))
            erms=float(np.sqrt(np.mean(excess*excess)))
            ep=float(np.max(excess))
            above=int(np.count_nonzero(excess))
            fraction=above/e.size
            rows.append(dict(label=label,bounds=[start,end],quantity=q,absolute_rms=float(np.sqrt(np.mean(e*e))),
                relative_rms=rr,peak_error=peak,reference_rms=float(np.sqrt(np.mean(right*right))),
                reference_zero_energy=norm==0,relative_rms_defined=norm>0,denominator_floored=norm<1e-20,
                strict=rr<=1e-4 and peak<=1e-4,excess_rms=erms,excess_peak=ep,
                above_budget_channel_samples=above,total_channel_samples=int(e.size),above_budget_fraction=fraction,
                plateau=above==0,resolved=erms>1e-8 and ep>1e-7 and fraction>.001,
                maximum_numerical_budget=float(np.max(budget))))
    return dict(uint32_equal=bool(np.array_equal(a.astype(np.float32).view(np.uint32),b.astype(np.float32).view(np.uint32))),records=rows)

def record(pair,label):
    return next(v for v in pair['records'] if v['label']==label and v['quantity']=='stereo')

def waveform_guard(y):
    ix=np.flatnonzero(np.any(abs(y)>1e-12,axis=1))
    onset=int(ix[0]) if len(ix) else None
    return dict(finite=bool(np.isfinite(y).all()),peak=float(np.max(abs(y))),headroom=bool(np.max(abs(y))<.9),
        first_signal_onset=onset,onset_matches_input=onset==0,
        clipped_channel_samples={str(t):int(np.count_nonzero(abs(y)>=t)) for t in (.9,.989999,.99)})

def classify(rows,guards):
    within=[v for v in rows if v['kind'].startswith('within')]
    cross=next(v for v in rows if v['kind']=='cross_half')
    good=all(v['finite'] and v['headroom'] and v['onset_matches_input'] for v in guards.values())
    cross_good=all(record(cross,label)['resolved'] for label in ('attack_first40ms','postfall_first200ms'))
    both=all(record(v,'full')['plateau'] for v in within) and cross_good
    release_cont=all(record(v,'postfall_first200ms')['resolved'] for v in within) and cross_good
    raw='BOTH_NEAREST_MS_RELEASE_PLATEAU_COMPATIBLE' if both else 'FRACTIONAL_RELEASE_DEPENDENCE_RESOLVED' if release_cont else 'UNRESOLVED_PATTERN'
    return dict(status=raw if good else 'UNRESOLVED_GUARD_FAILURE',raw_pattern=raw,all_guards_pass=good,
        within_full_plateaus=sum(record(v,'full')['plateau'] for v in within),
        within_release_resolved=sum(record(v,'postfall_first200ms')['resolved'] for v in within),
        within_early_attack_resolved=sum(record(v,'attack_first0p25ms')['resolved'] for v in within),
        cross_attack_and_release_resolved=cross_good)

def groups():
    cs=cases()
    return [(f'{knee.strip().lower()}-r{rate:06d}',[c for c in cs if c['rate']==rate and c['controls'][0]['knee']==knee])
        for rate in (48000,96000) for knee in ('Hard ','Soft ')]

def render(Core,c,library):
    x=generate(c)
    assert hashlib.sha256(x.tobytes()).hexdigest()==c['input_f32_sha256']
    y=np.empty_like(x)
    with Core(library,c['rate']) as core:
        assert core.latency==0
        for at in range(0,len(x),128): y[at:at+128]=core.process(x[at:at+128],c['actual_exposed_core_controls'][0])
        assert core.latency==0
    return y

def engineering():
    verify()
    assert shutil.disk_usage(R).free>=4*1024**3
    host=module(HOST,'_w091_core_host')
    scope=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w091_scope')
    Core=scope.make_scoped_core(host.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    builds=read(R/'BUILD.json')['builds']
    results={}
    checks=[]
    streams=0
    for family,cs in groups():
        by={c['controls'][0]['speed']:c for c in cs}
        for mode,build in builds.items():
            rows,guards=[],{}
            for kind,left,right in PAIRS:
                a,b=render(Core,by[left],build['library']),render(Core,by[right],build['library'])
                streams+=2
                guards[by[left]['name']]=waveform_guard(a)
                guards[by[right]['name']]=waveform_guard(b)
                rows.append(dict(kind=kind,requests=[left,right],**difference(a,b,cs[0]['windows'])))
                del a,b
            decision=classify(rows,guards)
            expected='BOTH_NEAREST_MS_RELEASE_PLATEAU_COMPATIBLE' if mode=='both' else 'FRACTIONAL_RELEASE_DEPENDENCE_RESOLVED'
            results[family+'/'+mode]=dict(decision=decision,pairs=rows,guards=guards,matches_expected=decision['status']==expected)
            print('PROXY',family,mode,decision,flush=True)
            with Core(build['library'],cs[0]['rate']) as core:
                z=core.process(np.zeros((4096,2),np.float32),cs[0]['actual_exposed_core_controls'][0])
                zero=bool(np.all(z==0))
                # reset uses the existing C ABI; no audio is retained.
                import ctypes
                core.lib.focus_core_reset.argtypes=[ctypes.c_void_p]
                core.lib.focus_core_reset.restype=None
                core.lib.focus_core_reset(core.handle)
                reset=core.process(np.zeros((257,2),np.float32),cs[0]['actual_exposed_core_controls'][0])
                checks.append(dict(family=family,mode=mode,zero_exact=zero,reset_zero_exact=bool(np.all(reset==0)),API0=core.latency==0))
    ok=all(v['matches_expected'] for v in results.values()) and all(v['zero_exact'] and v['reset_zero_exact'] and v['API0'] for v in checks)
    verify()
    dump(R/'ENGINEERING.json',dict(complete=True,all_pass=ok,worker='W091',core_pair_streams=streams,
        classifiers=results,zero_reset_checks=checks,worker_vendor_calls=0,saved_candidate_audio=0,
        scope='Fixed release-discriminability prerequisite; proxy early-attack behavior reported without vendor attack-law inference.'))
    print('ENGINEERING',ok,flush=True)

def analyze(manifest_path,output):
    verify()
    assert read(R/'ENGINEERING.json')['all_pass']
    manifest=read(manifest_path)
    for key in ('root_serialized_capture','cached_validation_uint32_exact','component_pins_verified',
        'all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry'):
        assert manifest[key] is True,key
    assert manifest['new_reference_streams']==16 and manifest['cached_validation_streams']==1
    records={v['name']:v for v in manifest['cases']}
    assert list(records)==[c['name'] for c in cases()]
    results={}
    for family,cs in groups():
        by={c['controls'][0]['speed']:c for c in cs}
        guards={}
        for c in cs:
            v=records[c['name']]
            assert v['actual_process_controls']==c['actual_exposed_core_controls']
            assert v['input_raw_sha256']==c['input_f32_sha256']
            assert sha(v['reference_raw'])==v['reference_raw_sha256']
            cp=read(v['capture_plan'])['cases'][0]
            for key,value in c.items(): assert cp[key]==value,key
            A.check_case(c,read(v['host_report']))
            y=np.fromfile(v['reference_raw'],np.float32).reshape(c['frames'],2)
            guards[c['name']]=waveform_guard(y)
            del y
        rows=[]
        for kind,left,right in PAIRS:
            a=np.fromfile(records[by[left]['name']]['reference_raw'],np.float32).reshape(-1,2)
            b=np.fromfile(records[by[right]['name']]['reference_raw'],np.float32).reshape(-1,2)
            rows.append(dict(kind=kind,requests=[left,right],**difference(a,b,cs[0]['windows'])))
            del a,b
        results[family]=dict(decision=classify(rows,guards),pairs=rows,guards=guards)
    statuses=[v['decision']['status'] for v in results.values()]
    corroborated=len(set(statuses))==1 and not statuses[0].startswith('UNRESOLVED')
    result=dict(complete=True,worker='W091',experiment_count=1,
        verdict=statuses[0] if corroborated else 'UNRESOLVED_ACROSS_FOUR_FAMILIES',
        corroborated_all_four_families=corroborated,families=results,records=252,
        acquisition_manifest=str(Path(manifest_path).resolve()),acquisition_sha256=sha(manifest_path),
        new_reference_streams_root=16,cached_validation_streams_root=1,worker_vendor_loads=0,
        saved_candidate_audio=0,candidate_patch=False,development_eligible=False,production_acceptance=False,
        plan_sha256=sha(R/'PLAN-FREEZE.json'),engineering_sha256=sha(R/'ENGINEERING.json'),
        limits=['Fixed10..11ms andoneproceduralsource/rate withHardSoft; not exactties/other ranges/universal algorithm.',
            'Release plateau inference requires allguards and all4families agreement; no fittedgain/time/phase/alignment.',
            'API0/onset0 separate fromcausalenvelope/filterphase andhost/hardware latency. NoDSPpromotion.'])
    verify()
    dump(output,result)
    print('W091_RESULT',result['verdict'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['freeze','engineering','analyze'])
    p.add_argument('--manifest',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.command=='freeze': freeze()
    elif a.command=='engineering': engineering()
    else: analyze(a.manifest,a.output)
