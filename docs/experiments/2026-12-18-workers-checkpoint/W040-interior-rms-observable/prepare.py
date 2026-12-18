from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, json, shutil, subprocess
R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
ORIGINAL = '''                const double old=energy[b];
                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);'''
CANDIDATE = '''                const double old=energy[b];
                if(b==0 || b+1==bands) {
                    energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);
                } else {
                    constexpr double sineMeanAbsNormalization=.9003163161571061;
                    const double normalized=sineMeanAbsNormalization*instantaneous;
                    const double power=normalized*normalized;
                    const double oldPower=old*old;
                    const double updated=oldPower+(power-oldPower)*double(power>oldPower?attackCoeff[b]:releaseCoeff[b]);
                    energy[b]=std::sqrt(std::max(updated,0.));
                }'''
COMPILER = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']


def build(argv, prefix):
    result = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(result.stdout)
    prefix.with_suffix('.compile.stderr').write_text(result.stderr)
    assert result.returncode == 0, result.stderr


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    candidate = R/'candidate'
    candidate.mkdir()
    shutil.copytree(C.SOURCE/'include', candidate/'include')
    header = candidate/'include/focus/dynamics.hpp'
    original = header.read_text()
    assert original.count(ORIGINAL) == 1
    modified = original.replace(ORIGINAL, CANDIDATE)
    assert modified.replace(CANDIDATE, ORIGINAL) == original
    header.write_text(modified)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), modified.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    library = candidate/'libcandidate.dylib'
    build(COMPILER+['-O3','-dynamiclib','-I'+str(candidate/'include'),str(C.SOURCE/'tools/core_stream.cpp'),'-o',str(library)], candidate/'library')
    build(COMPILER+['-O3','-I'+str(candidate/'include'),str(R/'minimal.cpp'),'-o',str(candidate/'minimal')], candidate/'minimal')
    targets = read(ROOT/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel = list(dict.fromkeys(baseline['default_panel']+targets))
    assert len(panel) == 21 and len(targets) == 3
    cases = {c['name']:c for c in baseline['cases']}
    assert len(cases) == 248 and set(panel) <= set(cases)
    for name in ['prepare.py','run.py','finalize.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(scalar=.5, zero_flag=True), allow_nan=False)
    files = [R/n for n in ['prepare.py','run.py','finalize.py','minimal.cpp','engineering.cpp','cpu.cpp','candidate.patch']]
    files += [ROOT/n for n in ['CHARTER.md','common.py','SCORER.py','BASELINE.json','W003-fast-dynamics/PLAN-FREEZE.json','W003-fast-dynamics/REPORT.md','W037-steady-side-spectrum/RESULT.json','W037-steady-side-spectrum/REPORT.md']]
    files += [ROOT.parent/n for n in ['parallel20/11-rms-envelope/REPORT.md','parallel20/11-rms-envelope/original_tau/candidate.patch','parallel20/11-rms-envelope/2tau/candidate.patch','parallel20d/15-quadrature-detection/REPORT.md','parallel20d/CHARTER.md','parallel20d/HARNESS-PREFLIGHT.md']]
    files += [Path(baseline['library']), library, candidate/'minimal', Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [C.SOURCE/'tests'/n for n in ['live_dynamics.cpp','live_controls_observed.cpp','live_stability.cpp']]
    files += [p for p in (candidate/'include').rglob('*') if p.is_file()]
    pins = {str(p):sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for case in baseline['cases']:
        for key in ['input','reference']:
            pins[case[key]] = case[key+'_sha256']
    plan = dict(complete=True, worker='W040', experiment_count=1, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='A sine-normalized RMS-domain asymmetric observable in the14 interior detectors reduces fast/deep compression error by reducing rectification ripple, while original absolute EMA at LP0/HP15 preserves DC/Nyquist endpoint normalization. This physical hypothesis is not a claim that W037 uniquely identifies detector architecture.',
        model=dict(equations=['instantaneous=abs(existingAnalysis(mid))*existingDetectorScale','b=0 or15: energyA=oldA+(instantaneous-oldA)*(instantaneous>oldA?attack:release), exact baseline','b=1..14: c=2sqrt(2)/pi=.9003163161571061; power=(c*instantaneous)^2; oldPower=oldA^2; updated=oldPower+(power-oldPower)*(power>oldPower?attack:release); energyA=sqrt(max(updated,0))'], cpp_before=ORIGINAL, cpp_after=CANDIDATE, parameters_fitted=0, candidates=1,
            scope='Only the detector update changes; public state/getter remains amplitude. No persistent power array. All tables/time constants, gain law, curve, filters, synthesis, shelves, master/routing/controls/wrapper/state are exact current E056. Fixed indices1..14 even at rates where an analysis band is clamped/disabled; no rate/case/signal rule, calibration, fallback, alternate normalization or tau change.',
            difference_from_prior='Old RMS arms changed all16 bands without sine normalization, with original or doubled tau. Quadrature arms computed alternative observables followed by absolute EMA. Neither is this globally fixed interior normalized power EMA.', physical_normalization='For zero-mean sine amplitudeA, sqrt(mean((c*A*sin)^2))=2A/pi; DC/Nyquist endpoint meanabs and RMS normalization differ, so preserve their original law. Asymmetric EMA is not generally equal to either stationary symmetric mean; sine normalization alone does not guarantee waveform matching.'),
        panel=panel, target_cases=targets, conditional_full_order=panel+[n for n in cases if n not in panel],
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease=True,target_scope='Mean primary full over three W003 Hardfast rate analogues of one source family; preserve every individual metric.'),
        gates='All baseline strict joint RR/peak<=1e-4 records retained; per-record RR/peak increases<=max(.001,.05baseline)+1e-10RR/1e-8peak; no per-case count increase absY>=.989999 or.99 withabsRef<.9. Panel/allavailable nested primary ABS/RR/peak means nonincreasing within1e-10/1e-10/1e-8. Preserve q2 and zero/undefinedflags, aliases, originalbounds. Complete fixed21 after finite failures. Conditional248 only if primary+panel+advanced engineering qualify.',
        engineering=dict(before_outputs='After freeze: compiled minimal independent binary64 alternate convex scalar recurrence + analytic closed form using identity analysis for18rate/speedvectors; actual low/high filters DC/Nyquist/mixed endpoint exact to old scalar absolute EMA; finite/nonnegative, zeroreset, inputrelative onset/API0 across6rates.', conditional='If panel/target qualify: block1/37/128/512+reset at6rates normal andASanUBSan;3original Live tests normal/sanitized; CPU timing baseline/candidate7alternating trials after1warmup each over384000frames48k. Local unscoped CAPI CPU ratio diagnostic only, no MPC/hardware realtime acceptance. Then remaining248.', minimal_tolerance=dict(scalar_amplitude=1e-12,closed_form_state=1e-12,endpoint='bitexact'), rates=[8000,44100,48000,88200,96000,192000]),
        protocol='Fresh core perstream; original raw128 shortened only at original controls. No alignment/gain/phase fit/resampling/FIFO/reset/priming/clipped omission. Current E056baseline; same unscoped FPcontext. No Waves/reference calls.',
        storage='Casewise in-memory candidate output then discard after scalar score; no audio/dense vectors saved.',
        limits=['Seen cached development data only; no fresh/true/audible acceptance.','One fixed uncalibrated candidate, no sweep/fallback.','Native387/ARM/state/UI/hardwareCPU and listening untested.','Full248 and advancedengineering conditional; all finite panelcases completed regardlessfailure.'], pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), 'panel', len(panel), 'lib', sha(library), flush=True)


if __name__ == '__main__':
    main()
