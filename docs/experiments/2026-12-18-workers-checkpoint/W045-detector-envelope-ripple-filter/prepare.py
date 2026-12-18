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
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(C / 'BASELINE.json')
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    out = R / 'candidate'
    (out / 'include/focus').mkdir(parents=True)
    for path in sorted((SOURCE / 'include/focus').glob('*.hpp')):
        shutil.copyfile(path, out / 'include/focus' / path.name)
    (out / 'tools').mkdir()
    shutil.copyfile(SOURCE / 'tools/core_stream.cpp', out / 'tools/core_stream.cpp')
    old = (out / 'include/focus/dynamics.hpp').read_text()
    new = old
    edits = [
        ('            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));',
         '            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));\n'
         '            energyRippleCoeff[b]=1.-std::exp(-6.283185307179586476925286766559*double(frequency[b])/double(sr));'),
        ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
         '        energy={};filteredEnergy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);'),
        ('                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);',
         '                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);\n'
         '                filteredEnergy[b]+=(energy[b]-filteredEnergy[b])*energyRippleCoeff[b];'),
        ('                const double hard=std::min(1.,t/std::max(energy[b],1e-30));',
         '                const double hard=std::min(1.,t/std::max(filteredEnergy[b],1e-30));'),
        ('                const double soft=t/(t+energy[b]);',
         '                const double soft=t/(t+filteredEnergy[b]);'),
        ('                const double reciprocalGain=std::min(1.,t/std::max(energy[b]+kneeValue*t,1e-30));',
         '                const double reciprocalGain=std::min(1.,t/std::max(filteredEnergy[b]+kneeValue*t,1e-30));'),
        ('    std::array<double,bands> energy{};',
         '    std::array<double,bands> energy{},filteredEnergy{},energyRippleCoeff{};')]
    for before, after in edits:
        assert new.count(before) == 1, before
        new = new.replace(before, after)
    (out / 'include/focus/dynamics.hpp').write_text(new)
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp',
        tofile='b/include/focus/dynamics.hpp')))
    prior, identical, markers = [], [], []
    for path in M.rglob('dynamics.hpp'):
        if path.is_relative_to(R):
            continue
        digest = sha(path)
        prior.append(dict(path=str(path), sha256=digest))
        if digest == sha(out / 'include/focus/dynamics.hpp'):
            identical.append(str(path))
        content = path.read_text()
        if 'filteredEnergy' in content or 'energyRippleCoeff' in content:
            markers.append(str(path))
    assert not identical and not markers
    reports = ['parallel10/05-detector-cascade/REPORT.md', 'parallel20/11-rms-envelope/REPORT.md',
               'parallel20b/03-gain-ballistics/REPORT.md', 'parallel20d/14-detector-integration/REPORT.md',
               'parallel20d/15-quadrature-detection/REPORT.md',
               'workers100e/W037-steady-side-spectrum/REPORT.md',
               'workers100e/W043-band-gain-ripple-smoothing/REPORT.md']
    write(R / 'NOVELTY.json', dict(complete=True, cached_dynamics_headers_checked=len(prior),
          exact_duplicates=identical, same_identifier_markers=markers, headers=prior,
          reviewed_reports=reports,
          distinction='One fixed physical-band-center symmetric pole after unchanged asymmetric abs-energy stage, before every gain-law use. Original raw energy remains public. Unlike W043, no post-gain state or unity snap. Unlike RMS, quadrature, FOH and two-half-tau models, original rectifier, asymmetric update and represented coefficients are untouched. Exact header identity and these reviewed model equations establish scope, not a proof about every possible semantically equivalent historical source.'))
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot',
             'SDKROOT', '-isystem',
             'SDKROOT/usr/include/c++/v1',
             '-I' + str(out / 'include')]
    builds = [('library', flags + ['-dynamiclib', str(out / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')]),
              ('minimal', flags + [str(R / 'minimal.cpp'), '-o', str(R / 'minimal')])]
    for name, argv in builds:
        p = subprocess.run(argv, text=True, capture_output=True)
        (R / (name + '-compile.stdout')).write_text(p.stdout)
        (R / (name + '-compile.stderr')).write_text(p.stderr)
        assert p.returncode == 0, (name, p.stderr)
    fast = read(C / 'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel = list(dict.fromkeys(baseline['default_panel'] + fast))
    assert len(panel) == 21 and len(fast) == 3
    by = {c['name']: c for c in baseline['cases']}
    assert set(panel) <= set(by)
    paths = [R / p for p in ['prepare.py', 'run.py', 'minimal.cpp', 'minimal',
                            'libcandidate.dylib', 'candidate.patch', 'NOVELTY.json']]
    paths += [C / p for p in ['SCORER.py', 'common.py', 'BASELINE.json', 'libcurrent-main.dylib',
                             'CHARTER.md', 'W003-fast-dynamics/PLAN-FREEZE.json']]
    paths += [M / p for p in reports]
    paths += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            path = Path(by[name][key])
            assert sha(path) == by[name][key + '_sha256']
            paths.append(path)
    for path in [R / 'prepare.py', R / 'run.py', C / 'SCORER.py', C / 'common.py']:
        ast.parse(path.read_text())
    json.dumps(dict(value=True, number=0., nullable=None), allow_nan=False)
    write(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W045', experiment_count=1,
          created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          baseline_commit=baseline['main_commit'],
          hypothesis='W037 Hard/Speed1 modulation-bin error may be reduced by filtering ripple in the existing detector envelope before the parameter-controlled gain law. This does not identify vendor architecture.',
          equations=dict(raw='Original e += (abs(analysis(mid))*detectorScale-e)*(inst>e?attackCoeff:releaseCoeff), unchanged',
                         coefficient='c_b=1-exp(-2*pi*f_b/sr), double; unchanged stored physical band center, no Nyquist remapping',
                         reset='filteredEnergy_b=0 double; original raw energy reset unchanged',
                         update='After raw asymmetric update, z_b += (e_b-z_b)*c_b before gain; replace e_b by z_b in hard, soft and reciprocal terms only',
                         gain='Original law, threshold floor, clamp and float cast unchanged; no gain state, unity snap, FIFO or control staging',
                         public_getter='detectorEnvelopes returns original raw energy unchanged',
                         free_parameters=0, fitted_parameters=0, alternatives=0),
          scope='Only a per-band pre-gain-law detector-envelope pole. Rectifier, raw asymmetric update/tables, curves, gain laws/floor/roots/shelves/master and control mapping unchanged. Threshold/Priority/Knee enter the gain law directly without a new gain smoother; their existing smoothing remains. No W043 post-gain filter or W031 bank.',
          out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=fast,
          target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01, peak_nonincrease_tolerance=1e-8),
          diagnostic_full248=False,
          gates=dict(strict='Every baseline RR AND peak<=1e-4 record remains strict',
                     material='Per-record RR/peak increase <= max(.001,.05*baseline)+1e-10 RR/1e-8 peak',
                     clipping='No increased percase absY>=.989999 with absRef<.9 count; retain legacy .99',
                     means='Initial panel and all complete nested primary ABS/RR/peak means nonincrease within1e-10/1e-10/1e-8',
                     q2='Retain all baseline strict/material/clip/mean protections; inherited E056 fix receives no W045 credit'),
          conditional_extension='Only if target and every initial21 regression gate pass: unchanged candidate all248 with unchanged nested means; seen W037eight spectrum diagnostic using original bins/windows. Full engineering/sanitizers/CPU conditional on science qualification; no fallback/retune.',
          engineering='Before candidate science: expm1 independent coefficients at six rates, independent affine scalar pole versus actual process, direct unchanged gain-law checks through Threshold/Priority/Knee/Speed steps, finite nonnegative convex domain, zero reset, raw getter, neutral and active impulse onset/API0. Verify all21 baseline arrays uint32-exact and full/named scalars before candidate output.',
          processing='Fresh core, original raw128/event bounds/windows/projections. No fitted gain/phase/time, alignment, resampling, extra reset/preroll or clipped omission. One case in memory; discard output after scalar scoring.',
          permissions=dict(reference_calls=0, Git_mutations=0, device_actions=0, production_edits=0, audio_files_created=0),
          all248_data_order_and_group_metadata='Pinned BASELINE.json defines every path/hash/order/group, scored conditionally only',
          builds=[dict(name=name, argv=argv) for name, argv in builds], pins={str(p): sha(p) for p in paths}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'headers', len(prior), flush=True)

if __name__ == '__main__':
    main()
