from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, re, shutil, subprocess

R = Path(__file__).resolve().parent
B = R.parent
W26 = B/'W026-qm-clipped-counterfactual-bank'
W28 = B/'W028-qm-bank-error-decomposition'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    for name in ['prepare.py', 'run.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(numeric=1., undefined=None, finite=True), allow_nan=False)
    p26, p28 = read(W26/'PLAN-FREEZE.json'), read(W28/'PLAN-FREEZE.json')
    for path, expected in p26['pins'].items():
        assert sha(path) == expected, path
    assert read(W26/'INDEPENDENT-SCALAR-AUDIT.json')['all_pass']
    assert read(W28/'RESULT.json')['gates']['every_exact_recent_EMA_abs_db_le_0p1']
    shutil.copytree(W26/'candidate/include', R/'candidate/include')
    original = (W26/'candidate/include/focus/dynamics.hpp').read_text()
    candidate = original
    replacements = {'virtualNodes=33':'virtualNodes=65', 'double(j)/32.':'double(j)/64.',
        'double(j+1)/32.':'double(j+1)/64.', '(analytic+30.)*32./54.':'(analytic+30.)*64./54.',
        'std::size_t(31)':'std::size_t(63)'}
    expected_counts = [1, 2, 1, 1, 1]
    for (old, new), count in zip(replacements.items(), expected_counts):
        assert candidate.count(old) == count, old
        candidate = candidate.replace(old, new)
    (R/'candidate/include/focus/dynamics.hpp').write_text(candidate)
    (R/'density-only.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    main_header = Path(read(B/'BASELINE.json')['source'])/'include/focus/dynamics.hpp'
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(main_header.read_text().splitlines(True), candidate.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    host = (W26/'host.cpp').read_text()
    start = host.index('extern "C" void review_bank')
    prefix, access = host[:start], host[start:]
    access = access.replace('j<33', 'j<65').replace('out[33+j]', 'out[65+j]').replace('out[66+j]', 'out[130+j]').replace('out[99+j]', 'out[195+j]')
    (R/'host.cpp').write_text(prefix+access)
    shutil.copyfile(W28/'observer.cpp', R/'observer.cpp')
    shutil.copyfile(W26/'scope.cpp', R/'scope.cpp')
    # Same independent constant-Output oracle, guards, allocations/reset/blocks,
    # and benchmark; only its fixed node dimensions and grid denominator change.
    eng = (W26/'engineering.cpp').read_text()
    eng = re.sub(r'\b33\b', '65', eng).replace('/32.', '/64.')
    (R/'engineering.cpp').write_text(eng)
    flags = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']
    commands = [('library', flags+['-O3', '-dynamiclib', '-DQM_COVARIANCE=1', '-I'+str(R/'candidate/include'), str(R/'host.cpp'), '-o', str(R/'candidate/library.dylib')]),
        ('observer', flags+['-O3', '-dynamiclib', '-I'+str(R/'candidate/include'), str(R/'observer.cpp'), '-o', str(R/'observer.dylib')]),
        ('scope', flags+['-O3', '-dynamiclib', str(R/'scope.cpp'), '-o', str(R/'scope.dylib')])]
    for sanitized in [False, True]:
        name = 'engineering-sanitized' if sanitized else 'engineering'
        opts = ['-O1', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else ['-O3']
        commands.append((name, flags+opts+['-I'+str(R/'candidate/include'), str(R/'engineering.cpp'), str(W26/(name+'-oracle.o')), str(W26/(name+'-baseline.o')), '-o', str(R/name)]))
    builds = []
    for name, argv in commands:
        result = subprocess.run(argv, capture_output=True, text=True)
        (R/(name+'-compile.stdout')).write_text(result.stdout)
        (R/(name+'-compile.stderr')).write_text(result.stderr)
        builds.append(dict(name=name, argv=argv, returncode=result.returncode))
        assert result.returncode == 0, result.stderr
    dump(R/'BUILD.json', dict(complete=True, before_processing=True, commands=builds))
    models = dict(W026_33=p26['models']['W026_bank'] | dict(nodes=33, observer=str(W28/'observer.dylib')),
        W031_65=dict(source=str(R/'candidate'), library=str(R/'candidate/library.dylib'),
            library_sha256=sha(R/'candidate/library.dylib'), nodes=65, observer=str(R/'observer.dylib')))
    kink = []
    for rate in [48000, 96000]:
        for level in [.88, .90, .92, .94]:
            for threshold in [-1.6, -2.4]:
                kink.append(dict(id=f'kink-r{rate}-dc{int(round(level*100))}-t{int(round(-threshold*10))}',
                    rate=rate, frames=11*rate, signal='constant_stereo_mid_DC', level=level,
                    controls=[0., threshold, 0., 18., 10., 0., 0., 0., 100., 1000., 0., 0.], parameter_events=[]))
    assert len(kink) == 16
    known = p26['initial_cases']['known40']
    strong = p26['initial_cases']['strong']
    unused = dict(out=str(R/'nonclick248'), library=models['W031_65']['library'],
        panel=read(B/'BASELINE.json')['default_panel'], target_cases=read(B/'BASELINE.json')['default_panel'],
        target=dict(min_absolute_rms_fraction=0., min_relative_rms_fraction=0.), diagnostic_full248=True,
        pins={models['W031_65']['library']:models['W031_65']['library_sha256']})
    dump(R/'NONCLICK-PLAN.json', unused)
    paths = [R/n for n in ['prepare.py', 'run.py', 'host.cpp', 'observer.cpp', 'observer.dylib', 'scope.cpp', 'scope.dylib', 'engineering.cpp', 'engineering', 'engineering-sanitized', 'candidate.patch', 'density-only.patch', 'BUILD.json', 'NONCLICK-PLAN.json']]
    for lane, names in [(W26, ['PLAN-FREEZE.json', 'RESULT.json', 'FUNCTIONAL-RESULT.json', 'INDEPENDENT-SCALAR-AUDIT.json', 'REPORT.md', 'run.py', 'engineering.cpp', 'decimal-fixtures.txt', 'engineering-oracle.o', 'engineering-baseline.o', 'engineering-sanitized-oracle.o', 'engineering-sanitized-baseline.o']),
        (W28, ['PLAN-FREEZE.json', 'RESULT.json', 'REPORT.md', 'run.py', 'observer.cpp']),
        (B/'W023-quickmatch-limiting-witness', ['PLAN-FREEZE.json', 'run.py']),
        (B/'W008-quickmatch-signbit', ['PLAN-FREEZE.json', 'FUNCTIONAL-RESULT.json'])]:
        paths.extend(lane/n for n in names)
    paths.extend([B/'CHARTER.md', B/'BASELINE.json', B/'SCORER.py', B/'common.py'])
    paths.extend(B.parent/'parallel20d'/n for n in ['CHARTER.md', 'HARNESS-PREFLIGHT.md'])
    for model in models.values():
        paths.extend([Path(model['library']), Path(model['observer'])])
        paths.extend(sorted((Path(model['source'])/'include').rglob('*.hpp')))
    for case in strong:
        paths.append(W26/'functional-cases'/(case['id']+'.json'))
    for case in known:
        assert sha(case['input']) == case['input_sha256']
        paths.extend([Path(case['input']), W26/'functional-cases'/(case['id']+'.json')])
    pins = {str(path.resolve()):sha(path) for path in paths}
    plan = dict(complete=True, worker='W031', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), before_any_W031_scientific_outputs=True,
        new_model_count=1, models=models, cases=dict(kink16=kink, strong8=strong, known40=known),
        hypothesis='65 narrower fixed cells avoid some clip kinks straddled by33 nodes, improving exact past300ms input/output counterfactual matching on a new fixedDC panel.',
        motivation='At MIDDC.90/HardThreshold-1.6/Manual/Mix100/Speed10 the analytic q0 is expected near1.092. A33-node bracket .375/2.0625dB can straddle clipping although q0 is unclipped. Narrower65 cells can avoid the kink; not a guarantee.',
        equations=p26['equations'] | dict(grid='65 fixed G_j=-30+54*j/64dB, otherwise EXACT W026 algorithm; array dimensions65, interval floor((analytic+30)*64/54) clamped0..63. No other equation/branchthreshold/window changes.'),
        primary_objective='Recent A/B level: exact300ms PAST EMA counterfactual input/output at selected float32 Output, abs10log10(Pout/Pin)<=0.1dB at first and third clicks.',
        original_future_gate='W026 future first/third0.1dB REJECTION remains separate and must be reported. Passing recent objective does not waive it or imply future/content guarantee.',
        order='New16 DC both models complete before deciding further work; if new16 gate passes then8W023strong exactpast plus40W008 quiet/diagnostics. Run normal/sanitized engineering,248unusedhashes and CPUbenchmark ONLY after functional gates pass.',
        gates=dict(kink16='All16 new65 recentfirst/third<=.1dB AND at leastone33 first/third failure corrected.',
            strong8='All8 new65 recentfirst/third<=.1dB; report all24recent/futureerrors and clippingcounts for both fixedmodels.',
            quiet40='Preserve all32quiet stationary first/third FUTURE .1dBpasses, no absoluteerror degradation>.02dB versusW026/W008. Retain8diagnostics separately, all futureerrors and clippingcounts.',
            engineering='Conditional: normal+ASanUBSan fixed65bank constantOutputoracle <=1e-7 power and normalizedloss;675analyticfixtures;7guards;6blockpairs/PSD/reset;0process/click/resetallocs;API0. Existing W026engineering oracle code only dimensional65/64adapted.',
            unused248='Conditional: Every candidate fullstream output rawSHA256 equals current E056 baseline hash, noQuickMatch calls.',
            cpu='Conditional5trial localMac E056/candidate benchmark; report median/range, noMPC guarantee.'),
        protocol=dict(clicks_seconds=[5,7,9], original_future_windows_seconds=[[6,7],[8,9],[10,11]], warm_window_seconds=[4,5],
            constant_replay='Exact W028: fresh focus_core_new for each selectedfloat32Output, CONSTANT Output fromframe0, originalothercontrols/events,20ms resetgain1, samepastprefix stoppingbeforeclick, raw128shortenedonlyoriginalcontrolbounds. Independent rawfloat300ms meter, corestats and independent reviewAPI bitparity. No gainfit/alignment/priming.',
            future='Exact readonly W026 render helper, dynamic host bankdimensions only; all clippedsamples retained.',
            storage='Generate oneDC/strong input in memory percase, neverwrite audio. Known inputs read-only mmap. Only128frame outputbuffers, hashes/scalarJSON; discardinput eachcase. No outputcorpus.',
            comparison='Both unchanged33 andnew65 run on all16newDC; old strong/quiet33 complete results reused only if exact candidate-independent existingpins; recentstrong freshreplays validate originalcommands.'),
        forbidden='No retuning65, interpolation,window,branchthreshold afteroutputs. NoWaves/reference/Git/device/production/UIedits. No additional models. No sourcepromotion byworker.',
        pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('W031_FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)

if __name__ == '__main__':
    main()
