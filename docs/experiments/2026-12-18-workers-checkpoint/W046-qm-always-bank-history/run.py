"""W046: one fixed always-bank selector on exact W031; scalar outputs only."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import ctypes as ct
import datetime
import hashlib
import importlib.util
import json
import math
import shutil
import traceback
import numpy as np

R = Path(__file__).resolve().parent
B = R.parent
W31 = B/'W031-qm-dense-bank-boundary'
W42 = B/'W042-qm-control-history-limits'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, value):
    with Path(p).open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def module(p, name):
    spec = importlib.util.spec_from_file_location(name, p)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

history = module(W42/'run.py', 'w046_readonly_history')
prior = module(W31/'run.py', 'w046_readonly_prior')
original_generate = history.generate

def verify(pins):
    for p, expected in pins.items():
        assert sha(p) == expected, p

def check_selection(action):
    powers = action['bank_before']['clipped_power']
    target = action['statistics_before']['Pdry']
    bracket = next((j for j in range(64)
                    if powers[j] <= target <= powers[j+1] and powers[j+1] > powers[j]), None)
    if bracket is None:
        lower = abs(powers[0]-target) <= abs(powers[-1]-target)
        expected, authority = (-30., 3) if lower else (24., 4)
    else:
        fraction = (target-powers[bracket])/(powers[bracket+1]-powers[bracket])
        low = 10.**((-30.+54.*bracket/64.)/20.)
        high = 10.**((-30.+54.*(bracket+1)/64.)/20.)
        expected = min(24., max(-30., 20.*math.log10(low+fraction*(high-low))))
        authority = 2
    stored = action['controls_after'][3]
    return dict(expected_output_db=expected, expected_stored_float32=float(np.float32(expected)),
                actual_stored_float32=stored, authority=action['bank_before']['authority'],
                bracket=bracket, matches=bool(np.float32(expected).view(np.uint32) == np.float32(stored).view(np.uint32)),
                authority_matches=authority == action['bank_before']['authority'])

def comparable_old(row, group):
    if group == 'history8':
        old = row['models']['W031_65']
        return dict(stream=old['stream'], past=old['past'])
    old = row['models']['W031_65']
    return dict(stream=old['stream'], past=old['exact_past'])

def old_recent(past, group):
    if group == 'history8':
        return past['meter']['output_minus_input_db']
    return past['exact_past_EMA']['raw_output_minus_input_db']

def summarize(rows, group):
    result = dict(cases=len(rows), clicks=[], recent_failures=[], future_failures=[],
                  E056_past_pass_losses=[], E056_future_first_third_pass_losses=[],
                  W031_future_first_third_pass_losses=[], quiet_first_third_pass_losses=[],
                  quiet_degradation_gt_0p02_db=[], all_selection_reconstructions=True)
    for j in range(3):
        recent = [r['candidate']['past'][j]['meter']['output_minus_input_db'] for r in rows
                  if r['candidate']['past']]
        future = [r['candidate']['stream']['future_windows'][j] for r in rows]
        result['clicks'].append(dict(click=j+1, recent_cases=len(recent),
            recent_passes=sum(abs(v) <= .1 for v in recent),
            recent_max_abs_db=max(map(abs, recent), default=None),
            recent_mean_abs_db=math.fsum(map(abs, recent))/len(recent) if recent else None,
            future_passes=sum(v['within_0p1_db'] for v in future),
            future_mean_abs_db=math.fsum(abs(v['output_minus_input_db']) for v in future)/len(future),
            future_clipped_ge_0p989999=sum(v['clipped_ge_0p989999'] for v in future),
            future_clipped_ge_0p99=sum(v['clipped_ge_0p99'] for v in future)))
    for r in rows:
        for j in range(3):
            new = r['candidate']['stream']['future_windows'][j]
            old = r['W031']['stream']['future_windows'][j]
            detail = dict(case=r['id'], click=j+1, candidate_db=new['output_minus_input_db'])
            if not new['within_0p1_db']:
                result['future_failures'].append(detail)
            if j in [0, 2] and old['within_0p1_db'] and not new['within_0p1_db']:
                result['W031_future_first_third_pass_losses'].append(detail | dict(baseline_db=old['output_minus_input_db']))
            if r['candidate']['past']:
                error = r['candidate']['past'][j]['meter']['output_minus_input_db']
                reachable = r.get('past_bracketed', [True]*3)[j]
                if reachable and abs(error) > .1:
                    result['recent_failures'].append(dict(case=r['id'], click=j+1, candidate_db=error))
                if group == 'history8':
                    base = r['E056']['past'][j]['meter']
                    if reachable and base['within_0p1_db'] and abs(error) > .1:
                        result['E056_past_pass_losses'].append(dict(case=r['id'], click=j+1,
                            baseline_db=base['output_minus_input_db'], candidate_db=error))
            if group == 'history8' and j in [0, 2]:
                base = r['E056']['stream']['future_windows'][j]
                if base['within_0p1_db'] and not new['within_0p1_db']:
                    result['E056_future_first_third_pass_losses'].append(detail | dict(baseline_db=base['output_minus_input_db']))
            if group == 'known40' and r['case']['category'] == 'stationary_primary' and j in [0, 2]:
                if old['within_0p1_db'] and not new['within_0p1_db']:
                    result['quiet_first_third_pass_losses'].append(detail | dict(baseline_db=old['output_minus_input_db']))
                if abs(new['output_minus_input_db'])-abs(old['output_minus_input_db']) > .02:
                    result['quiet_degradation_gt_0p02_db'].append(detail | dict(baseline_db=old['output_minus_input_db']))
        result['all_selection_reconstructions'] &= all(v['matches'] and v['authority_matches'] for v in r['selection_review'])
    return result

def process(case, group, plan, scope, observer, meter):
    assert shutil.disk_usage(R).free > 4*1024**3
    oldpath = (W42 if group == 'history8' else W31)/'cases'/(case['id']+'.json')
    old = read(oldpath)
    audio = None
    history.generate = original_generate
    try:
        if group != 'history8':
            if group == 'known40':
                assert sha(case['input']) == case['input_sha256']
                audio = np.load(case['input'], mmap_mode='r', allow_pickle=False)
                info = dict(readonly_input=case['input'], sha256=case['input_sha256'])
            else:
                audio, info = prior.generate(case)
            history.generate = lambda at, n, rate, seed: audio[at:at+n]
        else:
            info = dict(procedural_128_scratch=True)
        model = plan['model']
        stream = history.stream(model, case, scope, observer, meter, click=True)
        # Quiet/diagnostic panel retains its original future objective only.
        past = [] if group == 'known40' else [history.stream(model, case, scope, observer, meter,
            constant_output=a['controls_after'][3], stop=a['frame'], parity=True) for a in stream['clicks']]
        saved = comparable_old(old, group)
        oldprefix = saved['stream'].get('preclick_output_raw_sha256', saved['stream'].get('preclick_raw_sha256'))
        result = dict(id=case['id'], group=group, case=case, input=info,
            candidate=dict(stream=stream, past=past), W031=saved,
            selection_review=[check_selection(a) for a in stream['clicks']],
            paired_preclick_bitexact=stream['preclick_output_raw_sha256'] == oldprefix,
            audio_files_written=0, audio_arrays_retained=0, input_discarded_casewise=True)
        if group == 'history8':
            result.update(E056=old['models']['E056_ratio'], past_bracketed=old['past_bracketed'],
                          future_bracketed=old['future_bracketed'])
        dump(R/'cases'/(case['id']+'.json'), result)
        print('CASE', group, case['id'], 'past', [p['meter']['output_minus_input_db'] for p in past],
              'future', [w['output_minus_input_db'] for w in stream['future_windows']], flush=True)
        return result
    finally:
        history.generate = original_generate
        if audio is not None:
            del audio

def main():
    ast.parse(Path(__file__).read_text())
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    dump(R/'EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                plan_sha256=sha(R/'PLAN-FREEZE.json'), before_outputs=True))
    scope, observer, meter = history.connect(plan)
    synthetic = history.synthetic(meter)
    dump(R/'SYNTHETIC-RESULT.json', synthetic)
    assert synthetic['all_pass']
    # Confirm unchanged no-button endpoint audio before the first candidate click.
    endpoints = []
    for case in plan['cases']['history8']:
        original = read(W42/'endpoints'/(case['id']+'.json'))
        selected = {}
        for output in [-30., 24.]:
            selected[str(int(output))] = history.stream(plan['model'], case, scope, observer, meter,
                                                       constant_output=output)
        row = dict(id=case['id'], candidate=selected,
            all_hashes_exact=all(selected[str(output)]['output_raw_sha256'] ==
                original['models']['W031_65'][str(output)]['output_raw_sha256'] for output in [-30, 24]))
        dump(R/'endpoints'/(case['id']+'.json'), row)
        endpoints.append(row)
        print('ENDPOINTS', case['id'], row['all_hashes_exact'], flush=True)
    dump(R/'ENDPOINTS-BEFORE-CLICKS.json', dict(before_any_click=True, cases=8,
        all_hashes_exact=all(e['all_hashes_exact'] for e in endpoints),
        pins={str(p): sha(p) for p in sorted((R/'endpoints').glob('*.json'))}))
    groups = {}
    summaries = {}
    for group in ['history8', 'kink16', 'strong8', 'known40']:
        groups[group] = [process(c, group, plan, scope, observer, meter) for c in plan['cases'][group]]
        summaries[group] = summarize(groups[group], group)
        dump(R/(group.upper()+'-RESULT.json'), summaries[group])
        print('PANEL', group, summaries[group]['clicks'], flush=True)
    rows = [r for values in groups.values() for r in values]
    h = summaries['history8']
    gates = dict(history8_complete=len(groups['history8']) == 8,
        history_all24_reachable_past_within_0p1_db=not h['recent_failures'],
        history_no_E056_reachable_past_pass_lost=not h['E056_past_pass_losses'],
        history_no_E056_future_first_third_pass_lost=not h['E056_future_first_third_pass_losses'],
        DC16_all_recent_first_third_within_0p1_db=not any(v['click'] in [1, 3] for v in summaries['kink16']['recent_failures']),
        strong8_all_recent_first_third_within_0p1_db=not any(v['click'] in [1, 3] for v in summaries['strong8']['recent_failures']),
        known40_complete=len(groups['known40']) == 40,
        quiet_first_third_passes_preserved=not summaries['known40']['quiet_first_third_pass_losses'],
        quiet_no_degradation_gt0p02_db=not summaries['known40']['quiet_degradation_gt_0p02_db'])
    streams = [s for r in rows for s in [r['candidate']['stream']]+r['candidate']['past']]
    actions = [a for r in rows for a in r['candidate']['stream']['clicks']]
    engineering = dict(all_selection_reconstructions=all(s['all_selection_reconstructions'] for s in summaries.values()),
        all_only_Output_changed=all(a['only_Output_changed'] and a['selected_output_finite_legal'] and a['return_matches_stored'] for a in actions),
        all_paired_preclick_hashes=all(r['paired_preclick_bitexact'] for r in rows),
        all_nonbutton_endpoint_hashes=all(e['all_hashes_exact'] for e in endpoints),
        all_past_CAPI_review_bitexact=all(s['all_CAPI_review_bitexact'] for s in streams),
        compared_channel_samples=sum(s['parity_channel_samples'] for s in streams),
        all_API0=all(s['API_latencies'] == [0] for s in streams),
        all_FP_scopes_restored=all(s['all_FP_scopes_restored'] for s in streams),
        all_raw_closedform_power_errors_le1e12=all(s['meter']['closed_form_max_power_difference'] <= 1e-12 for s in streams),
        all_raw_core_power_errors_le1e7=all(s['raw_vs_core_input_power_difference'] <= 1e-12 and s['raw_vs_core_output_power_difference'] <= 1e-7 for s in streams),
        all_audio_finite=all(s['all_audio_finite'] for s in streams))
    passed = all(gates.values()) and all(v for k, v in engineering.items() if k != 'compared_channel_samples')
    conditional = dict(run=False, reason='Qualification gates failed; no W03632/248/sanitizer extension.')
    if passed:
        # Extension is a separate frozen script, not a post-result model change.
        extension = module(R/'qualified.py', 'w046_frozen_extension')
        conditional = extension.run(plan)
    verify(plan['pins'])
    dump(R/'RESULT.json', dict(complete=True, worker='W046', new_model_count=1,
        verdict='QUALIFIED_PENDING_ROOT_ACCEPTANCE' if passed and conditional.get('all_pass') else 'REJECT_ALWAYS_BANK_HISTORY',
        scientific_failure=not all(gates.values()), setup_failure=False, partial_coverage=False,
        development_eligible=bool(passed and conditional.get('all_pass')), true_acceptance=False,
        gates=gates, engineering=engineering, panels=summaries, conditional=conditional,
        coverage=dict(history8=8, DC16=16, strong8=8, known40=40, candidate_button_streams=len(rows),
            candidate_endpoint_streams=16, candidate_past_CAPI_streams=sum(len(r['candidate']['past']) for r in rows),
            independent_review_parity_streams=sum(len(r['candidate']['past']) for r in rows), clicks=len(actions)),
        exact_W031_prior_future_failures_retained=True, W042_history_semantics_not_resolved=True,
        no_vendor_button_or_future_identity_claim=True, no_retuning=True, all_frozen_pins_unchanged=True,
        audio_files_written=0, retained_audio_arrays=0, Waves_reference_calls=0,
        production_Git_UI_device_changes=0, source_promotion=False))
    print('DONE', gates, engineering, flush=True)

if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json', dict(error=repr(error), traceback=traceback.format_exc()))
        raise
