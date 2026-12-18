from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json
import math
import shutil
import subprocess
import traceback

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
from common import dump, means, means_pass, module, np, read, render, score, compare, sha
import independent


def target_pass(values):
    return (values['candidate']['absolute_rms'] <= values['baseline']['absolute_rms']*.99
            and values['candidate']['relative_rms'] <= values['baseline']['relative_rms']*.99
            and values['candidate']['peak_error'] <= values['baseline']['peak_error']+1e-8)


def aggregate(rows, names, groups, target):
    checks = {key:sum([rows[n]['checks'][key] for n in names], [])
              for key in ['strict_losses','material_regressions','clipping_count_increases']}
    panel_means = means(rows, names)
    nested = {k:means(rows, subset) for k,subset in groups.items() if set(subset)<=set(names)}
    target_means = means(rows, target)
    individual_pass = not any(checks.values())
    mean_pass = means_pass(panel_means) and all(means_pass(v) for v in nested.values())
    return dict(complete=True, coverage=dict(full=len(names),
                    original_named=sum(len(rows[n]['candidate']['records'])-1-sum(r['kind']=='supplemental_alias' for r in rows[n]['candidate']['records']) for n in names),
                    supplemental_aliases=sum(sum(r['kind']=='supplemental_alias' for r in rows[n]['candidate']['records']) for n in names)),
                target_means=target_means, primary_target_pass=bool(target_pass(target_means)),
                panel_means=panel_means, nested_means=nested, all_mean_gates_pass=bool(mean_pass),
                individual_gates_pass=individual_pass, regression_gates_pass=individual_pass and mean_pass,
                positive_delta_records=sum(any(b[k]>a[k] for k in ['relative_rms','absolute_rms','peak_error'])
                    for n in names for a,b in zip(rows[n]['baseline']['records'],rows[n]['candidate']['records'])),
                **checks)


def scientific_case(H, spec, case):
    assert shutil.disk_usage(R).free >= 4*1024**3
    for key in ['input','reference']:
        assert sha(case[key]) == case[key+'_sha256'], (case['name'],key)
    x = np.load(case['input'], allow_pickle=False)
    reference = np.load(case['reference'], allow_pickle=False)
    y, latency = render(H.Core, spec['library'], case, x)
    assert np.isfinite(y).all(), ('nonfinite',case['name'],spec['beta'])
    candidate = score(y, reference, case)
    row = dict(case=case['name'], group=case['group'], rate=case['rate'],
               baseline=case['baseline'], candidate=candidate,
               checks=compare(case['baseline'],candidate,case['name']),
               output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),
               latency_readbacks=latency, candidate_audio_discarded=True)
    del x, reference, y
    return row


