"""Frozen, casewise Quick Match 2x2 study. No candidate audio is saved."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ctypes as ct
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import traceback
import numpy as np

R = Path(__file__).resolve().parent
B = R.parent
PYTHON = Path('PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python')
F = ct.POINTER(ct.c_float)
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def verify(pins):
    for path, expected in pins.items():
        assert sha(path) == expected, path


class Host:
    def __init__(self, library, rate, controls):
        self.lib = q = ct.CDLL(str(library))
        q.review_create.argtypes = [ct.c_float, F]
        q.review_create.restype = ct.c_void_p
        q.review_free.argtypes = [ct.c_void_p]
        q.review_free.restype = None
        q.review_set.argtypes = [ct.c_void_p, F]
        q.review_set.restype = None
        q.review_process.argtypes = [ct.c_void_p, F, F, ct.c_size_t]
        q.review_process.restype = None
        q.review_click.argtypes = [ct.c_void_p]
        q.review_click.restype = ct.c_float
        q.review_controls.argtypes = [ct.c_void_p, F]
        q.review_controls.restype = None
        q.review_statistics.argtypes = [ct.c_void_p, ct.POINTER(ct.c_double)]
        q.review_statistics.restype = None
        q.review_latency.argtypes = [ct.c_void_p]
        q.review_latency.restype = ct.c_int
        values = np.asarray(controls, np.float32)
        self.h = q.review_create(rate, values.ctypes.data_as(F))
        assert self.h

    def controls(self):
        values = np.empty(12, np.float32)
        self.lib.review_controls(self.h, values.ctypes.data_as(F))
        return values

    def statistics(self):
        values = np.empty(6, np.float64)
        self.lib.review_statistics(self.h, values.ctypes.data_as(ct.POINTER(ct.c_double)))
        return dict(zip(['Pdry', 'Poutput', 'Pwet', 'Cross', 'blend', 'gain'], values.tolist()))

    def set(self, controls):
        values = np.asarray(controls, np.float32)
        self.lib.review_set(self.h, values.ctypes.data_as(F))

    def close(self):
        self.lib.review_free(self.h)


def finish_window(state):
    frames = state['bounds'][1] - state['bounds'][0]
    assert state['channel_samples'] == 2 * frames
    pi = state['input_sum_squares'] / (2 * frames)
    po = state['output_sum_squares'] / (2 * frames)
    error = 10. * float(np.log10(po / pi)) if pi > 0 and po > 0 else None
    return state | dict(input_power=pi, output_power=po,
                        input_rms=float(np.sqrt(pi)), output_rms=float(np.sqrt(po)),
                        input_zero=pi == 0., output_zero=po == 0.,
                        output_minus_input_db=error,
                        within_0p1_db=error is not None and abs(error) <= .1)


def render(model, case, x, static_output=None):
    """Only 128-frame scratch buffers and scalar accumulators survive a call."""
    rate = case['rate']
    initial = case['controls'].copy()
    if static_output is not None:
        initial[3] = static_output
    host = Host(model['library'], rate, initial)
    clicks = [5 * rate, 7 * rate, 9 * rate] if static_output is None else []
    events = {e['frame']: e['changes'] for e in case['parameter_events']}
    bounds = sorted(set([0, len(x)] + clicks + list(events)))
    windows = [dict(bounds=[a * rate, z * rate], input_sum_squares=0.,
                    output_sum_squares=0., channel_samples=0,
                    ceiling_channel_samples=0, peak=0.)
               for a, z in [(4, 5), (6, 7), (8, 9), (10, 11)]]
    actions, latencies = [], []
    prefix = hashlib.sha256()
    complete = hashlib.sha256()
    finite = True
    left, right = np.empty(128, np.float32), np.empty(128, np.float32)
    interleaved = np.empty((128, 2), np.float32)
    try:
        for start, stop in zip(bounds, bounds[1:]):
            if start in events:
                values = host.controls()
                for key, value in events[start].items():
                    values[int(key)] = value
                host.set(values)
            if start in clicks:
                before = host.controls()
                statistics = host.statistics()
                returned = host.lib.review_click(host.h)
                after = host.controls()
                other = np.arange(12) != 3
                actions.append(dict(click=clicks.index(start) + 1, frame=start,
                    controls_before=before.tolist(), controls_after=after.tolist(),
                    statistics_before=statistics,
                    other_controls_unchanged=bool(np.array_equal(before[other].view(np.uint32), after[other].view(np.uint32))),
                    output_finite_in_range=bool(np.isfinite(after[3]) and -30 <= after[3] <= 24),
                    return_matches_stored=bool(np.float32(returned).view(np.uint32) == after[3].view(np.uint32))))
            latencies.append(host.lib.review_latency(host.h))
            for at in range(start, stop, 128):
                end = min(at + 128, stop)
                count = end - at
                left[:count], right[:count] = x[at:end, 0], x[at:end, 1]
                host.lib.review_process(host.h, left.ctypes.data_as(F), right.ctypes.data_as(F), count)
                interleaved[:count, 0], interleaved[:count, 1] = left[:count], right[:count]
                y = interleaved[:count]
                finite = finite and bool(np.isfinite(y).all())
                assert finite, (case['id'], at, 'nonfinite')
                complete.update(y.tobytes())
                if at < 5 * rate:
                    prefix.update(y[:min(count, 5 * rate - at)].tobytes())
                for window in windows:
                    a, z = max(at, window['bounds'][0]), min(end, window['bounds'][1])
                    if a >= z:
                        continue
                    xx = x[a:z].astype(np.float64)
                    yy = y[a-at:z-at].astype(np.float64)
                    window['input_sum_squares'] += float(np.sum(xx * xx))
                    window['output_sum_squares'] += float(np.sum(yy * yy))
                    window['channel_samples'] += int(yy.size)
                    window['ceiling_channel_samples'] += int(np.count_nonzero(np.abs(yy) >= .989999))
                    window['peak'] = max(window['peak'], float(np.max(np.abs(yy))))
            latencies.append(host.lib.review_latency(host.h))
        scored = [finish_window(window) for window in windows]
        for action, window in zip(actions, scored[1:]):
            action['late_window'] = window
        return dict(windows=scored[1:], warm_window=scored[0], clicks=actions,
                    api_latencies=latencies, all_finite=finite,
                    preclick_raw_sha256=prefix.hexdigest(), output_raw_sha256=complete.hexdigest(),
                    candidate_audio_saved=False)
    finally:
        host.close()


def summarize(rows, engineering, nonclick):
    stationary = [r for r in rows if r['category'] == 'stationary_primary']
    bracketed = [r for r in stationary if r['endpoint_bracketed']]
    current, candidate = 'A1B0_E056_ratio', 'A1B1_E056_covariance'
    summaries = {}
    for model in rows[0]['models']:
        summaries[model] = {}
        for label, group in [('stationary32', stationary), ('bracketed_stationary', bracketed),
                             ('diagnostics8', [r for r in rows if r['category'] != 'stationary_primary'])]:
            summaries[model][label] = []
            for j in [0, 1, 2]:
                errors = [r['models'][model]['windows'][j]['output_minus_input_db'] for r in group]
                summaries[model][label].append(dict(click=j + 1, cases=len(group),
                    mean_absolute_error_db=float(np.mean(np.abs(errors))) if errors else None,
                    maximum_absolute_error_db=float(np.max(np.abs(errors))) if errors else None,
                    within_0p1_db=sum(abs(e) <= .1 for e in errors),
                    failures=[dict(case=r['id'], error_db=r['models'][model]['windows'][j]['output_minus_input_db'])
                              for r in group if not r['models'][model]['windows'][j]['within_0p1_db']]))
    lost, increases, clips = [], [], []
    for row in stationary:
        for j in [0, 2]:
            old, new = (row['models'][model]['windows'][j] for model in [current, candidate])
            detail = dict(case=row['id'], click=j + 1,
                          baseline_db=old['output_minus_input_db'], candidate_db=new['output_minus_input_db'])
            if old['within_0p1_db'] and not new['within_0p1_db']:
                lost.append(detail)
            if abs(new['output_minus_input_db']) - abs(old['output_minus_input_db']) > .02:
                increases.append(detail)
            if new['ceiling_channel_samples'] > old['ceiling_channel_samples']:
                clips.append(detail | dict(baseline_count=old['ceiling_channel_samples'], candidate_count=new['ceiling_channel_samples']))
    mix35 = [r for r in stationary if r['controls'][8] == 35.]
    mixmeans = {model: float(np.mean([abs(r['models'][model]['windows'][0]['output_minus_input_db']) for r in mix35]))
                for model in [current, candidate]}
    gates = dict(
        coverage32_stationary8_diagnostic=len(stationary) == 32 and len(rows) == 40,
        at_least_one_bracketed_stationary=bool(bracketed),
        every_bracketed_stationary_first_third_within_0p1_db=all(r['models'][candidate]['windows'][j]['within_0p1_db'] for r in bracketed for j in [0, 2]),
        no_current_stationary_0p1_db_pass_lost=not lost,
        mix35_first_mean_error_at_least50percent_lower=mixmeans[candidate] <= .5 * mixmeans[current],
        no_stationary_first_third_absolute_error_increase_over_0p02_db=not increases,
        no_stationary_first_third_clipped_count_increase=not clips,
        controls_finite_legal_unchanged=all(a['other_controls_unchanged'] and a['output_finite_in_range'] and a['return_matches_stored'] for r in rows for m in r['models'].values() for a in m['clicks']),
        zero_api_latency=all(v == 0 for r in rows for m in r['models'].values() for v in m['api_latencies']),
        paired_preclick_audio_bitexact=all(r['paired_preclick_audio_bitexact'] for r in rows),
        normal_and_sanitized_engineering=all(e['all_pass'] for e in engineering.values()),
        nonclick_all248_bitexact=nonclick['all248_bitexact'])
    return dict(complete=True, worker='W005', experiment='2x2 E056 shelf repair by fixed300ms covariance Quick Match interaction',
        development_eligible=all(gates.values()), verdict='QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if all(gates.values()) else 'REJECT_PROSPECTIVE_FUNCTIONAL_GATES',
        gates=gates, stationary_cases=len(stationary), bracketed_stationary_cases=len(bracketed),
        unbracketed_stationary_cases=[r['id'] for r in stationary if not r['endpoint_bracketed']],
        diagnostic_cases=len(rows)-len(stationary), summaries=summaries,
        lost_stationary_passes=lost, stationary_material_error_increases=increases,
        clipping_count_increases=clips, mix35_first_click_mean_absolute_error_db=mixmeans,
        interactions_retained_per_case=True, nonclick_parity=nonclick,
        installed_IDX_button_algorithm_measured=False, audible_identity_claim=False,
        new_reference_calls=0, audio_arrays_saved=0, added_audio_FIFO=False, api_latency_samples=0)


def run_nonclick():
    plan = R / 'NONCLICK-PLAN.json'
    result = subprocess.run([str(PYTHON), str(B/'SCORER.py'), '--plan', str(plan)], capture_output=True, text=True)
    (R/'nonclick.stdout').write_text(result.stdout)
    (R/'nonclick.stderr').write_text(result.stderr)
    assert result.returncode == 0, (result.returncode, result.stderr)
    scored = read(R/'nonclick248/RESULT.json')
    baseline = read(B/'BASELINE.json')
    checks = []
    for case in baseline['cases']:
        row = read(scored['cases'][case['name']]['path'])
        accepted = np.load(case['baseline_output'], mmap_mode='r', allow_pickle=False)
        raw = hashlib.sha256(accepted.tobytes()).hexdigest()
        checks.append(dict(case=case['name'], baseline_output_raw_sha256=raw,
                           candidate_output_raw_sha256=row['output_raw_sha256'], bitexact=raw == row['output_raw_sha256']))
        del accepted
    value = dict(complete=True, cases=len(checks), all248_bitexact=len(checks) == 248 and all(c['bitexact'] for c in checks), checks=checks,
                 shared_scorer_result_sha256=sha(R/'nonclick248/RESULT.json'))
    dump(R/'NONCLICK-PARITY.json', value)
    return {k:v for k,v in value.items() if k != 'checks'}


def main():
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    assert shutil.disk_usage(R).free >= 4*1024**3
    dump(R/'CONTINUATION-EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                 plan_sha256=sha(R/'PLAN-FREEZE.json'), no_processing_before_freeze=True))
    engineering = {}
    for name in ['engineering', 'engineering-sanitized']:
        env = os.environ.copy()
        env['ASAN_OPTIONS'] = 'detect_leaks=0'
        result = subprocess.run([str(R/name), str(R/'decimal-fixtures.txt')], capture_output=True, text=True, env=env)
        (R/(name+'-continuation.stdout')).write_text(result.stdout)
        (R/(name+'-continuation.stderr')).write_text(result.stderr)
        value = json.loads(result.stdout) if result.returncode == 0 else dict(all_pass=False)
        value.update(returncode=result.returncode, stderr=result.stderr,
                     original_failure_retained=True)
        engineering[name] = value
    dump(R/'ENGINEERING-RESULT.json', engineering)
    endpoints = []
    (R/'endpoint-cases').mkdir()
    for ix, case in enumerate(plan['cases']):
        x = np.load(case['input'], mmap_mode='r', allow_pickle=False)
        assert x.shape == (case['frames'], 2) and x.dtype == np.float32
        values = {str(output): render(plan['models']['A1B0_E056_ratio'], case, x, output) for output in [-30., 24.]}
        brackets = []
        for j in range(3):
            lo, hi = (values[str(output)]['windows'][j]['output_minus_input_db'] for output in [-30., 24.])
            brackets.append(lo is not None and hi is not None and min(lo, hi) <= 0 <= max(lo, hi))
        row = dict(id=case['id'], category=case['category'], endpoints=values,
                   window_brackets=brackets, endpoint_bracketed=bool(brackets[0] and brackets[2]))
        endpoints.append(row)
        dump(R/'endpoint-cases'/(case['id']+'.json'), row)
        del x
        print('ENDPOINT', ix+1, case['id'], row['endpoint_bracketed'], flush=True)
    dump(R/'FEASIBILITY.json', dict(complete=True, before_any_click_model_replay=True, cases=endpoints,
        limitation='Endpoint bracketing is a sufficient continuity criterion only. Unbracketed cases are not proved unreachable and never count as successes.'))
    feasibility_sha = sha(R/'FEASIBILITY.json')
    print('FEASIBILITY_SEALED', feasibility_sha, flush=True)
    rows = []
    (R/'functional-cases').mkdir()
    for ix, case in enumerate(plan['cases']):
        x = np.load(case['input'], mmap_mode='r', allow_pickle=False)
        models = {key: render(model, case, x) for key, model in plan['models'].items()}
        paired = all(models[f'A{a}B0_{shelf}_ratio']['preclick_raw_sha256'] == models[f'A{a}B1_{shelf}_covariance']['preclick_raw_sha256'] for a, shelf in [(0, 'f0'), (1, 'E056')])
        interactions = []
        for j in range(3):
            e = {key: model['windows'][j]['output_minus_input_db'] for key, model in models.items()}
            signed = (e['A1B1_E056_covariance']-e['A1B0_E056_ratio'])-(e['A0B1_f0_covariance']-e['A0B0_f0_ratio'])
            absolute = (abs(e['A1B1_E056_covariance'])-abs(e['A1B0_E056_ratio']))-(abs(e['A0B1_f0_covariance'])-abs(e['A0B0_f0_ratio']))
            interactions.append(dict(click=j+1, signed_error_interaction_db=signed, absolute_error_interaction_db=absolute))
        row = dict(id=case['id'], category=case['category'], controls=case['controls'],
                   endpoint_bracketed=endpoints[ix]['endpoint_bracketed'], models=models,
                   paired_preclick_audio_bitexact=paired, interactions=interactions)
        rows.append(row)
        dump(R/'functional-cases'/(case['id']+'.json'), row)
        del x
        print('FUNCTIONAL', ix+1, case['id'], [w['output_minus_input_db'] for w in models['A1B1_E056_covariance']['windows']], flush=True)
    dump(R/'FUNCTIONAL-RESULT.json', dict(complete=True, feasibility_sha256=feasibility_sha, cases=rows))
    nonclick = run_nonclick()
    result = summarize(rows, engineering, nonclick)
    assert sha(R/'FEASIBILITY.json') == feasibility_sha
    verify(plan['pins'])
    result['all_frozen_pins_unchanged'] = True
    dump(R/'RESULT.json', result)
    print(result['verdict'], json.dumps(result['gates']), flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        path = R/'CONTINUATION-ERROR.json'
        if not path.exists():
            dump(path, dict(error=repr(error), traceback=traceback.format_exc()))
        raise
