from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
M = C.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(C / 'BASELINE.json')
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    out = R / 'candidate'
    (out / 'include/focus').mkdir(parents=True)
    (out / 'tools').mkdir()
    for path in sorted((SOURCE / 'include/focus').glob('*.hpp')):
        shutil.copyfile(path, out / 'include/focus' / path.name)
    shutil.copyfile(SOURCE / 'tools/core_stream.cpp', out / 'tools/core_stream.cpp')
    path = out / 'include/focus/dynamics.hpp'
    old = path.read_text()
    new = old
    edits = [
        ('            analysis[b].prepare(b?crossovers[b-1]:0.,b+1<bands?crossovers[b]:double(sr)*.5,sr,b==0,b+1==bands);',
         '            analysis[b].prepare(b?crossovers[b-1]:0.,b+1<bands?crossovers[b]:double(sr)*.5,sr,b==0,b+1==bands);\n'
         '            const double lower=b?crossovers[b-1]:0.;\n'
         '            const double upper=b+1<bands?crossovers[b]:double(sr)*.5;\n'
         '            rectifierNotch[b].prepare(double(frequency[b]),std::max(0.,std::min(upper,.499*double(sr))-lower),double(sr));'),
        ('        for(auto& filter:analysis)filter.reset();',
         '        for(auto& filter:analysis)filter.reset();\n'
         '        for(auto& filter:rectifierNotch)filter.reset();'),
        ('                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);',
         '                const double instantaneous=rectifierNotch[b].process(std::abs(analysis[b].process(mid))*double(detectorScale));'),
        ('    std::array<live::AnalysisBand,bands> analysis{};',
         '''    struct RectifierNotch {
        void prepare(double physicalCenter,double bandwidth,double sampleRate) noexcept {
            reset();enabled=false;b0=1.;b1=b2=a1=a2=0.;
            constexpr double pi=3.1415926535897932384626433832795;
            const double alias=std::abs(std::remainder(2.*physicalCenter,sampleRate));
            if(bandwidth<=0. || alias<=sampleRate*1e-9)return;
            const double omega=2.*pi*alias/sampleRate;
            const double radius=std::exp(-pi*bandwidth/sampleRate);
            const double sine=std::sin(.5*omega),dc=4.*sine*sine;
            const double scale=((1.-radius)*(1.-radius)+radius*dc)/dc;
            b0=b2=scale;b1=-2.*scale*std::cos(omega);
            a1=-2.*radius*std::cos(omega);a2=radius*radius;enabled=true;
        }
        void reset() noexcept {s1=s2=0.;}
        double process(double x) noexcept {
            if(!enabled)return x;
            const double y=b0*x+s1;
            s1=b1*x-a1*y+s2;s2=b2*x-a2*y;
            return std::max(0.,y);
        }
        double b0=1.,b1=0.,b2=0.,a1=0.,a2=0.,s1=0.,s2=0.;
        bool enabled=false;
    };
    std::array<RectifierNotch,bands> rectifierNotch{};
    std::array<live::AnalysisBand,bands> analysis{};''')]
    for before, after in edits:
        assert new.count(before) == 1, before
        new = new.replace(before, after)
    path.write_text(new)
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp',
        tofile='b/include/focus/dynamics.hpp')))
    reports = [
        'parallel10/05-detector-cascade/REPORT.md', 'parallel20/11-rms-envelope/REPORT.md',
        'parallel20b/03-gain-ballistics/REPORT.md', 'parallel20d/14-detector-integration/REPORT.md',
        'parallel20d/15-quadrature-detection/REPORT.md',
        'workers100e/W037-steady-side-spectrum/REPORT.md',
        'workers100e/W044-modulation-error-direction/REPORT.md',
        'workers100e/W043-band-gain-ripple-smoothing/REPORT.md',
        'workers100e/W045-detector-envelope-ripple-filter/REPORT.md',
        'workers100e/W047-constrained-ripple-filter-strength/REPORT.md',
        'workers100e/W048-log-gain-ripple-smoothing/REPORT.md']
    query = ['rg', '--files', str(M), '-g', 'REPORT.md', '-g', 'prepare*.py', '-g', '*.patch',
             '-g', '!**/source*/**', '-g', '!**/candidate*/**', '-g', '!**/build/**',
             '-g', '!**/docs/**', '-g', '!**/trials/**', '-g', '!**/sdk/**', '-g', '!**/SDK/**',
             '-g', '!**/*cache*/**', '-g', '!**/archive*/**']
    paths = [Path(p) for p in subprocess.check_output(query, text=True).splitlines()]
    paths = [p for p in paths if not p.is_relative_to(R)]
    hits = []
    for p in paths:
        text = p.read_text(errors='replace').lower()
        if 'notch' in text:
            hits.append(dict(path=str(p), sha256=sha(p)))
    assert not hits, hits
    dump(R / 'NOVELTY.json', dict(complete=True, scoped_report_script_patch_count=len(paths),
        excluded_nested_archives=True, notch_hits=hits,
        reviewed_reports={str(M / p): sha(M / p) for p in reports},
        distinction='A fixed unit-DC second-order zero/pole notch acts on instantaneous rectified analysis magnitude before the original asymmetric EMA. It is not W045 post-energy lowpass, W047 its strength fit, W043 amplitude-gain or W048 log-gain smoothing. Prior integration/quadrature/RMS detectors differ in forcing, observables or integration; no notch model found in scoped reports/scripts/patches. The scan is not a proof about every semantically equivalent historical program.'))
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot',
             'SDKROOT', '-isystem',
             'SDKROOT/usr/include/c++/v1',
             '-I' + str(out / 'include')]
    builds = [('library', flags + ['-dynamiclib', str(out / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')]),
              ('minimal', flags + [str(R / 'minimal.cpp'), '-o', str(R / 'minimal')])]
    for name, argv in builds:
        p = subprocess.run(argv, capture_output=True, text=True)
        (R / (name + '-compile.stdout')).write_text(p.stdout)
        (R / (name + '-compile.stderr')).write_text(p.stderr)
        assert p.returncode == 0, (name, p.stderr)
    fast = read(C / 'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel = list(dict.fromkeys(baseline['default_panel'] + fast))
    assert len(panel) == 21 and len(fast) == 3
    by = {c['name']: c for c in baseline['cases']}
    assert set(panel) <= set(by)
    pins = [R / p for p in ['prepare.py', 'run.py', 'minimal.cpp', 'minimal', 'libcandidate.dylib',
                           'candidate.patch', 'NOVELTY.json']]
    pins += [C / p for p in ['BASELINE.json', 'SCORER.py', 'common.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
                            'W003-fast-dynamics/PLAN-FREEZE.json']]
    pins += [M / p for p in reports]
    pins += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            p = Path(by[name][key])
            assert sha(p) == by[name][key + '_sha256'], p
            pins.append(p)
    for p in [R / 'prepare.py', R / 'run.py', C / 'SCORER.py', C / 'common.py']:
        ast.parse(p.read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W056', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='A spectrally selective notch of twice-band-center rectifier ripple before the unchanged asymmetric envelope may reduce fast/deep error without broadband attenuation timing smoothing. W037/W044 motivate testing, not a uniform excess-ripple or vendor-architecture claim.',
        equations=dict(input='x=abs(originalAnalysis(mid))*original float detectorScale',
            frequency='f_alias=abs(remainder(2*double(stored float physical band center),sr)); omega=2*pi*f_alias/sr',
            bandwidth='B=max(0,min(original upper crossover or sr/2,0.499*sr)-original lower crossover or 0); original analysis bandwidth clipped to its safe upper edge',
            poles='r=exp(-pi*B/sr); a1=-2*r*cos(omega); a2=r*r',
            zeros_and_DC='D=4*sin(omega/2)^2; K=((1-r)^2+r*D)/D; b0=b2=K; b1=-2*K*cos(omega). H(1)=1 before clamping.',
            update='transposed DFII: y=b0*x+s1; s1=b1*x-a1*y+s2; s2=b2*x-a2*y; detector=max(0,y). Internal history uses unclamped y.',
            edge_handling='B<=0 or f_alias<=sr*1e-9: exact passthrough, zero state. Includes disabled above-safe analysis bands and aliased DC. Nyquist notch is allowed as repeated real zeros/poles.',
            reset='All notch s1=s2=0; coefficients persist, all original core resets unchanged',
            envelope='Original E += (detector-E)*(detector>E?attack:release), table/float/interpolation and every gain-law use unchanged',
            fitted_parameters=0, alternatives=0, candidate_count=1),
        scope='Only detector forcing is filtered. All other seven DSP headers and core transport byte-identical, no audio FIFO/staging/latency/control/path changes. No prior smoothing candidate is included.',
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=fast,
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='fast3 mean full ABS and RR >=1pct lower; peak nonincrease+1e-8',
            strict='Retain every baseline RR AND peak<=1e-4 record',
            material='Every record RR/peak delta<=max(.001,.05*baseline)+1e-10RR/1e-8peak',
            clipping='No per-case increase absY>=.989999 and absRef<.9; retain .99',
            means='Panel and every complete nested mean ABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='Before science: six rates 8/44.1/48/88.2/96/192k; notch DC/ripple complex response tolerance2e-9; stable poles/finite coefficients; independent DF1 vs productionDF2 on257 nonnegative forcing samples perband tol2e-11*(1+peak); nonnegative finite detector/core/gain, used clamp; reset exact; one block1/37/128 comparison and reset replay perrate for1536 procedural frames; neutral exact impulse and active onset17/API0. Edge synthetic B0/aliasDC pass-through. No dense audio retained.',
        conditional_extension='Full248 only if every initial21 regression gate and fast3 target passes. Root owns fresh/native387/ARM/state/UI/CPU/acceptance. Stop after failed panel; no fallback or retune.',
        processing='Fresh core/raw128 original control bounds/windows, one case in memory/discard. No alignment/fitted gain/time/phase/resampling/extra reset/preroll/clipped omission.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, audio_files_created=0),
        builds=[dict(name=name, argv=argv) for name, argv in builds], pins={str(p): sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'novelty_files', len(paths), flush=True)

if __name__ == '__main__':
    main()
