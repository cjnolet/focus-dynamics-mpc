"""W008 single frozen signbit correction, scalar-only casewise processing."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import traceback
import numpy as np

R = Path(__file__).resolve().parent
B = R.parent
W = B/'W005-quickmatch-quadratic'
PYTHON = Path('PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
spec = importlib.util.spec_from_file_location('_w008_frozen_w005_helper', W/'run.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def dump(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def verify(pins):
    for path, expected in pins.items():
        assert sha(path) == expected, path


def nonclick():
    result = subprocess.run([str(PYTHON), str(B/'SCORER.py'), '--plan', str(R/'NONCLICK-PLAN.json')],
                            capture_output=True, text=True)
    (R/'nonclick.stdout').write_text(result.stdout)
    (R/'nonclick.stderr').write_text(result.stderr)
    assert result.returncode == 0, result.stderr
    scored = read(R/'nonclick248/RESULT.json')
    checks = []
    for case in read(B/'BASELINE.json')['cases']:
        row = read(scored['cases'][case['name']]['path'])
        accepted = np.load(case['baseline_output'], mmap_mode='r', allow_pickle=False)
        raw = hashlib.sha256(accepted.tobytes()).hexdigest()
        checks.append(dict(case=case['name'], baseline_output_raw_sha256=raw,
             candidate_output_raw_sha256=row['output_raw_sha256'], bitexact=raw == row['output_raw_sha256']))
        del accepted
    value = dict(complete=True, cases=len(checks), all248_bitexact=len(checks)==248 and all(c['bitexact'] for c in checks),
                 checks=checks, shared_scorer_result_sha256=sha(R/'nonclick248/RESULT.json'),
                 shared_regression_gates_pass=bool(scored['development_eligible']))
    dump(R/'NONCLICK-PARITY.json', value)
    return {k:v for k,v in value.items() if k != 'checks'}


def main():
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    assert shutil.disk_usage(R).free >= 4*1024**3
    dump(R/'EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         plan_sha256=sha(R/'PLAN-FREEZE.json'), no_processing_before_freeze=True))
    engineering = {}
    for name in ['engineering', 'engineering-sanitized', 'branch-parity']:
        env = os.environ.copy()
        env['ASAN_OPTIONS'] = 'detect_leaks=0'
        p = subprocess.run([str(R/name), str(R/'decimal-fixtures.txt')], capture_output=True, text=True, env=env)
        (R/(name+'.stdout')).write_text(p.stdout)
        (R/(name+'.stderr')).write_text(p.stderr)
        value = json.loads(p.stdout) if p.stdout else dict(all_pass=False)
        value.update(returncode=p.returncode, stderr=p.stderr)
        engineering[name] = value
    dump(R/'ENGINEERING-RESULT.json', dict(complete=True, programs=engineering,
         all_pass=all(e['all_pass'] and e['returncode']==0 for e in engineering.values())))
    if not all(e['all_pass'] and e['returncode']==0 for e in engineering.values()):
        dump(R/'RESULT.json', dict(complete=True, worker='W008', verdict='REJECT_ENGINEERING',
             development_eligible=False, setup_failure=False, engineering=engineering,
             functional_cases=0, nonclick_cases=0, all_frozen_pins_unchanged=True))
        verify(plan['pins'])
        return
    print('ENGINEERING_PASS', flush=True)
    endpoints = []
    (R/'endpoint-cases').mkdir()
    for ix, case in enumerate(plan['cases']):
        x = np.load(case['input'], mmap_mode='r', allow_pickle=False)
        assert x.shape == (case['frames'],2) and x.dtype == np.float32
        values = {str(output):helper.render(plan['models']['A1B0_E056_ratio'],case,x,output) for output in [-30.,24.]}
        brackets = []
        for j in range(3):
            lo,hi = (values[str(output)]['windows'][j]['output_minus_input_db'] for output in [-30.,24.])
            brackets.append(lo is not None and hi is not None and min(lo,hi)<=0<=max(lo,hi))
        row = dict(id=case['id'],category=case['category'],endpoints=values,
                   window_brackets=brackets,endpoint_bracketed=bool(brackets[0] and brackets[2]))
        endpoints.append(row)
        dump(R/'endpoint-cases'/(case['id']+'.json'),row)
        del x
        print('ENDPOINT',ix+1,case['id'],row['endpoint_bracketed'],flush=True)
    dump(R/'FEASIBILITY.json',dict(complete=True,before_any_click_model_replay=True,cases=endpoints,
         limitation='Endpoint bracketing is sufficient only; all unbracketed programs remain reported and are not successes.'))
    feasibility_sha = sha(R/'FEASIBILITY.json')
    print('FEASIBILITY_SEALED',feasibility_sha,flush=True)
    rows = []
    (R/'functional-cases').mkdir()
    for ix,case in enumerate(plan['cases']):
        x = np.load(case['input'],mmap_mode='r',allow_pickle=False)
        models = {key:helper.render(model,case,x) for key,model in plan['models'].items()}
        paired = models['A1B0_E056_ratio']['preclick_raw_sha256']==models['A1B1_E056_covariance']['preclick_raw_sha256']
        row = dict(id=case['id'],category=case['category'],controls=case['controls'],
             endpoint_bracketed=endpoints[ix]['endpoint_bracketed'],models=models,paired_preclick_audio_bitexact=paired)
        rows.append(row)
        dump(R/'functional-cases'/(case['id']+'.json'),row)
        del x
        print('FUNCTIONAL',ix+1,case['id'],[w['output_minus_input_db'] for w in models['A1B1_E056_covariance']['windows']],flush=True)
    dump(R/'FUNCTIONAL-RESULT.json',dict(complete=True,feasibility_sha256=feasibility_sha,cases=rows))
    # The original helper's numerical functional gates are reused verbatim.
    preliminary = helper.summarize(rows,engineering,dict(all248_bitexact=True))
    dump(R/'PRE-NONCLICK-GATES.json',dict(complete=True,
         purpose='Nonclick field is explicitly pending here; only prior engineering+functional gates authorize replay.',
         gates={k:v for k,v in preliminary['gates'].items() if k!='nonclick_all248_bitexact'},
         pass_before_nonclick=all(v for k,v in preliminary['gates'].items() if k!='nonclick_all248_bitexact')))
    prior_pass = all(v for k,v in preliminary['gates'].items() if k!='nonclick_all248_bitexact')
    parity = nonclick() if prior_pass else dict(complete=False,all248_bitexact=False,cases=0,reason='Earlier prospective gate failed; conditional replay not authorized.')
    result = helper.summarize(rows,engineering,parity)
    result.update(worker='W008',experiment='Single signbit-consistent quadratic Quick Match root correction',
        prior_W005_rejection_retained=True,interactions_retained_per_case=False,
        W005_2x2_interaction_not_recounted=True,engineering=engineering,
        setup_failure=False,scientific_failure=not result['development_eligible'],
        partial_coverage=not prior_pass, true_acceptance=False,
        library=plan['models']['A1B1_E056_covariance']['library'],
        library_sha256=plan['models']['A1B1_E056_covariance']['library_sha256'])
    result['gates']['nonclick_shared_regression_gates_pass'] = parity.get('shared_regression_gates_pass',False)
    result['development_eligible'] = all(result['gates'].values())
    result['verdict'] = 'DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_IDX_BUTTON_NATIVE_REVIEW' if result['development_eligible'] else 'REJECT_PROSPECTIVE_GATES'
    result['scientific_failure'] = not result['development_eligible']
    assert sha(R/'FEASIBILITY.json')==feasibility_sha
    verify(plan['pins'])
    result['all_frozen_pins_unchanged'] = True
    dump(R/'RESULT.json',result)
    print(result['verdict'],flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json',dict(error=repr(error),traceback=traceback.format_exc()))
        raise
