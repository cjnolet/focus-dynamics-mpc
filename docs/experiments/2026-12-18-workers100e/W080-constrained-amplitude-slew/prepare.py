from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, concurrent.futures, datetime, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
W78 = C / 'W078-curve-amplitude-slew'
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
    prior = read(W78 / 'PLAN-FREEZE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    for p in R.glob('*.py'):
        ast.parse(p.read_text())
    json.dumps(dict(finite=0., undefined=None), allow_nan=False)
    panel = prior['panel']
    reserved = [c['name'] for c in baseline['cases'] if c['name'] not in panel]
    assert len(panel) == 24 and len(reserved) == 224
    train_groups = {'training_panel': panel}
    for name, cases in baseline['groups'].items():
        projected = [n for n in panel if n in cases]
        if projected:
            train_groups[name + '_training_intersection'] = projected
    host = (SOURCE / 'tools/core_stream.cpp').read_text()
    for prefix in ['void* focus_', 'void focus_', 'int focus_']:
        host = host.replace(prefix, '__attribute__((visibility("default"))) ' + prefix)
    assert host.count('__attribute__((visibility("default")))') == 5
    base_header = (SOURCE / 'include/focus/dynamics.hpp').read_text()
    w78_header = (W78 / 'candidate/include/focus/dynamics.hpp').read_text()
    rate_line = 'curveAmplitudeStep=(std::pow(10.,18./20.)-std::pow(10.,-18./20.))/(.020*double(sr));'
    assert w78_header.count(rate_line) == 1
    compiler = ['/usr/bin/clang++', '-std=c++17', '-O3', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                '-isysroot', 'SDKROOT', '-isystem',
                'SDKROOT/usr/include/c++/v1']
    trials = []
    for k in range(17):
        trials.append(dict(id='k%02d' % k, k=k, alpha=2.**(-2.+k/4.), exponent=-2.+k/4.))
    trials.append(dict(id='infinity', k=None, alpha=None, exponent=None, exact_E056_control=True))
    builds = []
    for trial in trials:
        dest = R / 'trials' / trial['id']
        (dest / 'source/include/focus').mkdir(parents=True)
        (dest / 'source/tools').mkdir()
        for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
            shutil.copyfile(p, dest / 'source/include/focus' / p.name)
        source = base_header if trial['alpha'] is None else w78_header.replace(rate_line,
            'curveAmplitudeStep=' + trial['alpha'].hex() + '*(std::pow(10.,18./20.)-std::pow(10.,-18./20.))/(.020*double(sr));')
        (dest / 'source/include/focus/dynamics.hpp').write_text(source)
        (dest / 'source/tools/core_stream.cpp').write_text(host)
        (dest / 'candidate.patch').write_text(''.join(difflib.unified_diff(base_header.splitlines(True), source.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
        trial['library'] = str(dest / 'library.dylib')
        trial['source'] = str(dest / 'source')
        flags = compiler + ['-I' + str(dest / 'source/include')]
        builds.append(dict(id=trial['id'] + '-library', argv=flags + ['-dynamiclib', str(dest / 'source/tools/core_stream.cpp'), '-o', trial['library']]))
        if trial['alpha'] is not None:
            shutil.copyfile(W78 / 'minimal.cpp', dest / 'minimal.cpp')
            builds.append(dict(id=trial['id'] + '-minimal', argv=flags + [str(dest / 'minimal.cpp'), '-o', str(dest / 'minimal')]))
    def build(row):
        assert shutil.disk_usage(R).free >= 4 * 1024**3
        p = subprocess.run(row['argv'], text=True, capture_output=True)
        (R / (row['id'] + '-compile.stdout')).write_text(p.stdout)
        (R / (row['id'] + '-compile.stderr')).write_text(p.stderr)
        assert p.returncode == 0, (row['id'], p.stderr)
        return row['id']
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(build, builds))
    exports = []
    for trial in trials:
        p = subprocess.run(['/usr/bin/nm', '-gU', trial['library']], text=True, capture_output=True)
        assert p.returncode == 0
        names = [line.split()[-1] for line in p.stdout.splitlines() if line.split()]
        expected = ['_focus_core_free', '_focus_core_latency', '_focus_core_new', '_focus_core_process', '_focus_core_reset']
        assert sorted(names) == expected, (trial['id'], names)
        exports.append(dict(id=trial['id'], exports=names, no_CXX_exports=True))
        (R / 'trials' / trial['id'] / 'nm-exports.txt').write_text(p.stdout)
    dump(R / 'SYMBOL-ISOLATION.json', dict(complete=True, hidden_CXX=True, CABI_default_visibility=True, modules=exports))
    paths = [p for p in R.rglob('*') if p.is_file()]
    paths += [C / p for p in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md', 'DISPATCH-NOTES.md']]
    paths += [W78 / p for p in ['PLAN-FREEZE.json', 'RESULT.json', 'REPORT.md', 'candidate.patch', 'minimal.cpp']]
    paths += [C / 'W076-discrete-curve-snap/REPORT.md', C / 'W057-qm-unused-loss-optimization/REPORT.md']
    paths += [Path(p) for p in baseline['source_pins']]
    paths.append(Path(baseline['library']))
    for case in baseline['cases']:
        for role in ['input', 'reference', 'baseline_output']:
            p = Path(case[role])
            assert sha(p) == case[role + '_sha256'], (case['name'], role)
            paths.append(p)
    plan = dict(complete=True, worker='W080', experiment_count=1, calibration_trials=17, control_trials=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), before_any_candidate_outputs=True,
        baseline_commit=baseline['main_commit'], model='Exactly W078 amplitude-coordinate constant slew, multiplied by one GLOBAL alpha. Original float targets, first snap, exact endpoint, state and all other equations unchanged.',
        rate='alpha*(10^(18/20)-10^(-18/20))/(.020*sr)', trials=trials, panel=panel,
        target_cases=prior['target_cases'], target=prior['target'], training_nested_groups=train_groups,
        reserved_unscored_candidate_cases=reserved, gates=prior['gates'],
        optimizer=dict(budget=17, order=[t['id'] for t in trials if t['alpha'] is not None],
            feasible='Every finite/minimal engineering check AND >=1% target ABS/RR improvement and nonincreasing target peak AND zero train strict/material/clip failures AND nonincreasing training-panel and ALL nonempty root-group train-intersection ABS/RR/peak means with unchanged tolerances.',
            objective='Minimize 3-target primary-full macro mean absolute_rms among FEASIBLE finite alphas only; exact ties choose earliest k. Infeasible trial never considered even if better objective.',
            no_feasible='REJECT, no fallback; no reserved candidate output evaluation.',
            protection='Selection recomputes every gate from saved all24 scalar records, checks plan/trial pins, forbids unplanned trial IDs and cannot access reserved candidate outputs. Freeze selected exact source/library/hash before full248.',
            no_case_specific_rates=True, no_post_outcome_model_change=True),
        baseline_control='alpha infinity is exact unmodified E056 source, compiled hidden-symbol CAPI. Before finite scoring, all248 outputs must be bitexact to saved E056 and all scalar metadata exactly reproduced.',
        alpha1_control='Finite alpha1 output hashes/scalars must exactly match frozen W078 on all24 training cases.',
        engineering='Per finite alpha: W078 independent operation-count closed-form budget; six-rate finite/rate/noovershoot/snap/endpoints/reset/retarget/domain/onset; independent Decimal80 rate oracle. Static36/blocks18/reset12 comparisons before science. Avoid false floating point exactness for recurrence oracle.',
        full_extension='ONLY selected feasible candidate frozen source/library/patch/hash; shared unchanged SCORER all248 with all original nested groups. Others never score reserved224. Root owns prospective fresh/native387/ARM/state/latency review.',
        processing='Fresh core/stream, original raw128 calls shortened only at original bounds. Original controls/windows/aliases and zero flags. Casewise arrays immediately discarded; scalar-only retention. No fit/alignment/priming/resampling/FIFO.',
        permissions=dict(no_Waves=True, no_Git=True, no_production_edits=True, no_device=True, no_subagents=True, max_jobs=2, free_guard_bytes=4*1024**3, candidate_audio_saved=0),
        builds=builds, pins={str(p): sha(p) for p in paths})
    dump(R / 'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'finite', 17, 'control', 1, 'train', len(panel), 'reserved', len(reserved), flush=True)

if __name__ == '__main__':
    main()
