from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json, os, shutil, subprocess, traceback
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
COMPILER = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']


def check_pins(pins):
    for p, h in pins.items():
        assert sha(p) == h, p


def compile_program(argv, prefix):
    p = subprocess.run(argv, capture_output=True, text=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout)
    prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode == 0, (str(prefix), p.stderr)


def advanced_engineering():
    runs = []
    env = os.environ.copy()
    env['ASAN_OPTIONS'] = 'detect_leaks=0'
    for label, cpp in [('contract', R/'engineering.cpp'), ('live-dynamics', C.SOURCE/'tests/live_dynamics.cpp'), ('live-controls', C.SOURCE/'tests/live_controls_observed.cpp'), ('live-stability', C.SOURCE/'tests/live_stability.cpp')]:
        for san in [False, True]:
            name = label + ('-sanitized' if san else '')
            binary = R/'candidate'/name
            options = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if san else ['-O3']
            compile_program(COMPILER + options + ['-I'+str(R/'candidate/include'), str(cpp), '-o', str(binary)], R/'candidate'/name)
            p = subprocess.run([str(binary)], capture_output=True, text=True, env=env, timeout=180)
            (R/'candidate'/(name+'.stdout')).write_text(p.stdout)
            (R/'candidate'/(name+'.stderr')).write_text(p.stderr)
            runs.append(dict(name=name, passed=p.returncode == 0, returncode=p.returncode, binary_sha256=sha(binary), detail=json.loads(p.stdout) if label == 'contract' and p.stdout.strip() else None))
    result = dict(complete=True, all_pass=all(r['passed'] for r in runs), runs=runs)
    dump(R/'ENGINEERING-RESULT.json', result)
    return result['all_pass']


