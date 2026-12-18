from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json, math

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p, x):
    with Path(p).open('x') as f:
        f.write(json.dumps(x, indent=2, allow_nan=False)+'\n')


def main():
    plan = read(R / 'PLAN-FREEZE.json')
    measured = read(R / 'MEASURED-RESULT.json')
    trained = read(R / 'TRAINING-RESULT.json')
    candidate = read(R / 'CANDIDATE-FREEZE.json')
    baseline = read(R.parent / 'BASELINE.json')
    by = {c['name']: c for c in baseline['cases']}
    for pins in [plan['pins'], candidate['pins']]:
        for p, h in pins.items():
            assert sha(p) == h, p
    trace = trained['training_trace']
    assert len(trace) == 16 and [t['trial'] for t in trace] == list(range(16))
    assert [t['alpha'] for t in trace[:3]] == [1., .5, 4.]
    phi = (math.sqrt(5.)-1.)/2.
    a, b = .5, 4.
    c, d = b-phi*(b-a), a+phi*(b-a)
    assert trace[3]['alpha'] == c and trace[4]['alpha'] == d
    fc, fd = trace[3]['objective'], trace[4]['objective']
    for index in range(5, 16):
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b-phi*(b-a)
            assert trace[index]['alpha'] == c
            fc = trace[index]['objective']
        else:
            a, c, fc = c, d, fd
            d = a+phi*(b-a)
            assert trace[index]['alpha'] == d
            fd = trace[index]['objective']
    selected = min(trace, key=lambda t: (t['objective'], abs(t['alpha']-1.), t['trial']))
    assert selected['trial'] == trained['selected_trial'] == candidate['selected_trial']
    assert selected['alpha'] == trained['selected_alpha'] == candidate['selected_alpha']
    source_header = (Path(baseline['source']) / 'include/focus/dynamics.hpp').read_text()
    needles = [
        'attackTable[b][k]=float(1.-std::exp(-1./(double(sr)*ms*.001*double(timeFactor[b]))));',
        'releaseTable[b][k]=float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(timeFactor[b]))));']
    assert all(source_header.count(s) == 1 for s in needles)
    source_checks = 0
    training_names = [c['name'] for c in plan['training_cases']]
    assert len(training_names) == len(set(training_names)) == 4
    assert not set(training_names).intersection(plan['reserved_panel'])
    for trial in trace:
        folder = Path(trial['source'])
        assert read(folder / 'TRAINING.json') == trial
        assert sha(trial['library']) == trial['library_sha256']
        assert [c['case'] for c in trial['cases']] == training_names
        assert all(c['finite'] for c in trial['cases'])
        for c in trial['cases']:
            assert c['reference_energy'] > 0.
            assert c['relative_mean_squared_error'] == c['error_energy']/c['reference_energy']
        objective = math.fsum(c['relative_mean_squared_error'] for c in trial['cases'])/4
        assert objective == trial['objective']
        expected = source_header
        if trial['alpha'] != 1.:
            for needle in needles:
                expected = expected.replace(needle, needle.replace('double(timeFactor[b])',
                    'double(timeFactor[b])*'+format(trial['alpha'], '.17g')))
        assert (folder / 'include/focus/dynamics.hpp').read_text() == expected
        for p in (R / 'prototype/include').rglob('*'):
            if p.is_file() and p.name != 'dynamics.hpp':
                assert sha(p) == sha(folder / 'include' / p.relative_to(R / 'prototype/include'))
                source_checks += 1
    assert all(c['exact_original_baseline_scalar_score'] for c in trace[0]['cases'])
    assert sha(trace[0]['library']) == baseline['library_sha256']
    assert sha(R / 'candidate/libcandidate.dylib') == selected['library_sha256']
    assert (R / 'candidate/include/focus/dynamics.hpp').read_bytes() == (Path(selected['source']) / 'include/focus/dynamics.hpp').read_bytes()
    folder = Path(measured['validation_folder'])
    saved = read(folder / 'RESULT.json')
    execution = read(folder / 'EXECUTION-FREEZE.json')
    assert execution['pins'][str(R / 'CANDIDATE-FREEZE.json')] == sha(R / 'CANDIDATE-FREEZE.json')
    assert datetime.datetime.fromisoformat(candidate['created_utc']) < datetime.datetime.fromisoformat(execution['created_utc'])
    names = list(saved['cases'])
    assert names[:len(plan['reserved_panel'])] == plan['reserved_panel']
    assert len(names) == (248 if saved['full248_evaluated'] else len(plan['reserved_panel']))
    rows = {};strict=[];material=[];clips=[];positive=[];records=0;zero=0;frames=0
    for name in names:
        path = folder / 'cases' / (name+'.json')
        assert sha(path) == saved['cases'][name]['sha256']
        row = read(path);rows[name] = row;frames += by[name]['frames']
        assert row['baseline'] == by[name]['baseline']
        assert len(row['baseline']['records']) == len(row['candidate']['records'])
        for index, (old, new) in enumerate(zip(row['baseline']['records'], row['candidate']['records'])):
            records += 1
            assert all(old.get(k) == new.get(k) for k in ['kind','label','bounds','quantity'])
            assert new['strict'] == (new['relative_rms'] <= 1e-4 and new['peak_error'] <= 1e-4)
            for k in ['reference_rms','reference_zero_energy','relative_rms_defined',
                      'relative_rms_denominator','relative_rms_denominator_floored']:
                assert old[k] == new[k], (name, index, k)
            zero += new['reference_zero_energy']
            if old['strict'] and not new['strict']:
                strict.append((name, index))
            if any(new[k]-old[k] > max(.001,.05*old[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):
                material.append((name, index))
            deltas = {k:new[k]-old[k] for k in ['absolute_rms','relative_rms','peak_error'] if new[k] > old[k]}
            if deltas:
                positive.append(dict(case=name, record=index, deltas=deltas))
        for threshold, old in row['baseline']['unexpected_clipped_channel_samples'].items():
            new = row['candidate']['unexpected_clipped_channel_samples'][threshold]
            if new > old:
                clips.append((name, threshold))
    assert strict == [(r['case'],r['record']) for r in saved['strict_losses']]
    assert material == [(r['case'],r['record']) for r in saved['material_regressions']]
    assert clips == [(r['case'],r['convention']) for r in saved['clipping_count_increases']]
    independently_reduced = {}
    panel_saved = read(folder / 'PANEL.json')
    mean_delta = 0.
    for label, group in [('panel',plan['reserved_panel']),('target',plan['reserved_target_cases'])]:
        m = {version: {k:math.fsum(rows[n][version]['records'][0][k] for n in group)/len(group)
             for k in ['absolute_rms','relative_rms','peak_error']} for version in ['baseline','candidate']}
        independently_reduced[label] = m
        for version in m:
            for k in m[version]:
                delta = abs(m[version][k]-panel_saved[label+'_means'][version][k])
                mean_delta = max(mean_delta,delta)
                assert delta <= 2e-15
    target = independently_reduced['target']
    target_pass = (target['candidate']['absolute_rms'] <= .99*target['baseline']['absolute_rms']
        and target['candidate']['relative_rms'] <= .99*target['baseline']['relative_rms']+1e-10
        and target['candidate']['peak_error'] <= target['baseline']['peak_error']+1e-8)
    assert target_pass == saved['primary_target_pass']
    panel = independently_reduced['panel']
    means_pass = all(panel['candidate'][k] <= panel['baseline'][k]+tol
                     for k,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    assert saved['panel_regression_gates_pass'] == (not(strict or material or clips) and means_pass)
    dense = [str(p) for p in R.rglob('*') if p.is_file() and p.suffix in ['.npy','.npz','.f32','.f64','.wav','.aiff','.flac']]
    assert not dense
    engineering = read(R / 'ENGINEERING-RESULT.json')
    assert engineering['all_pass'] and all(e['passed'] for e in engineering['runs'])
    assert engineering['runs'][0]['detail'] == engineering['runs'][1]['detail']
    summary = dict(complete=True, passed=True,
        audit_scope='Independent same-worker saved-scalar/source/budget/gate audit; no waveform rerender or new oracle.',
        trial_count=16, training_case_count=4, original_baseline_training_scores_exact=True,
        selected_candidate_source_library_exact=True, other_header_comparisons=source_checks,
        reserved_original_bounds_and_reference_flags_unchanged=True,
        reserved_streams=len(names), reserved_stereo_frames=frames, reserved_records=records, zero_reference_records=zero,
        original_named=saved['coverage']['original_named'], supplemental_aliases=saved['coverage']['supplemental_prefix_aliases'],
        strict_losses=len(strict), material_records=len(material),
        material_supplemental_aliases=sum(rows[n]['candidate']['records'][i]['kind']=='supplemental_alias' for n,i in material),
        clipping_count_entries=len(clips), clipping_count_cases=len(set(n for n,t in clips)),
        positive_delta_records=len(positive), positive_deltas=positive, primary_target_pass=target_pass,
        independent_fsum_means=independently_reduced, maximum_mean_reduction_difference=mean_delta,
        candidate_audio_arrays_saved=0, no_new_reference_queries=True,
        source_pins_unchanged=True, no_after_reserved_variant=True)
    dump(R / 'AUDIT.json', summary)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
