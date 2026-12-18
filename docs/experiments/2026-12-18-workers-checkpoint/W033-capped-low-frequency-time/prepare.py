from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, json, shutil, subprocess
R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
ORIGINAL = 'timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'
CANDIDATE = 'timeFactor[b]=std::min(std::sqrt(500.f/frequency[0]),std::max(1.f,float(std::pow(500.f/frequency[b],1.5))));'
COMPILER = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']


def build(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, p.stderr


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    out = R/'candidate'
    out.mkdir()
    shutil.copytree(C.SOURCE/'include', out/'include')
    header = out/'include/focus/dynamics.hpp'
    original = header.read_text()
    assert original.count(ORIGINAL) == 1
    candidate = original.replace(ORIGINAL, CANDIDATE)
    assert candidate.replace(CANDIDATE, ORIGINAL) == original
    header.write_text(candidate)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    # Reuse an existing generic engineering harness, changing only its expectation
    # of the new, fixed factor before the scientific freeze.
    engineering = (ROOT/'W030-low-frequency-time-exponent/engineering.cpp').read_text()
    engineering = engineering.replace('#include "selected_beta.hpp"\n', '')
    old = 'selectedBeta==.5?std::max(1.f,std::sqrt(500.f/core.frequency[b])):std::max(1.f,float(std::pow(500.f/core.frequency[b],selectedBeta)))'
    new = 'std::min(std::sqrt(500.f/core.frequency[0]),std::max(1.f,float(std::pow(500.f/core.frequency[b],1.5))))'
    assert engineering.count(old) == 1
    (R/'engineering.cpp').write_text(engineering.replace(old, new))
    lib = out/'libcandidate.dylib'
    build(COMPILER+['-O3','-dynamiclib','-I'+str(out/'include'),str(C.SOURCE/'tools/core_stream.cpp'),'-o',str(lib)],out/'library')
    build(COMPILER+['-O3','-I'+str(out/'include'),str(R/'minimal.cpp'),'-o',str(out/'minimal')],out/'minimal')
    targets = read(ROOT/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel = list(dict.fromkeys(baseline['default_panel']+targets))
    assert len(panel) == 21 and len(targets) == 3
    cases = {c['name']:c for c in baseline['cases']}
    assert set(panel) <= set(cases)
    assert len(cases) == 248
    files = [R/n for n in ['prepare.py','run.py','minimal.cpp','engineering.cpp','finalize.py','candidate.patch']]
    files += [ROOT/n for n in ['CHARTER.md','common.py','SCORER.py','BASELINE.json','W003-fast-dynamics/PLAN-FREEZE.json','W003-fast-dynamics/REPORT.md','W030-low-frequency-time-exponent/PLAN-FREEZE.json','W030-low-frequency-time-exponent/RESULT.json','W030-low-frequency-time-exponent/REPORT.md','W030-low-frequency-time-exponent/candidate.patch']]
    files += [Path(baseline['library']), lib, out/'minimal', C.SOURCE/'tests/live_dynamics.cpp', C.SOURCE/'tests/live_controls_observed.cpp', C.SOURCE/'tests/live_stability.cpp', Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [ROOT.parent/'parallel20d/CHARTER.md',ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md']
    files += [p for p in (out/'include').rglob('*') if p.is_file()]
    pins = {str(p):sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for c in baseline['cases']:
        for k in ['input','reference']:
            # Data are not rendered or scored here; their known immutable pins
            # are checked immediately before each case is opened by run.py.
            pins[c[k]] = c[k+'_sha256']
    for name in ['prepare.py','run.py','finalize.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(scalar=float(.5), zero_flag=True), allow_nan=False)
    plan = dict(complete=True,worker='W033',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
        hypothesis='The W030 beta1.5 improvement may survive a cap derived exactly from the original lowest-band physical factor, protecting LP0 and constraining corrections to middle-low bands; no parameter is calibrated.',
        model=dict(equation='timeFactor(f)=min(M,max(1,float(pow(float(500.f/f),1.5))))',cap='M=original float sqrt(500.f/frequency[0]) from unchanged16-band grid; no alternative cap',cpp_expression=CANDIDATE,parameters_fitted=0,evaluations=1,scope='One preparation assignment only. Every other source byte remains current E056: tables, release floor, Speed interpolation, detector law, controls, analysis, shelves, routing and state. No FIFO/state/allocation/addedlatency.',physical_domain='All16 fixed frequencies positive finite. M>=1. All factors in[1,M]. LP0 factor equals original sqrt bitwise; f>=500 factors equal1 bitwise. Thus original LP0/high-band tables exact. Positive finite tau gives0<coefficient<1 and existing interpolation remains convex.'),
        panel=panel,target_cases=targets,conditional_full_order=panel+[n for n in cases if n not in panel],
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease=True,target_scope='Mean primary full metrics over three W003 rate analogues, one signal family; diagnostic individual metrics retained.'),
        gates='Every strict record RR AND peak<=1e-4 retained. RR/peak increases<=max(.001,.05baseline)+1e-10RR/1e-8peak. No per-case clip-count increase at.989999 or.99 withabsRef<.9. Nonincreasing panel and all available nested primary means within1e-10ABS/RR,1e-8peak. q2 retained. Means never override per-record vetoes. Complete fixed21 even on finite scientific failure. Conditional all248 only after panel/target and advanced engineering pass.',
        engineering=dict(before_outputs='Compiled C++minimal:6rates domain/finite coefficients, original LP0 exact, original f>=500 exact, neutral input-relative onset and API0. Run after freeze before scientificoutputs.',conditional='Only if science qualifies: analytic tables/interpolation/recurrence, variable-block/reset, original3Live tests normal+ASanUBSan, then remaining248.',rates=[8000,44100,48000,88200,96000,192000]),
        diagnostic_W030='Only compare pinned W030 beta1.5 scalars on shared19 panel/shared2fast after W033 scoring; no model adaptation or alternative candidate.',
        protocol='Fresh core per stream; original raw128 shortened only at original bounds. Fixed alignment, no fit/phase/resample/addedreset/priming/clipped omission. Current E056 baseline. No reference calls. Same unscoped CAPI context as frozen baseline; native scoped FP remains separate.',
        storage='Casewise in-memory output, discard immediately after scalar scoring. No saved audio/dense arrays; source/patch/library/scalar reports retained.',
        limits=['Seen cached development references, not fresh acceptance.','Single fixed cap and exponent; no sweep/calibration/alternate candidate.','No W032 results consulted.','No actual387/ARM/state/UI/hardwareCPU/listening acceptance.','Full248 and advancedengineering conditional; failed original gates retained.'],pins=pins)
    dump(R/'PLAN-FREEZE.json',plan)
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'targets',len(targets),'lib',sha(lib),flush=True)


if __name__ == '__main__':
    main()
