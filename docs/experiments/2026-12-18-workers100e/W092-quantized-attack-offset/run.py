from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import decimal
import hashlib
import json
import math
import shutil
import subprocess
import traceback

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
from common import compare, dump, means, means_pass, module, np, read, render, score, sha

KEYS = ['absolute_rms', 'relative_rms', 'peak_error']

def engineering(trial):
    folder = R/'trials'/trial['name']
    p = subprocess.run([str(folder/'engineering')], capture_output=True, text=True, timeout=180)
    (folder/'engineering.stdout').write_text(p.stdout)
    (folder/'engineering.stderr').write_text(p.stderr)
    data = json.loads(p.stdout)
    assert p.returncode == 0 and data['all_pass'], ('ENGINEERING_VETO', trial['name'])
    checks = []
    if trial['delta_ms'] >= 0:
        with decimal.localcontext() as ctx:
            ctx.prec = 80
            D = decimal.Decimal
            for row in data['sparse']:
                tau = (D(row['q'])+D.from_float(trial['delta_ms'])) * D('.001') * D.from_float(row['factor'])
                exact = D(1) - (-D(1)/(D(row['rate'])*tau)).exp()
                c = np.float32(row['coefficient'])
                ulp = float(np.nextafter(c, np.float32(math.inf))-c)
                error = abs(D.from_float(float(c))-exact)
                bound = D('.501')*D.from_float(ulp) + D('4e-16')
                checks.append(dict(rate=row['rate'], speed=row['speed'], band=row['band'],
                                   absolute_error=float(error), float_ulp_error=float(error/D.from_float(ulp)),
                                   bound=float(bound), pass_gate=bool(error <= bound)))
    data['decimal80'] = dict(checks=checks, all_pass=all(v['pass_gate'] for v in checks),
                             note='Exact binary32 timeFactor and fixed rational delta; E056 interpolated control checked by exact C++ expressions only.')
    data['all_pass'] = bool(data['all_pass'] and data['decimal80']['all_pass'])
    dump(folder/'ENGINEERING.json', data)
    assert data['all_pass'], ('DECIMAL_VETO', trial['name'])
    return {k: v for k, v in data.items() if k not in ['sparse', 'decimal80']} | dict(decimal_checks=len(checks))

