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
def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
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
       '        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));\n        curveDbStep=36./(.020*double(sr));'),
      ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
       '        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);\n        curveTarget.fill(1.f);curveCurrentDb.fill(0.);curveTargetDb.fill(0.);'),
      ('            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;',
       '            const bool firstCurve=!curveValid;\n            updateCurve(p);\n            if(firstCurve)for(std::size_t b=0;b<bands;++b) {\n                curveCurrentDb[b]=curveTargetDb[b];curveAmplitude[b]=curveTarget[b];\n            }\n            curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;'),
      ('                const double t=double(curveAmplitude[b])/thresholdDrive;',
       '                // Fixed physical-range dB slew; update on the event sample.\n                const double curveDelta=curveTargetDb[b]-curveCurrentDb[b];\n                if(std::abs(curveDelta)<=curveDbStep) {\n                    curveCurrentDb[b]=curveTargetDb[b];curveAmplitude[b]=curveTarget[b];\n                } else {\n                    curveCurrentDb[b]+=std::copysign(curveDbStep,curveDelta);\n                    curveAmplitude[b]=amplitudeFromDb(float(curveCurrentDb[b]));\n                }\n                const double t=double(curveAmplitude[b])/thresholdDrive;'),
      ('        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);',
       '        for(std::size_t b=0;b<bands;++b) {\n            curveTarget[b]=amplitudeFromDb(curve[b]-normalize);\n            curveTargetDb[b]=20.*std::log10(double(curveTarget[b]));\n        }'),
      ('    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;',
       '    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.,curveDbStep=0.;'),
      ('    std::array<double,bands> energy{};',
       '    std::array<double,bands> energy{},curveCurrentDb{},curveTargetDb{};\n    std::array<float,bands> curveTarget{};')]
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    (dest/'include/focus/dynamics.hpp').write_text(source)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), source.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))

    pattern = r'(curve.{0,70}(slew|linear.ramp|constant.slope|duration)|curve(DbStep|Step|Ramp|Delta)|1800.{0,25}(sr|rate))'
    command = ['rg','-n','-i',pattern,str(M),'--glob','*.py','--glob','*.md']
    for excluded in ['source*','*source','candidate*','build','docs','sdk','mpc-plugin-builder-sdk','private-research-source','reference-agent-evidence']:
        command += ['--glob','!**/'+excluded+'/**']
    search = subprocess.run(command, text=True, capture_output=True)
    assert search.returncode in [0,1]
    hits = [s for s in search.stdout.splitlines() if str(R) not in s]
    (R/'NOVELTY-SEARCH.txt').write_text('\n'.join(hits)+'\n')
    reviewed = [C/'W073-priority-curve-smoothing/REPORT.md', C/'W073-priority-curve-smoothing/NOVELTY.json', C/'W076-discrete-curve-snap/RESULT.json', C/'W076-discrete-curve-snap/FAILURE-CLASSIFICATION.json', M/'parallel10/03-curve-smoothing/RESULT.md', Path('PRIVATE-TMP/focus-live-curve-ramp-20261216/prepare.py')]
    dump(R/'NOVELTY.json',dict(complete=True,search_argv=command,search_matches=len(hits),reviewed_files=[str(p) for p in reviewed],
      distinct_equations='ONE fixed bounded derivative in dB: 1800dB/s. Not a one/two-pole, nor a fixed-duration ramp whose slope is event-distance/20ms. Transition duration is abs(targetDb-currentDb)/1800s, all controls/bands/events use same bound. No thresholds/gates based on case or amplitude.',
      prior_tmp_source_correction='The inspected PRIVATE-TMP/focus-live-curve-ramp-20261216/prepare.py calls its variants ramps, but source uses existing20ms one-pole recurrence. It is not a fixed-duration linear ramp. Both that source and any fixed-duration law differ from this bounded-derivative transport.',
      known_failures='W073 two10ms amplitude poles improve primary means but lose4 strict records. W076 original-event classification proves all4 arise continuous Priority-only events; discrete snapping cannot cure them. Prior amplitude/rawdB20ms one-poles remain rejected.',
      free_parameters=0,alternatives=0))

    w073 = read(C/'W073-priority-curve-smoothing/PLAN-FREEZE.json')
    panel, targets = w073['panel'], w073['target_cases']
    byname = {c['name']:c for c in baseline['cases']}
    assert len(panel)==24 and len(targets)==3 and set(panel)<=set(byname)
    flags=['/usr/bin/clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(dest/'include')]
    builds=[('library',flags+['-dynamiclib',str(dest/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name, argv in builds:
        p=subprocess.run(argv,text=True,capture_output=True)
        (R/(name+'-compile.stdout')).write_text(p.stdout)
        (R/(name+'-compile.stderr')).write_text(p.stderr)
        assert p.returncode==0,(name,p.stderr)
    paths=[R/'prepare.py',R/'run.py',R/'finalize.py',R/'minimal.cpp',R/'minimal',R/'libcandidate.dylib',R/'candidate.patch',R/'NOVELTY.json',R/'NOVELTY-SEARCH.txt',C/'BASELINE.json',C/'common.py',C/'SCORER.py',C/'libcurrent-main.dylib',C/'CHARTER.md',C/'DISPATCH-NOTES.md']+reviewed
    paths += list((dest/'include/focus').glob('*.hpp'))+[dest/'tools/core_stream.cpp']
    for name in panel:
        for key in ['input','reference','baseline_output']:
            p=Path(byname[name][key]);assert sha(p)==byname[name][key+'_sha256'];paths.append(p)
    for p in [R/'prepare.py',R/'run.py',R/'finalize.py',C/'common.py',C/'SCORER.py']:
        ast.parse(p.read_text())
    json.dumps(dict(ok=True,zero=0.,nullable=None),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W077',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
      hypothesis='A fixed physical-range dB slew may preserve small continuous Priority steps while dezippering larger curve edits. Test one globally defined law, no vendor architecture claim.',
      equations=dict(target='Unchanged original float C_b=amplitudeFromDb(original normalized curve). T_b=20*log10(double(C_b)), computed only at original sanitized control-cache updates.',
        reset='C_b=activeAmp_b=1f; currentDb_b=targetDb_b=0 double; curveValid=false. First nonempty process snaps currentDb=targetDb and activeAmp=EXACT C_b. Empty process inert.',
        rate='STEP=36/(.020*double(sr)) dB/sample, prepared once; physical Priority range36dB takes20ms. Not an event-specific duration.',
        sample='Before original per-band gain law on EVERY sample: delta=T-currentDb. If abs(delta)<=STEP set currentDb=T, activeAmp=EXACT C_b; else currentDb+=copysign(STEP,delta), activeAmp=existing amplitudeFromDb(float(currentDb)). No overshoot; subsequent edits continue from currentDb.',
        unchanged='All normalized curve targets, analysis/envelopes, shelves/E056, gain laws, other controls, wrapper/IDs/state/version unchanged. No FIFO/staging/added signal latency.',free_parameters=0,alternatives=0),
      library=str(R/'libcandidate.dylib'),out=str(R/'science'),panel=panel,target_cases=targets,target=w073['target'],gates=w073['gates'],diagnostic_full248=False,
      engineering=dict(before_science='C++ six-rate exact endpoint/first-snap/reset/domain; independent closed-form and slope bounds; API0/impulse onset. Python static baseline identity, event partition/reset, baseline panel24 exact reproduction.',
        numeric_budget='STEP vs1800/rate abs<=2e-16. Independent signed min-move slope abs<=5e-13; closed form start+sign*min(abs(distance),n*1800/rate), scaled error<=2e-10 to allow repeated binary64 addition and alternate arithmetic; completion by ceil(distance/STEP)+2. Exact only original target endpoint, same helper arithmetic, and same-operation static/block/reset outputs.',
        rates=[8000,44100,48000,88200,96000,192000]),
      conditional_extension='All248 only if minimal engineering, 3 target>=1%ABS/RR + nonincreasepeak, every unchanged strict/material/clip/panel mean gate pass. No ARM/full integration after rejection.',
      processing='Fresh core each stream, originalraw128/controlbounds/windows, casewise buffers discarded; no new audio files, fits/alignment/priming/resets/resampling/clipped omission.',
      budget=dict(max_jobs=2,min_free_bytes=4*1024**3),permissions=dict(reference_calls=0,git_mutations=0,production_edits=0,device_actions=0,audio_files_created=0),
      builds=[dict(name=n,argv=a) for n,a in builds],pins={str(p):sha(p) for p in paths}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'targets',len(targets),flush=True)

if __name__=='__main__':
    main()
