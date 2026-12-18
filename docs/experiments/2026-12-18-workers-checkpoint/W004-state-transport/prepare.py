from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess

R=Path(__file__).resolve().parent;C=R.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(name,v):
    with (R/name).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def build(name,argv):
    p=subprocess.run(argv,capture_output=True,text=True)
    (R/(name+'.compile.stdout')).write_text(p.stdout);(R/(name+'.compile.stderr')).write_text(p.stderr)
    if p.returncode:dump(name+'.COMPILE-FAILURE.json',dict(argv=argv,returncode=p.returncode));raise RuntimeError(name+' compiler failed')
    return dict(name=name,argv=argv,returncode=p.returncode,binary_sha256=sha(R/name))

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    shutil.copytree(SOURCE/'include',R/'source/include')
    h=R/'source/include/focus/live_shelf.hpp';original=h.read_text()
    assert sha(h)=='72bd14d7ca2ac688b800ce3a064942e3bf554b2ec4397d6f7405cc72d9c3654d'
    old='''        a1=2.*(pole*pole-1.)/den;a2=(1.-pole*k+pole*pole)/den;identity=ratio==1.;'''
    new='''        const double nextA1=2.*(pole*pole-1.)/den;
        const double nextA2=(1.-pole*k+pole*pole)/den;
        // Preserve the residual feedback-only two-sample free response.
        // Physical input histories and accepted unity projection stay fixed.
        if(nextA1!=a1 || nextA2!=a2) {
            for(std::size_t channel=0;channel<e1.size();++channel) {
                const double head=-a1*e1[channel]-a2*e2[channel];
                const double second=-a1*head-a2*e1[channel];
                const double mappedFirst=(-nextA1*head-second)/nextA2;
                const double mappedSecond=(-head-nextA1*mappedFirst)/nextA2;
                e1[channel]=mappedFirst;e2[channel]=mappedSecond;
            }
        }
        a1=nextA1;a2=nextA2;identity=ratio==1.;'''
    assert original.count(old)==1
    changed=original.replace(old,new);h.write_text(changed)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/include/focus/live_shelf.hpp',tofile='b/include/focus/live_shelf.hpp')))
    (R/'baseline_shelf.hpp').write_text(original.replace('namespace focus::live {','namespace baseline::live {'))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(R/'source/include')]
    builds=[]
    builds.append(build('libcandidate.dylib',flags+['-dynamiclib',str(SOURCE/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]))
    tests=[('engineering',R/'engineering.cpp'),('core',SOURCE/'tests/live_dynamics.cpp'),('controls',SOURCE/'tests/live_controls_observed.cpp'),('stability',SOURCE/'tests/live_stability.cpp')]
    for name,cpp in tests:
        builds.append(build(name,flags+[str(cpp),'-o',str(R/name)]))
        sanitize=flags.copy();sanitize[sanitize.index('-O3')]='-O1'
        builds.append(build(name+'-sanitized',sanitize+['-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(cpp),'-o',str(R/(name+'-sanitized'))]))
    baseline=read(C/'BASELINE.json')
    targets=['guard-auto-hard-r088200','new-reset08-strong-limiting-mix-output-r96000','fresh-knee09-limiting-mixed-guard-r96000','guard-auto-soft-r192000','live-active-bus-hard-fast-r48000','heldout-active-01-hard-fast-cold-r44100']
    assert set(targets)<=set(baseline['default_panel'])
    scoring=dict(out=str(R/'scoring'),library=str(R/'libcandidate.dylib'),panel=baseline['default_panel'],target_cases=targets,
                 target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=0.),
                 pins={str(p):sha(p) for p in (R/'source/include/focus').glob('*.hpp')})
    dump('SCORING-PLAN.json',scoring)
    pins={str(p):sha(p) for p in [R/'prepare.py',R/'engineering.cpp',R/'baseline_shelf.hpp',R/'candidate.patch',R/'SCORING-PLAN.json',C/'BASELINE.json',C/'common.py',C/'SCORER.py',SOURCE/'tools/core_stream.cpp']}
    for p in (R/'source/include/focus').glob('*.hpp'):pins[str(p)]=sha(p)
    for name,cpp in tests:pins[str(cpp)]=sha(cpp)
    for b in builds:pins[str(R/b['name'])]=b['binary_sha256']
    dump('PLAN-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W004',
         hypothesis='Residual-feedback autonomous state continuity under pole modulation reduces current heavy/fast error by at least1percent without current-main regressions.',
         source_commit=baseline['main_commit'],source_shelf_sha256=sha(h),
         equation='For old a1/a2 and e1/e2: head=−a1*e1−a2*e2; second=−a1*head−a2*e1. At new coefficients, e1new=(−a1new*head−second)/a2new; e2new=(−head−a1new*e1new)/a2new. Skip exact unchanged coefficients. Preserve physical input histories and E056 counters/projections.',
         novelty='Prior20c/09 preserves full DF2T zero-input output tail and discards physical input histories. W004 preserves only residual feedback future; retained x1/x2 feed the NEW numerator. They differ whenever input history is nonzero; E056 forced-wire/first-return/two-unity policy also remains.',
         analytic_bound='a2(p)=(p+1/p−k)/(p+1/p+k)≥(2−k)/(2+k)>0 for p>0 and k=1/Q<2. Invertibility does not prove arbitrary switching stability.',
         panel=baseline['default_panel'],targets=targets,primary_target=scoring['target'],
         engineering=dict(static='6rates×4frequencies×7ratios,3Qs; section and3sectioncascade4096samples, tolerance1e-8+1e-8*referencepeak',
             domain='6rates×4frequencies×3Qs×12ratios including exact p=1; finite coeffs,Jury>0,a2positive andanalyticbound2e-15slack',
             coordinate='6×4×3×7×7 pairs; feedback-head normalizederror≤1e-11; unchangedcoeff setter exact; compositionnormalized≤1e-10; inputhistory/countersunchanged',
             reset_channel='6×4×3 generatedstate histories; separatechannels; reset reproducesnewstream',
             switching='4rates×3frequencies×3Qs×4 fixedpatterns;65536frames,first64samplesdriven thenzero; recordfirstnonfinite then stop that row, all144rowsrun',
             core='Existing Live core/control/observable-stability tests normally andASan+UBSan; raw37/128 target-panel checks and onset/API0 separate'),
         execution_rule='All normal/sanitized engineeringruns complete. If static/domain/transport prerequisites pass, fixed19 waveform diagnostic completes until nonfinite even aftercycle/coreveto; nofull248extension onengineeringveto. Ifallengineeringpass, useimmutable sharedSCORER conditional248 withprospective1percenttarget. Nofallbackcandidate/constant/tau/casechange.',
         storage='Source/library/scalars/hashes only; onecaseinmemory; discard candidateaudio; no referencequery, device, production orGitaction.',builds=builds,pins=pins))
    print('W004_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