def main():
    plan = read(R/'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    cases = {c['name']: c for c in baseline['cases']}
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w092_host')
    engineering_rows = [dict(name=t['name'], **engineering(t)) for t in plan['trials']]
    dump(R/'ENGINEERING.json', dict(complete=True, all_pass=True, arms=engineering_rows))
    groups = dict(primary_speed26=plan['primary_speed26'], primary_fast3=plan['primary_fast3'],
                  default19=plan['default19'], train46=plan['train46'])
    groups.update({'root_intersection_'+k: v for k, v in plan['root_group_intersections'].items()})
    trials = []
    identity = []
    baseline_hashes = {}
    for t in plan['trials']:
        folder = R/'trials'/t['name']
        (folder/'cases').mkdir()
        rows, strict, material, clips, invalid, positive = {}, [], [], [], [], []
        for name in plan['train46']:
            assert shutil.disk_usage(R).free >= 4*1024**3
            c = cases[name]
            for k in ['input', 'reference']:
                assert sha(c[k]) == c[k+'_sha256'], (name, k)
            x = np.load(c['input'], allow_pickle=False)
            ref = np.load(c['reference'], allow_pickle=False)
            y, latency = render(H.Core, t['library'], c, x)
            raw_hash = hashlib.sha256(y.tobytes()).hexdigest()
            finite = bool(np.isfinite(y).all())
            assert finite, ('NONFINITE_EARLY_VETO', t['name'], name)
            new = score(y, ref, c)
            if t['name'] == 'E056':
                expected = np.load(c['baseline_output'], allow_pickle=False)
                exact = bool(np.array_equal(y.view(np.uint32), expected.view(np.uint32)))
                identity.append(dict(arm='E056', case=name, uint32_exact=exact, scalar_exact=new == c['baseline']))
                assert exact and new == c['baseline'], ('BASELINE_IDENTITY_VETO', name)
                baseline_hashes[name] = raw_hash
                del expected
            elif t['name'] == 'D00':
                old_path = ROOT/'W089-rounded-attack-e056/run/cases'/(name+'.json')
                if old_path.exists():
                    old = read(old_path)
                    exact = raw_hash == old['output_raw_sha256']
                    scalar_exact = new == old['candidate']
                    method = 'saved W089 raw hash and every scalar'
                else:
                    prior, _ = render(H.Core, str(ROOT/'W089-rounded-attack-e056/candidate/libcore.dylib'), c, x)
                    exact = bool(np.array_equal(y.view(np.uint32), prior.view(np.uint32)))
                    scalar_exact = new == score(prior, ref, c)
                    method = 'direct readonly W089 library extra-fast-case control'
                    del prior
                integer = all(float(np.float32(p['speed'])).is_integer() for p in c['process_controls'])
                integer_exact = raw_hash == baseline_hashes[name] if integer else None
                identity.append(dict(arm='D00', case=name, W089_uint32_or_hash_exact=exact,
                                     W089_scalar_exact=scalar_exact, method=method,
                                     all_segment_Speeds_integer=integer, integer_E056_exact=integer_exact))
                assert exact and scalar_exact and integer_exact is not False, ('DELTA0_IDENTITY_VETO', name)
            checks = compare(c['baseline'], new, name)
            strict += checks['strict_losses']
            material += checks['material_regressions']
            clips += checks['clipping_count_increases']
            for i, (a, b) in enumerate(zip(c['baseline']['records'], new['records'])):
                if any(b[k] > a[k] for k in KEYS):
                    positive.append(dict(case=name, record=i, label=a['label'],
                                         baseline={k:a[k] for k in KEYS}, candidate={k:b[k] for k in KEYS}))
            row = dict(case=name, baseline=c['baseline'], candidate=new, checks=checks,
                       output_raw_sha256=raw_hash, latency_readbacks=latency, candidate_audio_saved=False)
            rows[name] = row
            dump(folder/'cases'/(name+'.json'), row)
            del x, ref, y
        group_means = {k: means(rows, names) for k, names in groups.items()}
        mean_checks = {k: bool(means_pass(v)) for k, v in group_means.items()}
        targets = {}
        for name in ['primary_speed26', 'primary_fast3']:
            m = group_means[name]
            targets[name] = bool(m['candidate']['absolute_rms'] <= .99*m['baseline']['absolute_rms'] and
                                 m['candidate']['relative_rms'] <= .99*m['baseline']['relative_rms']+1e-10 and
                                 m['candidate']['peak_error'] <= m['baseline']['peak_error']+1e-8)
        objective = .5*math.fsum(group_means[n]['candidate']['absolute_rms']/group_means[n]['baseline']['absolute_rms']
                                for n in ['primary_speed26', 'primary_fast3'])
        regression = not (strict or material or clips or invalid) and all(mean_checks.values())
        feasible = t['name'] != 'E056' and regression and all(targets.values())
        summary = dict(name=t['name'], delta_ms=t['delta_ms'], complete=True, objective=objective,
                       feasible=bool(feasible), regression_gates_pass=bool(regression), targets=targets,
                       group_mean_checks=mean_checks, group_means=group_means,
                       strict_losses=strict, material_regressions=material, clipping_count_increases=clips,
                       invalid_cases=invalid, coverage=dict(full=len(rows), records=sum(len(v['candidate']['records']) for v in rows.values()),
                           original_named=sum(len(cases[n]['windows']) for n in rows),
                           supplemental_aliases=sum(sum(r['kind']=='supplemental_alias' for r in v['candidate']['records']) for v in rows.values())),
                       positive_delta_records=len(positive), library=t['library'], library_sha256=sha(t['library']))
        dump(folder/'TRAINING.json', summary)
        dump(folder/'POSITIVE-DELTAS.json', dict(complete=True, records=positive))
        trials.append(summary)
        print('TRIAL', t['name'], 'delta', t['delta_ms'], 'objective', objective, 'feasible', feasible,
              'strict',len(strict),'material',len(material),'clips',len(clips),flush=True)
    dump(R/'CONTROLS.json', dict(complete=True, all_pass=True, rows=identity,
                               E056_coverage=46, delta0_W089_coverage=46,
                               delta0_source_exact_W089=sha(R/'trials/D00/include/focus/dynamics.hpp') == sha(ROOT/'W089-rounded-attack-e056/candidate/include/focus/dynamics.hpp')))
    feasible = [t for t in trials if t['feasible']]
    selected = min(feasible, key=lambda t: (t['objective'], int(t['name'][1:]))) if feasible else None
    selection = dict(complete=True, selection='NO_FEASIBLE_TRIAL' if selected is None else selected['name'],
                     selected_delta_ms=None if selected is None else selected['delta_ms'],
                     feasible_trials=[t['name'] for t in feasible],
                     objective='Equal .5 normalized primary-Speed26 ABS + .5 normalized primary-fast3 ABS; exact ties earliest grid',
                     no_fallback=True, reserved_cases_evaluated_at_selection=0,
                     plan_sha256=sha(R/'PLAN-FREEZE.json'),
                     trials=[dict(name=t['name'], delta_ms=t['delta_ms'], objective=t['objective'], feasible=t['feasible'],
                                  training_sha256=sha(R/'trials'/t['name']/'TRAINING.json')) for t in trials])
    if selected:
        folder = R/'trials'/selected['name']
        selection['selected_pins'] = {str(p):sha(p) for p in [folder/'libcore.dylib', folder/'candidate.patch', folder/'include/focus/dynamics.hpp']}
    dump(R/'SELECTION-FREEZE.json', selection)
    if selected:
        plan2 = dict(out=str(R/'full248'), library=selected['library'], panel=plan['train46'],
                     target_cases=plan['primary_speed26'], target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
                     pins={str(R/'SELECTION-FREEZE.json'):sha(R/'SELECTION-FREEZE.json')} | selection['selected_pins'])
        dump(R/'SCORER-PLAN.json', plan2)
        module(ROOT/'SCORER.py', '_w092_scorer').execute(R/'SCORER-PLAN.json')
    for p,h in plan['pins'].items():
        assert sha(p) == h, p
    module(R/'finalize.py', '_w092_finalize').main()

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json', dict(error=repr(error), traceback=traceback.format_exc()))
        raise