def main():
    plan = read(R/'PLAN-FREEZE.json')
    for path,digest in plan['pins'].items():
        assert sha(path) == digest, path
    baseline = read(ROOT/'BASELINE.json')
    by = {c['name']:c for c in baseline['cases']}
    specs = {s['grid_index']:s for s in plan['trials']}
    engineering = {}
    for index in plan['evaluation_order']:
        spec = specs[index]
        path = Path(spec['path'])
        process = subprocess.run([str(path/'minimal')],text=True,capture_output=True,timeout=180)
        (path/'minimal.stdout').write_text(process.stdout)
        (path/'minimal.stderr').write_text(process.stderr)
        minimal = json.loads(process.stdout)
        dump(path/'MINIMAL.json',minimal)
        result = independent.evaluate(minimal,spec['beta'])
        result['minimal_process_returncode'] = process.returncode
        result['all_pass'] = result['all_pass'] and process.returncode == 0
        dump(path/'ENGINEERING.json',result)
        engineering[index] = result
    dump(R/'ENGINEERING-RESULT.json',dict(complete=True,
         all_pass=all(e['all_pass'] for e in engineering.values()),
         per_trial={str(k):v for k,v in engineering.items()}, before_scientific_waveforms=True))
    assert engineering[8]['all_pass'], 'Baseline engineering must pass; no scientific fallback.'
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w086_core_host')
    identity = []
    control_rows = {}
    for name in plan['training_cases']:
        case = by[name]
        for key in ['input','reference','baseline_output']:
            assert sha(case[key]) == case[key+'_sha256'], (name,key)
        x = np.load(case['input'],allow_pickle=False)
        reference = np.load(case['reference'],allow_pickle=False)
        expected = np.load(case['baseline_output'],allow_pickle=False)
        y,latency = render(H.Core,specs[8]['library'],case,x)
        exact = np.array_equal(y.view(np.uint32),expected.view(np.uint32))
        scored = score(y,reference,case)
        assert exact and scored == case['baseline'], name
        control_rows[name] = dict(case=name,group=case['group'],rate=case['rate'],
            baseline=case['baseline'],candidate=scored,checks=compare(case['baseline'],scored,name),
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),latency_readbacks=latency,
            candidate_audio_discarded=True)
        identity.append(dict(case=name,uint32_exact=True,all_full_named_scalar_metadata_exact=True,
                             records=len(scored['records']),latency_readbacks=latency))
        del x,reference,expected,y
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,all_pass=True,cases=identity,
         exact_original_source=sha(specs[8]['header'])==baseline['source_pins'][str(Path(baseline['source'])/'include/focus/dynamics.hpp')],
         candidate_nonbaseline_scientific_outputs_so_far=0))
    training = []
    for index in plan['evaluation_order']:
        spec = specs[index]
        path = Path(spec['path'])
        if not engineering[index]['all_pass']:
            result = dict(complete=True,grid_index=index,beta=spec['beta'],feasible=False,
                          scientific_evaluated=False,reason='PREDECLARED_ENGINEERING_VETO')
            dump(path/'TRAINING-RESULT.json',result)
            training.append(result)
            print('W086_TRIAL',index,spec['beta'],'ENGINEERING_VETO',flush=True)
            continue
        rows = {}
        (path/'cases').mkdir()
        for name in plan['training_cases']:
            case = by[name]
            row = control_rows[name] if index == 8 else scientific_case(H,spec,case)
            if index == 8:
                assert row['candidate'] == case['baseline'], name
            rows[name] = row
            dump(path/'cases'/(name+'.json'),row)
        result = aggregate(rows,plan['training_cases'],plan['root_group_training_intersections'],plan['target_cases'])
        result.update(grid_index=index,beta=spec['beta'],scientific_evaluated=True,
                      feasible=bool(index!=8 and result['regression_gates_pass'] and result['primary_target_pass']),
                      objective_target_absolute_rms=result['target_means']['candidate']['absolute_rms'],
                      case_files={n:str(path/'cases'/(n+'.json')) for n in rows})
        dump(path/'TRAINING-RESULT.json',result)
        training.append(result)
        print('W086_TRIAL',index,spec['beta'],'ABS',result['objective_target_absolute_rms'],
              'target',result['primary_target_pass'],'strict',len(result['strict_losses']),
              'material',len(result['material_regressions']),'clips',len(result['clipping_count_increases']),
              'feasible',result['feasible'],flush=True)
    feasible = [t for t in training if t['feasible'] and math.isfinite(t['objective_target_absolute_rms'])]
    selected = min(feasible,key=lambda t:t['objective_target_absolute_rms']) if feasible else None
    selection = dict(complete=True,evaluations=len(training),feasible_count=len(feasible),
                     selected_grid_index=None if selected is None else selected['grid_index'],
                     selected_beta=None if selected is None else selected['beta'],
                     selected_target_absolute_rms=None if selected is None else selected['objective_target_absolute_rms'],
                     selection_rule=plan['selection'], reserved_scientific_outputs_so_far=0,
                     training_result_pins={str(Path(s['path'])/'TRAINING-RESULT.json'):sha(Path(s['path'])/'TRAINING-RESULT.json') for s in specs.values()})
    if selected:
        spec = specs[selected['grid_index']]
        shutil.copyfile(Path(spec['path'])/'candidate.patch',R/'candidate.patch')
        selection.update(selected_library=spec['library'],selected_library_sha256=sha(spec['library']),
                         selected_header=spec['header'],selected_header_sha256=sha(spec['header']),
                         patch_sha256=sha(R/'candidate.patch'))
    dump(R/'CANDIDATE-FREEZE.json',selection)
    dump(R/'TRAINING-RESULT.json',dict(complete=True,trials=training,selection=selection))
    full = None
    if selected:
        spec = specs[selected['grid_index']]
        rows = {n:read(Path(spec['path'])/'cases'/(n+'.json')) for n in plan['training_cases']}
        out = R/'reserved';out.mkdir()
        for n in plan['reserved_cases']:
            row = scientific_case(H,spec,by[n]);rows[n]=row;dump(out/(n+'.json'),row)
        full = aggregate(rows,[c['name'] for c in baseline['cases']],baseline['groups'],plan['target_cases'])
        dump(R/'FULL248-RESULT.json',full)
    eligible = bool(selected and full['regression_gates_pass'] and full['primary_target_pass'])
    result = dict(complete=True,worker='W086',experiment_count=1,
         verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else ('REJECT_RESERVED_GATES' if selected else 'REJECT_NO_FEASIBLE_GLOBAL_BETA'),
         development_eligible=eligible,true_acceptance=False,selection=selection,
         training_grid_count=17,training_cases_per_evaluated_trial=21,
         scientifically_evaluated_trials=sum(t['scientific_evaluated'] for t in training),
         full248_evaluated=full is not None,reserved_cases_evaluated=227 if full else 0,
         training_summary={str(t['grid_index']):{k:t.get(k) for k in ['beta','scientific_evaluated','feasible',
              'primary_target_pass','regression_gates_pass','all_mean_gates_pass','objective_target_absolute_rms']}
              |dict(strict_loss_count=len(t.get('strict_losses',[])),material_record_count=len(t.get('material_regressions',[])),
                    clipping_increase_entries=len(t.get('clipping_count_increases',[]))) for t in training},
         engineering_all_trials_pass=all(e['all_pass'] for e in engineering.values()),
         all21_beta1_outputs_and_metadata_exact=True,candidate_audio_files_saved=0,new_reference_calls=0,
         production_changes=0,git_actions=0,device_actions=0,
         limits=['Seen development controls and references; no fresh acceptance, native387/ARM/state/UI, hardwareCPU or listening.',
                 'Only beta1 is an exact baseline identity; other response comparisons use frozen error bounds.',
                 'API/first-signal latency0 does not imply unchanged causal detector phase or envelope response.'])
    dump(R/'RESULT.json',result)
    for path,digest in plan['pins'].items():
        assert sha(path) == digest,path
    print('W086_DONE',result['verdict'], 'selected',selection['selected_beta'],flush=True)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as error:
        path=R/'EXECUTION-ERROR.json'
        if not path.exists():
            dump(path,dict(error=repr(error),traceback=traceback.format_exc()))
        raise
