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
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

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
    edits = [
        ('            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.',
         '            const auto effectiveBandGain=spatialMedianGains(bandGain);\n'
         '            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.'),
        ('                const float ratio=sixthRoot(bandGain[r]/bandGain[edge]);',
         '                const float ratio=sixthRoot(effectiveBandGain[r]/effectiveBandGain[edge]);'),
        ('            wet[0]*=bandGain.back();wet[1]*=bandGain.back();',
         '            wet[0]*=effectiveBandGain.back();wet[1]*=effectiveBandGain.back();'),
        ('    static constexpr float detectorScale=1.00953175f;',
         '''    static std::array<float,bands> spatialMedianGains(const std::array<float,bands>& raw) noexcept {
        auto effective=raw;
        for(std::size_t b=1;b+1<bands;++b)
            effective[b]=std::max(std::min(raw[b-1],raw[b]),std::min(std::max(raw[b-1],raw[b]),raw[b+1]));
        return effective;
    }
    static constexpr float detectorScale=1.00953175f;''')]
    new = old
    for before, after in edits:
        assert new.count(before) == 1, before
        new = new.replace(before, after)
    path.write_text(new)
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp',
        tofile='b/include/focus/dynamics.hpp')))
    # Test-only baseline namespace; all source bytes apart from the namespace declaration persist.
    assert old.count('namespace focus {') == 1
    (R / 'baseline_dynamics_for_test.hpp').write_text(old.replace(
        'namespace focus {', 'namespace baseline_focus { namespace live = focus::live;'))
    reports = [
        'parallel20b/03-gain-ballistics/REPORT.md',
        'workers100e/W003-fast-dynamics/REPORT.md',
        'workers100e/W043-band-gain-ripple-smoothing/REPORT.md',
        'workers100e/W045-detector-envelope-ripple-filter/REPORT.md',
        'workers100e/W048-log-gain-ripple-smoothing/REPORT.md',
        'workers100e/W056-rectifier-notch/REPORT.md',
        'workers100e/W086-detector-bandwidth-calibration/RESULT.json',
        'workers100e/W064-filter-gain-mix/REPORT.md',
        'workers100e/W065-weighted-log-mix/REPORT.md',
        'workers100e/W070-pole-ratio-mix/REPORT.md']
    # Names of earlier Mix studies are verified before the freeze; no prior median trial may be reused.
    query = ['rg', '--files', str(M), '-g', 'REPORT.md', '-g', '*prepare*.py', '-g', '*.patch',
        '-g', '!**/source*/**', '-g', '!**/candidate*/**', '-g', '!**/build/**',
        '-g', '!**/docs/**', '-g', '!**/trials/**', '-g', '!**/sdk/**', '-g', '!**/SDK/**',
        '-g', '!**/*cache*/**', '-g', '!**/archive*/**']
    paths = [Path(p) for p in subprocess.check_output(query, text=True).splitlines()]
    paths = [p for p in paths if not p.is_relative_to(R)]
    median_hits = []
    for p in paths:
        text = p.read_text(errors='replace').lower()
        if any(term in text for term in ['spatialmedian', 'spatial median', 'median(raw', 'median gain', 'median-gain']):
            median_hits.append(dict(path=str(p), sha256=sha(p)))
    assert not median_hits, median_hits
    dump(R / 'NOVELTY.json', dict(complete=True, scoped_report_script_patch_count=len(paths),
        excluded_nested_archives=True, spatial_median_hits=median_hits,
        reviewed_reports={str(M / p): sha(M / p) for p in reports},
        distinction='One same-sample nearest-neighbor median of original float attenuation gains before shelves; edge bands unchanged. No persistent history, coefficient or detector model change. Prior amplitude/log/asymmetric gain poles are temporal; W064/W065/W070 interpolate Mix-dependent values or pole ratios without neighboring rank selection. W086 varies analysis bandwidth. Scan is not a proof against every semantically equivalent historical program.'))
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot',
        'SDKROOT', '-isystem',
        'SDKROOT/usr/include/c++/v1',
        '-I' + str(out / 'include'), '-I' + str(out / 'include/focus')]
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
        'baseline_dynamics_for_test.hpp', 'candidate.patch', 'NOVELTY.json']]
    pins += [C / p for p in ['BASELINE.json', 'SCORER.py', 'common.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
        'W003-fast-dynamics/PLAN-FREEZE.json']]
    pins += [M / p for p in reports]
    pins += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            p = Path(by[name][key]);assert sha(p) == by[name][key + '_sha256'], p;pins.append(p)
    for p in [R / 'prepare.py', R / 'run.py', C / 'SCORER.py', C / 'common.py']:
        ast.parse(p.read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W087', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='Narrow spatial outliers in instantaneous gain contrast may contribute to fast/deep errors; a fixed neighboring-band median may suppress these without temporal smoothing. This is not a proved vendor architecture.',
        equations=dict(raw='All original analysis, detector, gain law, clamp and float raw bandGain[b] remain unchanged.',
            effective='e[0]=raw[0];e[15]=raw[15];e[b]=median(raw[b-1],raw[b],raw[b+1]) for b1..14, all from same sample.',
            median='max(min(a,b),min(max(a,b),c)): comparison selection only, no added arithmetic/rounding.',
            audio='Original float e[r]/e[edge], original SixthRoot, E056 shelves, final e[15] attenuation. All master/clip/Mix/Bypass processing unchanged.',
            getters='detectorEnvelopes,currentBandGains,gainReductionDb keep original raw states/values/clock semantics.',
            reset='No new persistent state, history, smoothing, FIFO, staging or reset logic.',
            fitted_parameters=0, alternatives=0, candidate_count=1),
        scope='Only isolated dynamics.hpp audio gain selection changes. Seven other headers/core transport exact. No MPC/UI/wrapper edits. Future integration must preserve main5315 QuickMatch code; this is research-source-only patch.',
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=fast,
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='fast3 mean full ABS and RR >=1pct lower; peak nonincrease+1e-8',
            strict='Retain every baseline RR AND peak<=1e-4 record',
            material='Every record RR/peak delta<=max(.001,.05*baseline)+1e-10RR/1e-8peak',
            clipping='No per-case increase absY>=.989999 and absRef<.9; retain .99',
            means='Panel and every complete nested mean ABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='Before science:512 triples from8values against independent std::sort exact; endpoints/local bounds;8uniform profiles exact and monotonic/static profiles invariant. Six rates8/44.1/48/88.2/96/192k,2048 actual single samples perrate: raw getters bitexact to namespace-only baseline; effective selection/audio route independently sorted and replayed with prior shelves, exact branch arithmetic. Finite domain,1/37/128 block exact and reset replay1536 procedural frames perrate; neutral exact pass-through and active onset17/API0. No new dynamic numeric approximation, so selection/uniform/unchanged states exact; scalar means audit budgets1e-14ABS/RR/1e-12peak.',
        conditional_extension='Full248 only if initial21 all gates and fast3 target pass; stop after veto without fallback or extended ARM/native validation. Root owns fresh/native387/ARM/state/UI/CPU acceptance.',
        processing='Fresh core/raw128 original bounds/windows, one stream in memory then discard; no alignment/gain/time/phase fit/resampling/extra reset/preroll/clipped omission.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, audio_files_created=0),
        builds=[dict(name=name, argv=argv) for name, argv in builds], pins={str(p): sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'novelty_files', len(paths), flush=True)

if __name__ == '__main__':
    main()
