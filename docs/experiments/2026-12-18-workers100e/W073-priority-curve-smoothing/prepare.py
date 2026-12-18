from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
M = C.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def write(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():
        assert sha(p) == h, p
    dest = R/'candidate'
    (dest/'include/focus').mkdir(parents=True)
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):
        shutil.copyfile(p, dest/'include/focus'/p.name)
    (dest/'tools').mkdir()
    shutil.copyfile(SOURCE/'tools/core_stream.cpp', dest/'tools/core_stream.cpp')
    original = (dest/'include/focus/dynamics.hpp').read_text()
    source = original
    changes = [
        ('        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));',
         '        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));\n'
         '        curveSmoothing=1.-std::exp(-1./(double(sr)*.010));'),
        ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
         '        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);\n'
         '        curveTarget.fill(1.f);curveStage1.fill(1.);curveStage2.fill(1.);'),
        ('            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;',
         '            const bool firstCurve=!curveValid;\n'
         '            updateCurve(p);\n'
         '            if(firstCurve)for(std::size_t b=0;b<bands;++b) {\n'
         '                curveAmplitude[b]=curveTarget[b];\n'
         '                curveStage1[b]=curveStage2[b]=double(curveTarget[b]);\n'
         '            }\n'
         '            curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;'),
        ('                const double t=double(curveAmplitude[b])/thresholdDrive;',
         '                // Two causal 10 ms curve poles; first actual target is snapped.\n'
         '                curveStage1[b]+=(double(curveTarget[b])-curveStage1[b])*curveSmoothing;\n'
         '                curveStage2[b]+=(curveStage1[b]-curveStage2[b])*curveSmoothing;\n'
         '                curveAmplitude[b]=float(curveStage2[b]);\n'
         '                const double t=double(curveAmplitude[b])/thresholdDrive;'),
        ('        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);',
         '        for(std::size_t b=0;b<bands;++b)curveTarget[b]=amplitudeFromDb(curve[b]-normalize);'),
        ('    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;',
         '    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.,curveSmoothing=0.;'),
        ('    std::array<double,bands> energy{};',
         '    std::array<double,bands> energy{},curveStage1{},curveStage2{};\n'
         '    std::array<float,bands> curveTarget{};')]
    for old,new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old,new)
    (dest/'include/focus/dynamics.hpp').write_text(source)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),source.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))

    # Search only reports and scripts, never recursive source/build/report copies.
    excluded = {'source','candidate','base-source','build','docs','sdk','mpc-plugin-builder-sdk','private-research-source','reference-agent-evidence'}
    command = ['rg','-n','-i',r'(curveAmplitude|curve.amplitude|priority.{0,60}smooth|smooth.{0,60}priority|tilt.{0,40}smooth|smooth.{0,40}tilt)',str(M), '--glob','*.py','--glob','*.md']
    for name in sorted(excluded):
        command += ['--glob','!**/'+name+'/**']
    result = subprocess.run(command,text=True,capture_output=True)
    assert result.returncode in [0,1]
    lines = [line for line in result.stdout.splitlines() if str(R) not in line]
    (R/'NOVELTY-SEARCH.txt').write_text('\n'.join(lines)+'\n')
    second = ['rg','-n','-i',r'curve.{0,100}(two.pole|second.order|critical|stage1|stage2)|curveState[12]|curveSmoothedState[12]|curveStage',str(M),'--glob','*.py','--glob','*.md']
    for name in sorted(excluded):
        second += ['--glob','!**/'+name+'/**']
    found = subprocess.run(second,text=True,capture_output=True)
    assert found.returncode in [0,1]
    second_hits = [line for line in found.stdout.splitlines() if str(R) not in line]
    assert not second_hits, second_hits
    reports = [M/'parallel10/03-curve-smoothing/RESULT.md',M/'parallel10/03-curve-smoothing/prepare_experiment.py',M/'parallel20d/13-profile-geometry/DERIVATION.md',M/'parallel20d/13-profile-geometry/prepare.py',M/'prepare_inverse_curve.py',M.parent/'live-adjustments-20261216/PROGRESS.md']
    write(R/'NOVELTY.json',dict(complete=True,search_argv=[command,second],report_script_matches=len(lines),two_pole_curve_matches=second_hits,
        reviewed_files=[str(p) for p in reports],
        prior_failures='First-target-snapped amplitude20ms and raw-dB20ms were both rejected in parallel10/03: each four strict losses and one clipping case, 57/59 material records. E065 is a unity-start one-pole. Inverse-amplitude20ms also exists. All remain rejected.',
        distinct_question='One fixed cascade of TWO amplitude poles with tau10ms EACH, first-target snap. Different transfer function/order and step onset slope, while preserving approximately20ms mean transport time; not an arithmetic log/exp variation. No source identity inferred merely from names.',
        authorization='Root approved this exact replacement for duplicate one-pole proposals before any candidate outputs. No alternate model after outcomes.'))

    targets = ['adjust-priority-tilt-r48000','adjust-priority-tilt-r96000','heldout-active-06-priority-shape-events-r48000']
    guards = ['unseen-03-frequency-enable-r88200','unseen-04-joint-shapes-r96000','fresh-gn07-high-priority-tilt-r96000']
    panel = list(dict.fromkeys(baseline['default_panel'] + targets + guards))
    byname = {c['name']:c for c in baseline['cases']}
    assert len(panel)==24 and set(panel)<=set(byname)
    flags=['/usr/bin/clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(dest/'include')]
    builds=[('library',flags+['-dynamiclib',str(dest/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name,argv in builds:
        completed=subprocess.run(argv,text=True,capture_output=True)
        (R/(name+'-compile.stdout')).write_text(completed.stdout)
        (R/(name+'-compile.stderr')).write_text(completed.stderr)
        assert completed.returncode==0,(name,completed.stderr)
    paths=[R/'prepare.py',R/'run.py',R/'finalize.py',R/'minimal.cpp',R/'minimal',R/'libcandidate.dylib',R/'candidate.patch',R/'NOVELTY.json',R/'NOVELTY-SEARCH.txt',C/'BASELINE.json',C/'common.py',C/'SCORER.py',C/'libcurrent-main.dylib',C/'CHARTER.md',C/'DISPATCH-NOTES.md']
    paths+=reports+list((dest/'include/focus').glob('*.hpp'))+[dest/'tools/core_stream.cpp']
    for name in panel:
        for k in ['input','reference','baseline_output']:
            p=Path(byname[name][k]);assert sha(p)==byname[name][k+'_sha256'];paths.append(p)
    for p in [R/'prepare.py',R/'run.py',R/'finalize.py',C/'common.py',C/'SCORER.py']:
        ast.parse(p.read_text())
    json.dumps(dict(ok=True,zero=0.,nullable=None),allow_nan=False)
    pins={str(p):sha(p) for p in paths}
    write(R/'PLAN-FREEZE.json',dict(complete=True,worker='W073',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
        hypothesis='Priority/Tilt curve transport may be a critically damped two-stage control process rather than instantaneous or previously rejected single-pole transport. Test two equal10ms amplitude poles, without claiming vendor internals.',
        equations=dict(target='Unchanged updateCurve computes original float normalized amplitude target C_b=amplitudeFromDb(curve[b]-normalize), only when any sanitized Priority/Tilt/frequency/type/enable control changes or curveValid is false.',
            reset='curveAmplitude=curveTarget=float1; u_b=v_b=double1; curveValid=false. First nonempty process computes target and snaps BOTH u_b=v_b=double(C_b), active amplitude=C_b before samples. Zero-count process remains inert.',
            coefficient='c10=1-exp[-1/(sr*0.010)], double, prepared once. Exactly two poles each tau10ms, total continuous mean lag20ms. No fitted constants.',
            sample='On every sample: u_b += (double(C_b)-u_b)*c10; v_b += (u_b-v_b)*c10 using UPDATED u_b; curveAmplitude[b]=float(v_b) before original t=double(curveAmplitude)/thresholdDrive gain law. Both states persist across blocks/events.',
            closed_form='For constant new target T and equal initial states S: u_n=T+(S-T)q^n; v_n=T+(S-T)q^n(1+n*c10), q=1-c10, n>=1.',
            unchanged='Every target shape/normalization, detector/raw envelopes, shelves/E056, bandgain law, Threshold/Knee/Output/Mix/Bypass, wrapper/metadata/state remain unchanged. No audioFIFO/control queue/added latency.',free_parameters=0,alternatives=0),
        out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=targets,
        target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease_tolerance=1e-8),diagnostic_full248=False,
        gates=dict(strict='Retain all baseline RR AND peak<=1e-4 records',material='Each RR/peak delta<=max(.001,.05*baseline)+1e-10RR/1e-8peak',clipping='No percase increase absY>=.989999 with absRef<.9; retain legacy.99',means='Panel and all complete nested ABS/RR/peak means nonincrease within1e-10/1e-10/1e-8',primary='Fixed3 target full-stream means improve ABS and RR>=1%, peak nonincrease'),
        engineering=dict(before_science='C++ actual-state coefficient/affine/closed-form/onset/domain/reset/firstsnap/negative controls; Python initial-static baseline identity, block partition+reset and baseline24 reproduction.',
            numeric_budget='c10 vs independent expm1 <=2e-16 absolute. Affine-vs-delta recurrence <=8e-14*max(1,abs(states/target)); accumulated closed form <=2e-10*max(1,abs(initial/target)), allowing binary64 accumulated exp/pow/cancellation, independently evaluated arithmetic. float active amplitude must equal float(actual state), same arithmetic only. Static baseline/block/reset exact because constant target recurrence has zero delta and event ordering identical.',
            coverage='Six rates8/44.1/48/88.2/96/192k; legal three shape/frequency/priority/tilt/enable domain grid. No extra stricter waveform oracle or FP-epsilon ratio acceptance claim.'),
        conditional_extension='Only if every initial24 engineering/primary/regression gate passes: identical candidate all248; otherwise stop. No extended ARM/audit/CPU after rejection.',
        processing='Fresh core, original128 calls shortened only at original bounds, unchanged original windows; casewise memory then discard candidate audio. No fit/alignment/resampling/added resets/priming/clipped omission.',
        permissions=dict(reference_calls=0,Git_mutations=0,production_edits=0,device_actions=0,audio_files_created=0),builds=[dict(name=n,argv=a) for n,a in builds],pins=pins))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'targets',len(targets),flush=True)

if __name__=='__main__':
    main()
