from pathlib import Path
import ast, datetime, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
M = C.parent
B = M / 'parallel20d'
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(name, value):
    with (R / name).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=SOURCE, text=True).strip() == '24b2344c79671a05df915f083f3846def5ed91bc'
    assert sha(SOURCE / 'include/focus/live_shelf.hpp') == '72bd14d7ca2ac688b800ce3a064942e3bf554b2ec4397d6f7405cc72d9c3654d'
    for p in R.glob('*.py'):
        ast.parse(p.read_text())
    json.dumps({'fixture': 0., 'undefined': None, 'passed': True}, allow_nan=False)
    plain = R / 'source-plain'
    observed = R / 'source-observer'
    shutil.copytree(SOURCE / 'include', plain / 'include')
    shutil.copy2(SOURCE / 'tools/core_stream.cpp', plain / 'core_stream.cpp')
    shutil.copytree(plain, observed)
    h = observed / 'include/focus/dynamics.hpp'
    old = h.read_text()
    declaration = 'extern "C" void w001_observe(double,double,double,double,double,double) noexcept;\n'
    text = old.replace('namespace focus {', declaration + 'namespace focus {', 1)
    needle = '            double output[2];'
    assert text.count(needle) == 1
    text = text.replace(needle, '            w001_observe(input[0],input[1],wet[0],wet[1],gain,blend);\n' + needle)
    h.write_text(text)
    (R / 'observer.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True), text.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    builds = []
    for label, source in [('plain', plain), ('observer', observed)]:
        argv = ['clang++', '-std=c++17', '-O3', '-dynamiclib', '-isysroot', 'SDKROOT',
                '-isystem', 'SDKROOT/usr/include/c++/v1',
                '-I' + str(source / 'include'), str(source / 'core_stream.cpp')]
        if label == 'observer':
            argv.append(str(R / 'observer.cpp'))
        argv += ['-o', str(R / ('lib-' + label + '.dylib'))]
        p = subprocess.run(argv, capture_output=True, text=True)
        (R / (label + '-compile.stdout')).write_text(p.stdout)
        (R / (label + '-compile.stderr')).write_text(p.stderr)
        builds.append(dict(label=label, argv=argv, returncode=p.returncode))
        assert p.returncode == 0, p.stderr
    dump('BUILD.json', dict(complete=True, builds=builds))
    inventory = read(M / 'currentmain224-20261217/CANONICAL224-INVENTORY.json')
    names = ['guard-auto-hard-r088200', 'new-reset08-strong-limiting-mix-output-r96000',
             'fresh-knee09-limiting-mixed-guard-r96000', 'guard-auto-soft-r192000']
    cases = []
    for name in names:
        c = next(x for x in inventory['cases'] if x['name'] == name)
        native_path = B / 'root-native236/cases' / (name + '.json')
        native = read(native_path)
        assert len(native['actual_exposed_controls']) == len(c['controls'])
        cases.append(dict(name=name, rate=c['rate'], frames=c['frames'], bounds=c['bounds'],
                          controls=native['actual_exposed_controls'], original_requested_controls=c['controls'],
                          input=c['input'], reference=c['reference'], windows=c['windows'],
                          native_result=str(native_path), expected_raw_sha256=native['output_raw_sha256']['candidate'],
                          expected_full_metrics=native['records'][0]['candidate'],
                          expected_clipping=native['clipping_candidate']))
    host = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
    scope = B / 'independent-denormal-review/scoped_core.py'
    shim = B / 'independent-denormal-review/libfpcr_scope.dylib'
    pins = {}
    for p in list(plain.rglob('*')) + list(observed.rglob('*')):
        if p.is_file():
            pins[str(p)] = sha(p)
    for p in [Path(__file__).resolve(), R / 'run.py', R / 'observer.cpp', R / 'observer.patch', R / 'BUILD.json',
              R / 'lib-plain.dylib', R / 'lib-observer.dylib', host, scope, shim,
              C / 'CHARTER.md', M / 'currentmain224-20261217/CANONICAL224-INVENTORY.json']:
        pins[str(p)] = sha(p)
    for c in cases:
        for key in ['input', 'reference', 'native_result']:
            pins[c[key]] = sha(c[key])
    dump('PLAN-FREEZE.json', dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         worker='W001', experiment_count=1, new_scientific_outputs_so_far=0,
         hypothesis='Keeping the current pre-final wet waveform, changes confined to positive final gains, wet/dry weighting and a sign-preserving output guard can reproduce IDX Live within the strict waveform target.',
         primary_invariant='For any a>=0,c>=0, a*x+c*w has the common sign whenever dry input x and current wet w have the same sign. A sign-preserving limiter cannot reverse it. Reference magnitude outside that half-line is an irreducible lower bound for all such post-wet-only models, even allowing separate arbitrary coefficients per channel and sample.',
         primary_rejection='Any of the four complete cases has conservative forbidden-sign peak lower bound>1e-4 or relative RMS lower bound>1e-4. Sign counts require |x|,|w|,|reference|>1e-4; lower-bound RMS uses all unambiguous same-sign samples, with float32 reference values and no fitting.',
         secondary_invariant='For the documented wet-only gain / normalized Mix topology a=1-b in[0,1],c=b*g>=0. If w>0, unclipped output>=min(x,0); if w<0, output<=max(x,0); if w==0, output lies between min(x,0),max(x,0). Apply the existing±.99 float32 output bound. This tighter interval is conditional on that topology; do not generalize it to every possible final-stage architecture.',
         no_per_case_fit='Analytic feasible-interval bounds only, no estimated or applied gain/time/phase/offset; no DSP candidate is proposed.',
         masks='All waveform metrics and ceiling counts include every original frame/channel. Inversion and cone diagnostics use explicit masks; diagnostic masks never exclude acceptance samples.',
         diagnostic_inverse='Where abs(reference)<.9 and blend*gain>1e-6, inferred_reference_wet=(reference-(1-blend)*input)/(blend*gain); conditional on identical final gain/blend law, therefore not stand-alone vendor architecture proof.',
         summaries='Complete streams, each original segment/window/projection, first5ms, and fixed20ms bins. Window aliases retained, not counted as independent failures.',
         protocol='Actual native exposed controls; fresh cores; raw128 shortened only at original bounds; SDK FPCR.FZ scope only around foreign processing; no extra reset/priming/alignment/resampling. Observer/plain audio must be uint32-identical and both raw hashes must reproduce original native candidate before interpretation. API latency0.',
         engineering='Observer fixed128x6-double trace; no process allocations. Trace and control-domain sanity, bitexact output, frozen scalars/native hashes, sample counts and independent arithmetic reconstruction checked on all four programs.',
         limits=['Rejecting post-wet-only changes identifies a waveform-transforming/pre-final difference, not a unique defective detector/filter/curve.',
                 'No new reference capture, candidate promotion, audible identity, hardware CPU or device claim.',
                 'Recorded output guard and fitted gain law may not describe every reference interaction; primary sign proof does not depend on their exact magnitudes.'],
         host=str(host), scoped_core_helper=str(scope), fpcr_shim=str(shim), cases=cases, pins=pins))
    print('FROZEN_W001', sha(R / 'PLAN-FREEZE.json'), len(cases))

if __name__ == '__main__':
    main()
