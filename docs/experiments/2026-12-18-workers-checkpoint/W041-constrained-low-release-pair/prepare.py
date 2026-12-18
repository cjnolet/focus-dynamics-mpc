from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, json, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(R))
import common as C
import run as runner
read, sha, dump = C.read, C.sha, C.dump


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    prior = read(ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    shutil.copytree(C.SOURCE/'include', R/'prototype/include')
    original = (R/'prototype/include/focus/dynamics.hpp').read_text()
    assert runner.model_source(original, .5, 1.) == original

    # All positions are fixed before a scientific input/reference is opened.
    design = []
    for beta in [.5, .75, 1.]:
        for gamma in [1., 1.05, 1.1]:
            design.append(dict(trial=len(design), family='cartesian', beta=beta, gamma=gamma))
    for i in range(1, 13):
        design.append(dict(trial=len(design), family='wide_halton', halton_index=i,
                           beta=.5+runner.halton(i, 2), gamma=1.+runner.halton(i, 3)))
    for i in range(1, 13):
        design.append(dict(trial=len(design), family='near_halton', halton_index=i,
                           beta=.5+.25*runner.halton(i, 2), gamma=1.+.1*runner.halton(i, 3)))
    assert len(design) == len(set((d['beta'], d['gamma']) for d in design)) == 33
    assert design[0]['beta'] == .5 and design[0]['gamma'] == 1.

    # Adapt only the generic formula checks in the existing full contract.
    full = (ROOT/'W030-low-frequency-time-exponent/engineering.cpp').read_text()
    full = full.replace('#include "selected_beta.hpp"\nconstexpr double selectedAlpha=1.;', '#include "selected_params.hpp"')
    full = full.replace('std::max(1.f,float(std::pow(500.f/core.frequency[b],selectedBeta)))',
                        'std::min(std::sqrt(500.f/core.frequency[0]),std::max(1.f,float(std::pow(500.f/core.frequency[b],selectedBeta))))')
    old_a = '''const float attack=selectedAlpha==1.?
                    float(1.-std::exp(-1./(double(sr)*ms*.001*double(core.timeFactor[b])))):
                    float(1.-std::exp(-1./(double(sr)*ms*.001*double(core.timeFactor[b])*selectedAlpha)));'''
    new_a = '''const float attack=float(1.-std::exp(-1./(double(sr)*ms*.001*double(core.timeFactor[b]))));'''
    assert full.count(old_a) == 1
    full = full.replace(old_a, new_a).replace('selectedAlpha', 'selectedGamma')
    full = full.replace('const double attackTau=ms*double(core.timeFactor[b])*selectedGamma;',
                        'const double attackTau=ms*double(core.timeFactor[b]);')
    full = full.replace('releaseTau/attackTau-std::max(10.,2.*ms)/ms',
                        'releaseTau/attackTau-selectedGamma*std::max(10.,2.*ms)/ms')
    (R/'engineering.cpp').write_text(full)

    preflight = []
    for beta, gamma in [(.5, 1.), (.5, 2.), (1.5, 1.), (1.5, 2.)]:
        out = R/'preflight'/('b'+str(beta)+'-g'+str(gamma))
        out.mkdir(parents=True)
        shutil.copytree(R/'prototype/include', out/'include')
        header = out/'include/focus/dynamics.hpp'
        header.write_text(runner.model_source(header.read_text(), beta, gamma))
        runner.write_params(out, beta, gamma)
        runner.compile_program(runner.COMPILER+['-O3', '-I'+str(out/'include'), '-I'+str(out), str(R/'minimal.cpp'), '-o', str(out/'minimal')], out/'minimal')
        p = subprocess.run([str(out/'minimal')], capture_output=True, text=True, timeout=120)
        (out/'minimal.stdout').write_text(p.stdout)
        (out/'minimal.stderr').write_text(p.stderr)
        checks = json.loads(p.stdout)
        assert p.returncode == 0 and checks['all_pass']
        preflight.append(dict(beta=beta, gamma=gamma, checks=checks, header_sha256=sha(header)))
    for name in ['prepare.py', 'run.py', 'audit.py', 'finalize.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(scalar=float(np.float64(.5)), flag=True, optional=None), allow_nan=False)
    dump(R/'PREFLIGHT.json', dict(complete=True, passed=True, corner_runs=preflight,
         baseline_source_exact=True, baseline_library_exact=True,
         scientific_reference_outputs_so_far=0, script_parse_and_strict_JSON_pass=True))

    by = {c['name']: c for c in baseline['cases']}
    training = prior['training_cases'][:]
    guard = dict(by['guard-auto-hard-r088200'], reference_format='npy',
                 original_baseline_score=by['guard-auto-hard-r088200']['baseline'])
    training.append(guard)
    train_names = [c['name'] for c in training]
    fast = read(ROOT/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    union = list(dict.fromkeys(baseline['default_panel']+fast))
    panel = [n for n in union if n not in train_names]
    assert len(training) == 5 and len(union) == 21 and len(panel) == 18
    assert len(set(train_names)&set(by)) == 3 and not set(train_names)&set(panel)
    targets = prior['reserved_target_cases']
    assert len(targets) == 2 and set(targets) <= set(panel)
    files = [p for p in R.rglob('*') if p.is_file()]
    files += [ROOT/n for n in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md',
              'W025-common-envelope-time-scale/PLAN-FREEZE.json', 'W025-common-envelope-time-scale/REPORT.md',
              'W033-capped-low-frequency-time/PLAN-FREEZE.json', 'W033-capped-low-frequency-time/RESULT.json',
              'W033-capped-low-frequency-time/REPORT.md', 'W030-low-frequency-time-exponent/engineering.cpp',
              'W003-fast-dynamics/PLAN-FREEZE.json']]
    files += [ROOT.parent/n for n in ['parallel20d/CHARTER.md', 'parallel20d/HARNESS-PREFLIGHT.md']]
    files += [Path(baseline['library']), Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [C.SOURCE/'tests'/n for n in ['live_dynamics.cpp', 'live_controls_observed.cpp', 'live_stability.cpp']]
    pins = {str(p):sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for c in training:
        key = 'reference_raw' if c['reference_format'] == 'raw_float32' else 'reference'
        for k in ['input', key]:
            assert sha(c[k]) == c[k+'_sha256']
            pins[c[k]] = c[k+'_sha256']
    for n in panel:
        for k in ['input', 'reference']:
            c = by[n]
            assert sha(c[k]) == c[k+'_sha256']
            pins[c[k]] = c[k+'_sha256']
    plan = dict(complete=True, worker='W041', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='A capped LF shape plus globally slower release may retain W033 fast-program benefit without its Auto Hard clipping increase. This is one constrained global two-parameter calibration, not33workers.',
        model=dict(parameters=['beta','gamma'], bounds=dict(beta=[.5,1.5],gamma=[1.,2.]), baseline=[.5,1.],
            equation='M=original float sqrt(500.f/frequency[0]); timeFactor=min(M,max(1,float(pow(500.f/f,beta)))); attackTau=Speed*timeFactor; releaseTau=max(10,2*Speed)*timeFactor*gamma.',
            baseline_identity='beta=.5 uses the exact original sqrt assignment (cap is inactive mathematically), gamma1 uses exact original release expression; (.5,1) reuses original source and immutable E056 library.',
            numeric='float500/f base, float timeFactor storage, binary64 exponent/gamma .17g round-trip literals; original binary32 coefficient table and Speed interpolation unchanged.',
            scope='One pair across every band/rate/Knee/signal/control. Only preparation LF shape and release denominator multiply; gamma is OUTSIDE the max10 floor. Attack unchanged except shared LF shape. No selectors/state/FIFO/allocation/latency.',
            static_domain='All fixed16frequencies positive finite, original M>=1; beta[.5,1.5] and cap give1<=timeFactor<=M. gamma[1,2] positive finite gives positive finite tau and0<coefficient<1 across testedrates. Original interpolation remains convex; no stronger arbitrary-overflow input guarantee.'),
        design=design, optimizer=dict(evaluations=33, method='Fixed9Cartesian plus12wideHalton plus12nearHalton; no adaptive positions.',
            order='beta outer [.5,.75,1] x gamma inner[1,1.05,1.1]; then i1..12 base2/base3 fullbounds; then i1..12 beta=.5+.25h2,gamma=1+.1h3.',
            selection='Earliest exact argmin among feasible observed trials only; baselinewinner explicitly no useful improvement; no fallback after reservedoutputs.'),
        training_cases=training, training_objective='Equal-case mean full-stereo relative MSE across5: sum((candidate-reference)^2)/sum(reference^2), binary64 reduction; no omissions, transforms, fit, shifts or alignment.',
        training_feasibility='All5 must be finite. Every original full/named/alias strict pass retained, every material RR/peak gate retained, no per-case increased unexpected clipping at either .989999/.99 withabsRef<.9; nonincreasing across5 primary-full ABS/RR/peak means with1e-10/1e-10/1e-8 tolerances. No objective improvement overrides any veto. Canonical3training-subset means also retained as diagnostics.',
        reserved_panel=panel, reserved_target_cases=targets, removed_canonical_training=[n for n in union if n in train_names],
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease=True),
        gates='Every strict record RR AND peak<=1e-4 retained. RR/peak increases<=max(.001,.05baseline)+1e-10RR/1e-8peak. No increased per-case clipping count at.989999 or.99 withabsRef<.9. All primary/nested means nonincreasing within1e-10ABS/RR,1e-8peak. q2 unchanged/protected. Complete fixed18 reserved even on finite failure; then fullengineering and248 only if useful candidate qualifies.',
        candidate_freeze='Exact selected source/library/coordinates/patch after33training and before any18reservedoutputs.',
        engineering=dict(preflight='Fourboundcorners:6rates16x400tables/domain/finite, neutral input-relative onset/API0; exact baseline source/library. All33trialtraining baseline scalar exactness asserted.',
            before_reserved='Selected minimum/domain/API0 rerun.', conditional='Only after reserved qualification: full table/interpolation/recurrence/variableblocks/reset/Threshold0 plus3Live tests normal+ASanUBSan; then sharedSCORER conditional248.'),
        protocol='Freshcore perstream; originalraw128 shortened onlyat originalbounds; no gain/time/phase fit/resampling/reset/priming/omittedclips. CurrentE056 baseline; sameunscoped CAPI FP context asbaseline. No reference/plugin loads.',
        storage='Readonly existinginputs/references; outputs onecase inmemory then discarded. ScalarJSON/source/patch/libs only; noaudioarrays/corpus.',
        limits=['Seen developmentreferences; no newfreshacceptance.', '33fixedtrials do not establish global optimum.',
                'No actual387/native/ARM/state/UI/hardwareCPU/listening tests.','Root owns independent and freshacceptance; no production/Git/device actions.'],
        pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('W041_FROZEN',sha(R/'PLAN-FREEZE.json'),'trials',len(design),'training',len(training),'reserved',len(panel),flush=True)


if __name__ == '__main__':
    main()
