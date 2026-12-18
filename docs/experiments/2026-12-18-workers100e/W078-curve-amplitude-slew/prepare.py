from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent
C=R.parent
M=C.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def write(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    baseline=read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    dest=R/'candidate';(dest/'include/focus').mkdir(parents=True);(dest/'tools').mkdir()
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):shutil.copyfile(p,dest/'include/focus'/p.name)
    shutil.copyfile(SOURCE/'tools/core_stream.cpp',dest/'tools/core_stream.cpp')
    original=(dest/'include/focus/dynamics.hpp').read_text();source=original
    changes=[
      ('        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));',
       '        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));\n        curveAmplitudeStep=(std::pow(10.,18./20.)-std::pow(10.,-18./20.))/(.020*double(sr));'),
      ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
       '        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);\n        curveTarget.fill(1.f);curveAmplitudeState.fill(1.);'),
      ('            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;',
       '            const bool firstCurve=!curveValid;\n            updateCurve(p);\n            if(firstCurve)for(std::size_t b=0;b<bands;++b) {\n                curveAmplitude[b]=curveTarget[b];curveAmplitudeState[b]=double(curveTarget[b]);\n            }\n            curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;'),
      ('                const double t=double(curveAmplitude[b])/thresholdDrive;',
       '                // Constant amplitude slew: full physical Priority span in 20 ms.\n                const double target=double(curveTarget[b]);\n                const double delta=target-curveAmplitudeState[b];\n                if(std::abs(delta)<=curveAmplitudeStep) {\n                    curveAmplitudeState[b]=target;curveAmplitude[b]=curveTarget[b];\n                } else {\n                    curveAmplitudeState[b]+=std::copysign(curveAmplitudeStep,delta);\n                    curveAmplitude[b]=float(curveAmplitudeState[b]);\n                }\n                const double t=double(curveAmplitude[b])/thresholdDrive;'),
      ('        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);',
       '        for(std::size_t b=0;b<bands;++b)curveTarget[b]=amplitudeFromDb(curve[b]-normalize);'),
      ('    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;',
       '    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.,curveAmplitudeStep=0.;'),
      ('    std::array<double,bands> energy{};',
       '    std::array<double,bands> energy{},curveAmplitudeState{};\n    std::array<float,bands> curveTarget{};')]
    for old,new in changes:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    (dest/'include/focus/dynamics.hpp').write_text(source)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),source.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    command=['rg','-n','-i',r'(curve.{0,90}(slew|constant.{0,25}(slope|amplitude))|slew.{0,60}curve|7\.817|1800.{0,40}(db|slew))',str(M),'--glob','*.py','--glob','*.md']
    for name in ['source','candidate','base-source','build','docs','sdk','mpc-plugin-builder-sdk','private-research-source','reference-agent-evidence']:command+=['--glob','!**/'+name+'/**']
    found=subprocess.run(command,text=True,capture_output=True);assert found.returncode in [0,1]
    lines=[x for x in found.stdout.splitlines() if str(R) not in x]
    (R/'NOVELTY-SEARCH.txt').write_text('\n'.join(lines)+'\n')
    reports=[C/'W073-priority-curve-smoothing/REPORT.md',C/'W073-priority-curve-smoothing/NOVELTY.json',C/'W076-discrete-curve-snap/REPORT.md',C/'W076-discrete-curve-snap/FAILURE-CLASSIFICATION.json',M/'parallel10/03-curve-smoothing/RESULT.md']
    write(R/'NOVELTY.json',dict(complete=True,search_argv=command,matches=len(lines),reviewed=[str(p) for p in reports],
      prior='One-pole amplitude20ms/dB20ms/inverse amplitude and W073 two10ms poles were rejected. W076 discrete-snap hybrid is algebraically identical on decisive small continuous-only changes. W077 concurrently owns constant DB slew, a different coordinate law.',
      distinct='One globally fixed gain-unit slew from full physical36dB Priority span/20ms; constant absolute amplitude increments, exact first/arrival targets. Small moves finish proportionally faster. Neither exponential, fixed-duration ramp, two-pole nor constant DB slew.',free_parameters=0,sweeps=0,fallbacks=0))
    prior=read(C/'W073-priority-curve-smoothing/PLAN-FREEZE.json');panel=prior['panel'];targets=prior['target_cases']
    by={c['name']:c for c in baseline['cases']};assert len(panel)==24 and len(targets)==3 and set(panel)<=set(by)
    events={n:dict(bounds=by[n]['bounds'],process_controls=by[n]['process_controls']) for n in targets+['unseen-06-near-unity-fractional-priority-r48000']}
    write(R/'ORIGINAL-EVENTS.json',dict(complete=True,from_immutable_baseline=True,cases=events,method='Actual original raw128 calls shortened only at listed original bounds; no synthetic remapping or new reset/priming.'))
    flags=['/usr/bin/clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(dest/'include')]
    builds=[('library',flags+['-dynamiclib',str(dest/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name,argv in builds:
        r=subprocess.run(argv,text=True,capture_output=True)
        (R/(name+'-compile.stdout')).write_text(r.stdout);(R/(name+'-compile.stderr')).write_text(r.stderr)
        assert r.returncode==0,(name,r.stderr)
    paths=[R/p for p in ['prepare.py','run.py','finalize.py','minimal.cpp','minimal','libcandidate.dylib','candidate.patch','NOVELTY.json','NOVELTY-SEARCH.txt','ORIGINAL-EVENTS.json']]
    paths += [C/p for p in ['BASELINE.json','common.py','SCORER.py','libcurrent-main.dylib','CHARTER.md','DISPATCH-NOTES.md']]+reports+list((dest/'include/focus').glob('*.hpp'))+[dest/'tools/core_stream.cpp']
    for name in panel:
        for k in ['input','reference','baseline_output']:
            p=Path(by[name][k]);assert sha(p)==by[name][k+'_sha256'];paths.append(p)
    for p in [R/'prepare.py',R/'run.py',R/'finalize.py',C/'common.py',C/'SCORER.py']:ast.parse(p.read_text())
    json.dumps(dict(ok=True,zero=0.,nullable=None),allow_nan=False)
    write(R/'PLAN-FREEZE.json',dict(complete=True,worker='W078',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
      hypothesis='Constant amplitude curve transport makes small continuous Priority changes finish faster while smoothing larger changes; test one physical globally fixed rate.',
      equations=dict(target='Unchanged original float C_b=amplitudeFromDb(curve[b]-normalize). Original curve construction, normalization and sanitized controls unchanged.',
        reset='curveAmplitude=curveTarget=float1; stateAmplitude=double1; curveValid=false. First actual nonempty process snaps amplitude and state to exact original float C_b; zero-count call inert.',
        rate='maxStep=(10^(18/20)-10^(-18/20))/(0.020*sr) amplitude units/sample; 36dB physical Priority range traversed in20ms. Double state, no fitted rate.',
        sample='Before unchanged t=curveAmplitude/thresholdDrive, let delta=double(C_b)-state. If abs(delta)<=maxStep, state=double(C_b), active=C_b EXACT. Otherwise state+=copysign(maxStep,delta), active=float(state). No overshoot or duration restart. State persists across all blocks and retargets.',
        closed_form='For constant target T and initial S, s_n=S+sign(T-S)*min(abs(T-S),n*maxStep), up to repeated-add rounding. On arrival active float is original target bit-for-bit.',
        unchanged='Original curves/normalization, detectors, energy, shelf/audio coefficients, gain law, other controls and API/wrapper untouched; no audioFIFO/control queue.',free_parameters=0,alternatives=0),
      out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=targets,target=prior['target'],diagnostic_full248=False,gates=prior['gates'],
      engineering=dict(before_science='Six rates8/44.1/48/88.2/96/192k; small0->0.3 and bidirectional36dB continuous-only steps, exact endpoints, mid-ramp retarget/noovershoot/rate, first-target snap/reset/domain, initial-static identity and variable blocks. Original event replay in unchanged panel.',
        numeric_budget='Independent80digit Decimal pow rate oracle <=8e-16 relative. Closed form S+sign*min(span,n*step) vs repeated state adds <=8*(n+2)*binary64epsilon*max(1,abs(S),abs(T)); conservative operation-count bound includes accumulation and independent product/min oracle. Per-step excess<=2epsilon*scale. No exact binary64 reducer equality demand.',
        latency='Zero API and impulse first signal sample17 at six rates. First float curve change starts event sample0 for meaningful small/large steps; arrival time is control slew, not added signal delay.'),
      conditional_extension='Only if every minimal/primary/panel strict/material/clip/mean gate passes evaluate identical candidate full248; otherwise stop, no extended ARM/native/state/CPU.',
      processing='Fresh core perstream; original128 shortened only at originaldeclaredbounds; original windows/aliases; casewise buffers discarded. No fit/gain/time/phase/alignment/resampling/reset/priming/clip omission.',
      permissions=dict(reference_calls=0,Git_mutations=0,production_edits=0,device_actions=0,audio_files_created=0),builds=[dict(name=n,argv=a) for n,a in builds],pins={str(p):sha(p) for p in paths}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'targets',len(targets),flush=True)
if __name__=='__main__':main()