def execute():
    plan = read(R/'PLAN-FREEZE.json')
    check_pins(plan['pins'])
    baseline = read(ROOT/'BASELINE.json')
    cases = {c['name']:c for c in baseline['cases']}
    lib = R/'candidate/libcandidate.dylib'
    p = subprocess.run([str(R/'candidate/minimal')], capture_output=True, text=True, timeout=120)
    (R/'minimal.stdout').write_text(p.stdout)
    (R/'minimal.stderr').write_text(p.stderr)
    minimal = json.loads(p.stdout)
    dump(R/'MINIMAL-ENGINEERING-RESULT.json', dict(complete=True, passed=p.returncode == 0 and minimal['all_pass'], checks=minimal))
    assert p.returncode == 0 and minimal['all_pass']
    H = C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w033_host')
    out = R/'validation'
    out.mkdir()
    (out/'cases').mkdir()
    order = plan['panel'] + [n for n in cases if n not in plan['panel']]
    rows = {}
    strict, material, clips, invalid, positive = [], [], [], [], []
    panel_pass = target_pass = False
    advanced_evaluated = advanced_pass = False
    panel_means = target_means = None
    for name in order:
        assert shutil.disk_usage(R).free >= 4*1024**3
        c = cases[name]
        for k in ['input', 'reference']:
            assert sha(c[k]) == c[k+'_sha256'], (name, k)
        x = np.load(c['input'], allow_pickle=False)
        ref = np.load(c['reference'], allow_pickle=False)
        y, lat = C.render(H.Core, lib, c, x)
        if not np.isfinite(y).all():
            invalid.append(dict(case=name, nonfinite_channel_samples=int(np.count_nonzero(~np.isfinite(y)))))
            break
        new, old = C.score(y, ref, c), c['baseline']
        checks = C.compare(old, new, name)
        strict += checks['strict_losses']
        material += checks['material_regressions']
        clips += checks['clipping_count_increases']
        for index, (a, z) in enumerate(zip(old['records'], new['records'])):
            deltas = {k:z[k]-a[k] for k in ['absolute_rms', 'relative_rms', 'peak_error']}
            if any(v > 0 for v in deltas.values()):
                positive.append(dict(case=name, record=index, window={k:a.get(k) for k in ['kind', 'label', 'bounds', 'quantity']}, deltas=deltas))
        row = dict(case=name, group=c['group'], rate=c['rate'], baseline=old, candidate=new, checks=checks, latency_readbacks=lat, output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), all_candidate_audio_discarded=True)
        rows[name] = row
        dump(out/'cases'/(name+'.json'), row)
        del x, ref, y
        print('SCORED', len(rows), name, flush=True)
        if len(rows) == len(plan['panel']):
            panel_means = C.means(rows, plan['panel'])
            target_means = C.means(rows, plan['target_cases'])
            target_pass = bool(target_means['candidate']['absolute_rms'] <= .99*target_means['baseline']['absolute_rms'] and target_means['candidate']['relative_rms'] <= .99*target_means['baseline']['relative_rms']+1e-10 and target_means['candidate']['peak_error'] <= target_means['baseline']['peak_error']+1e-8)
            panel_pass = bool(not (strict or material or clips or invalid) and C.means_pass(panel_means))
            dump(out/'PANEL.json', dict(complete=True, primary_target_pass=target_pass, regression_gates_pass=panel_pass, panel_means=panel_means, target_means=target_means, strict_losses=strict, material_regressions=material, clipping_count_increases=clips))
            if not (target_pass and panel_pass):
                break
            advanced_evaluated = True
            advanced_pass = advanced_engineering()
            if not advanced_pass:
                break
    groups = {k:ns for k, ns in baseline['groups'].items() if set(ns) <= set(rows)}
    nested = {k:C.means(rows, ns) for k, ns in groups.items()}
    full = len(rows) == 248
    eligible = bool(full and target_pass and panel_pass and advanced_pass and not (strict or material or clips or invalid) and all(C.means_pass(m) for m in nested.values()))
    original_named = sum(sum(r['kind'] != 'supplemental_alias' for r in z['candidate']['records'])-1 for z in rows.values())
    aliases = sum(sum(r['kind'] == 'supplemental_alias' for r in z['candidate']['records']) for z in rows.values())
    prior = read(ROOT/'W030-low-frequency-time-exponent/RESULT.json')
    prior_plan = read(ROOT/'W030-low-frequency-time-exponent/PLAN-FREEZE.json')
    common_panel = C.means(rows, prior_plan['reserved_panel']) if set(prior_plan['reserved_panel']) <= set(rows) else None
    common_targets = C.means(rows, prior_plan['reserved_target_cases']) if set(prior_plan['reserved_target_cases']) <= set(rows) else None
    diagnostic = dict(only_diagnostic_no_selection=True, prior_worker='W030', prior_beta=1.5, identical_shared19_case_order=prior_plan['reserved_panel'], shared19_means=dict(W033=common_panel, W030=prior['panel_means']), identical_shared2_fast_cases=prior_plan['reserved_target_cases'], shared2_fast_means=dict(W033=common_targets, W030=prior['target_means']), prior_strict_loss_count=prior['strict_loss_count'], prior_material_regression_count=prior['material_regression_count'], prior_clip_entries=prior['clipping_count_entries'], comparison_scope='W033 initial21 contains W030 reserved19 plus48k fast and48k Hard Manual. Common19 and common2 means compare identical frozen cases; baseline always E056, never W030.')
    dump(R/'W030-DIAGNOSTIC-COMPARISON.json', diagnostic)
    summary = dict(complete=True, worker='W033', experiment_count=1, verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else ('REJECT_NONFINITE' if invalid else 'REJECT_PROSPECTIVE_TEST'), scientific_failure=not eligible, setup_failure=False, development_eligible=eligible, true_acceptance=False, baseline_commit=baseline['main_commit'], model=plan['model'], coverage=dict(full=len(rows), original_named=original_named, supplemental_prefix_aliases=aliases), primary_target_pass=target_pass, panel_regression_gates_pass=panel_pass, target_means=target_means, panel_means=panel_means, strict_losses=strict, material_regressions=material, clipping_count_increases=clips, invalid_cases=invalid, positive_delta_record_count=len(positive), positive_delta_records=positive, nested_means=nested, unevaluated_groups=[k for k in baseline['groups'] if k not in groups], minimal_engineering_pass=True, advanced_engineering_evaluated=advanced_evaluated, advanced_engineering_pass=advanced_pass if advanced_evaluated else None, full248_evaluated=full, plan_freeze_sha256=sha(R/'PLAN-FREEZE.json'), candidate_audio_arrays_saved=0, new_reference_calls=0, production_edits=0, native_wrapper_edits=0, device_actions=0, git_actions=0, cases={n:dict(path=str(out/'cases'/(n+'.json')), sha256=sha(out/'cases'/(n+'.json'))) for n in rows}, limits=plan['limits'])
    check_pins(plan['pins'])
    dump(R/'MEASURED-RESULT.json', summary)
    print(summary['verdict'], 'strict',len(strict),'material',len(material),'clipentries',len(clips),'target',target_pass,flush=True)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        execute()
    except BaseException as e:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json', dict(error=repr(e), traceback=traceback.format_exc()))
        raise
