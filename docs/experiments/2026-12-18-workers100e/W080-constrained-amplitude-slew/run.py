from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse, ast, concurrent.futures, ctypes, json, os, shutil, subprocess
from decimal import Decimal, localcontext
import numpy as np
R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import *
ENG = module(C / 'W078-curve-amplitude-slew/run.py', '_w080_w078_engineering')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')

def check_pins(plan):
    for p, h in plan['pins'].items():
        assert sha(p) == h, p

def gate_rows(rows, plan, minimal_pass):
    assert list(rows) == plan['panel']
    strict = []; material = []; clips = []
    for name, row in rows.items():
        checks = compare(row['baseline'], row['candidate'], name)
        assert checks == row['checks']
        strict += checks['strict_losses']; material += checks['material_regressions']; clips += checks['clipping_count_increases']
    tm = means(rows, plan['target_cases'])
    t = plan['target']
    primary = (tm['candidate']['absolute_rms'] <= tm['baseline']['absolute_rms'] * (1.-t['min_absolute_rms_fraction'])
        and tm['candidate']['relative_rms'] <= tm['baseline']['relative_rms'] * (1.-t['min_relative_rms_fraction']) + 1e-10
        and tm['candidate']['peak_error'] <= tm['baseline']['peak_error'] + 1e-8)
    nested = {k: means(rows, ns) for k, ns in plan['training_nested_groups'].items()}
    means_ok = all(means_pass(m) for m in nested.values())
    eligible = bool(minimal_pass and primary and not(strict or material or clips) and means_ok)
    return dict(feasible=eligible, engineering_pass=minimal_pass, primary_target_pass=bool(primary),
        nested_means_pass=means_ok, strict_losses=strict, material_regressions=material,
        clipping_count_increases=clips, target_means=tm, training_nested_means=nested,
        objective_target_absolute_rms=tm['candidate']['absolute_rms'])

def control(plan, baseline):
    check_pins(plan)
    out = R / 'infinity-control'; out.mkdir()
    H = module(HOST, '_w080_infinity_host')
    trial = next(t for t in plan['trials'] if t['id'] == 'infinity')
    records = []
    for case in baseline['cases']:
        assert shutil.disk_usage(R).free >= 4 * 1024**3
        x = np.load(case['input'], allow_pickle=False)
        ref = np.load(case['reference'], allow_pickle=False)
        saved = np.load(case['baseline_output'], allow_pickle=False)
        y, lat = render(H.Core, Path(trial['library']), case, x)
        assert np.array_equal(y.view(np.uint32), saved.view(np.uint32)), case['name']
        actual = score(y, ref, case)
        assert actual == case['baseline'], case['name']
        records.append(dict(case=case['name'], audio_bitexact=True, all_scalar_metadata_exact=True,
            records=len(actual['records']), latency_readbacks=lat, output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest()))
        del x, ref, saved, y
        if len(records) % 32 == 0:
            print('CONTROL', len(records), flush=True)
    dump(out / 'RESULT.json', dict(complete=True, all_pass=True, cases=records, coverage=len(records),
        exact_source_E056=True, library_sha256=sha(trial['library']), candidate_audio_saved=0))

def trial_run(trial_id):
    plan = read(R / 'PLAN-FREEZE.json')
    trial = next(t for t in plan['trials'] if t['id'] == trial_id)
    assert trial['alpha'] is not None
    assert read(R / 'infinity-control/RESULT.json')['all_pass']
    # Coordinator verified every immutable pin; each job verifies its own executable/source pins.
    for p, h in plan['pins'].items():
        if str(R / 'trials' / trial_id) in p or p.endswith(('common.py', 'BASELINE.json', '/run.py')):
            assert sha(p) == h, p
    dest = R / 'trials' / trial_id
    assert not (dest / 'RESULT.json').exists()
    process = subprocess.run([str(dest / 'minimal')], capture_output=True, text=True)
    (dest / 'minimal.stdout').write_text(process.stdout)
    (dest / 'minimal.stderr').write_text(process.stderr)
    assert process.returncode == 0, process.stdout + process.stderr
    minimal = json.loads(process.stdout)
    checks = []
    with localcontext() as ctx:
        ctx.prec = 80
        span = Decimal(10)**(Decimal(18)/20)-Decimal(10)**(-Decimal(18)/20)
        alpha = Decimal.from_float(trial['alpha'])
        for row in minimal['steps']:
            oracle = alpha*span/(Decimal('.020')*Decimal(row['rate']))
            error = abs(Decimal.from_float(row['amplitude_step'])-oracle)/oracle
            assert error <= Decimal('1.2e-15'), (row, error)
            checks.append(dict(rate=row['rate'], scenario=row['scenario'], relative_error=float(error)))
    minimal['independent_decimal80_rate_checks'] = checks
    dump(dest / 'MINIMAL-ENGINEERING.json', minimal)
    baseline = read(C / 'BASELINE.json'); by = {c['name']:c for c in baseline['cases']}
    H = module(HOST, '_w080_trial_host')
    eng = ENG.engineering(H.Core, Path(next(t['library'] for t in plan['trials'] if t['id']=='infinity')), Path(trial['library']))
    dump(dest / 'STATIC-BLOCK-RESET.json', eng)
    (dest / 'cases').mkdir()
    rows = {}
    for name in plan['panel']:
        assert shutil.disk_usage(R).free >= 4 * 1024**3
        case = by[name]
        x = np.load(case['input'], allow_pickle=False)
        ref = np.load(case['reference'], allow_pickle=False)
        y, lat = render(H.Core, Path(trial['library']), case, x)
        assert np.isfinite(y).all(), name
        new = score(y, ref, case)
        row = dict(case=name, baseline=case['baseline'], candidate=new, checks=compare(case['baseline'],new,name),
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), latency_readbacks=lat, candidate_audio_discarded=True)
        if trial['alpha'] == 1.:
            prior = read(C / 'W078-curve-amplitude-slew/science/cases' / (name+'.json'))
            assert row['output_raw_sha256'] == prior['output_raw_sha256'], name
            assert new == prior['candidate'], name
            row['W078_alpha1_exact'] = True
        rows[name] = row
        dump(dest / 'cases' / (name+'.json'), row)
        del x, ref, y
    result = gate_rows(rows, plan, bool(minimal['all_pass'] and eng['all_pass']))
    result.update(complete=True, id=trial_id, alpha=trial['alpha'], cases=len(rows),
        plan_sha256=sha(R/'PLAN-FREEZE.json'), library_sha256=sha(trial['library']),
        case_pins={name:sha(dest/'cases'/(name+'.json')) for name in rows}, candidate_audio_saved=0)
    dump(dest / 'RESULT.json', result)
    print('TRIAL', trial_id, 'alpha', trial['alpha'], 'feasible', result['feasible'],
        'strict', len(result['strict_losses']), 'material', len(result['material_regressions']),
        'objective', result['objective_target_absolute_rms'], flush=True)

def train(plan):
    check_pins(plan)
    assert read(R / 'infinity-control/RESULT.json')['coverage'] == 248
    trial_ids = plan['optimizer']['order']
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    def job(trial_id):
        p = subprocess.run([sys.executable, str(R/'run.py'), '--trial', trial_id], capture_output=True, text=True, env=env)
        (R / 'trials' / trial_id / 'run.stdout').write_text(p.stdout)
        (R / 'trials' / trial_id / 'run.stderr').write_text(p.stderr)
        print(p.stdout.strip(), flush=True)
        assert p.returncode == 0, (trial_id, p.stderr)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(job, trial_ids))

def select(plan):
    check_pins(plan)
    rows = []
    for trial_id in plan['optimizer']['order']:
        dest = R/'trials'/trial_id
        result = read(dest/'RESULT.json')
        saved = {}
        for name in plan['panel']:
            assert sha(dest/'cases'/(name+'.json')) == result['case_pins'][name]
            saved[name] = read(dest/'cases'/(name+'.json'))
        actual = gate_rows(saved, plan, bool(read(dest/'MINIMAL-ENGINEERING.json')['all_pass'] and read(dest/'STATIC-BLOCK-RESET.json')['all_pass']))
        for k,v in actual.items():
            assert result[k] == v, (trial_id,k)
        rows.append(dict(id=trial_id, alpha=result['alpha'], feasible=actual['feasible'],
            objective=actual['objective_target_absolute_rms'], result_sha256=sha(dest/'RESULT.json'),
            strict_losses=len(actual['strict_losses']), material_regressions=len(actual['material_regressions']),
            clipping_count_increases=len(actual['clipping_count_increases']), primary_target_pass=actual['primary_target_pass'],
            nested_means_pass=actual['nested_means_pass'], target_means=actual['target_means']))
    feasible = [t for t in rows if t['feasible']]
    winner = min(feasible, key=lambda t:(t['objective'], plan['optimizer']['order'].index(t['id']))) if feasible else None
    # The protected selection consumes scalar training files only, never a reserved candidate output.
    assert not (R/'full248').exists()
    selected = dict(complete=True, plan_sha256=sha(R/'PLAN-FREEZE.json'), before_any_reserved_candidate_outputs=True,
        trials=rows, feasible_count=len(feasible), selected=winner, no_fallback=True, control_sha256=sha(R/'infinity-control/RESULT.json'))
    if winner:
        src = R/'trials'/winner['id']
        shutil.copytree(src/'source', R/'selected/source')
        shutil.copyfile(src/'library.dylib', R/'selected/library.dylib')
        shutil.copyfile(src/'candidate.patch', R/'best.patch')
        selected['selected_pins'] = {str(p):sha(p) for p in (R/'selected').rglob('*') if p.is_file()}
        selected['selected_pins'][str(R/'best.patch')] = sha(R/'best.patch')
        fp = dict(complete=True, out=str(R/'full248'), library=str(R/'selected/library.dylib'), panel=plan['panel'],
            target_cases=plan['target_cases'], target=plan['target'], diagnostic_full248=False,
            pins={str(R/'PLAN-FREEZE.json'):sha(R/'PLAN-FREEZE.json'), **selected['selected_pins']})
        dump(R/'FULL248-PLAN.json', fp)
        selected['full248_plan_sha256'] = sha(R/'FULL248-PLAN.json')
    dump(R/'SELECTION-FREEZE.json', selected)
    print('SELECTED', winner, flush=True)

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('stage', nargs='?', choices=['control','train','select','full'])
    parser.add_argument('--trial'); args=parser.parse_args()
    if args.trial:
        trial_run(args.trial); return
    plan=read(R/'PLAN-FREEZE.json')
    if args.stage=='control': control(plan, read(C/'BASELINE.json'))
    elif args.stage=='train': train(plan)
    elif args.stage=='select': select(plan)
    elif args.stage=='full':
        frozen=read(R/'SELECTION-FREEZE.json'); assert frozen['selected']
        assert sha(R/'FULL248-PLAN.json') == frozen['full248_plan_sha256']
        import SCORER
        SCORER.execute(R/'FULL248-PLAN.json')

if __name__=='__main__':
    ast.parse(Path(__file__).read_text()); main()
