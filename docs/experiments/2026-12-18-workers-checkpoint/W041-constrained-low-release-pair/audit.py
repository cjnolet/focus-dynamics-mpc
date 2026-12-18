from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib, json, math, struct

R = Path(__file__).resolve().parent
read = lambda p:json.loads(Path(p).read_text())
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan = read(R/'PLAN-FREEZE.json')
training = read(R/'TRAINING-RESULT.json')
measured = read(R/'MEASURED-RESULT.json')
sys.path.insert(0,str(R))
import run as runner


def independent_halton(index, base):
    # Independent digit construction using integer place divisors.
    numerator, denominator = 0, 1
    while index:
        index, digit = divmod(index,base)
        numerator = numerator*base+digit
        denominator *= base
    return numerator/denominator


def checked_rows(rows):
    strict=[];material=[];clips=[];positive=0;record_count=0
    for name,row in rows.items():
        if not row.get('finite',True):
            continue
        local_s=[];local_m=[];local_c=[]
        for index,(old,new) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            record_count += 1
            for key in ['kind','label','bounds','quantity','reference_rms','reference_zero_energy',
                        'relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored']:
                assert old.get(key) == new.get(key),(name,index,key)
            assert new['strict'] == (new['relative_rms']<=1e-4 and new['peak_error']<=1e-4)
            if old['strict'] and not new['strict']:
                local_s.append(index);strict.append((name,index))
            if any(new[k]-old[k] > max(.001,.05*old[k])+t for k,t in [('relative_rms',1e-10),('peak_error',1e-8)]):
                local_m.append(index);material.append((name,index))
            positive += any(new[k]>old[k] for k in ['absolute_rms','relative_rms','peak_error'])
        for convention,count in row['baseline']['unexpected_clipped_channel_samples'].items():
            if row['candidate']['unexpected_clipped_channel_samples'][convention] > count:
                local_c.append(convention);clips.append((name,convention))
        assert local_s == [s['record'] for s in row['checks']['strict_losses']]
        assert local_m == [s['record'] for s in row['checks']['material_regressions']]
        assert local_c == [s['convention'] for s in row['checks']['clipping_count_increases']]
    return strict,material,clips,positive,record_count


def independent_means(rows,names):
    return {version:{key:math.fsum(rows[n][version]['records'][0][key] for n in names)/len(names)
            for key in ['absolute_rms','relative_rms','peak_error']} for version in ['baseline','candidate']}


design=[]
for beta in [.5,.75,1.]:
    for gamma in [1.,1.05,1.1]:
        design.append((beta,gamma))
for i in range(1,13):
    design.append((.5+independent_halton(i,2),1.+independent_halton(i,3)))
for i in range(1,13):
    design.append((.5+.25*independent_halton(i,2),1.+.1*independent_halton(i,3)))
assert len(design)==33
trace=training['training_trace'];assert len(trace)==33
original=(R/'prototype/include/focus/dynamics.hpp').read_text()
training_records=0;unchanged_headers=0;max_mean_roundoff=0.
for index,trial in enumerate(trace):
    assert trial['trial']==index
    # Halton summation order can differ by one binary64 ULP from exact rational
    # rounding; the frozen iterative design is the execution authority.
    assert all(abs(a-b)<=5e-16 for a,b in zip(design[index],(trial['beta'],trial['gamma'])))
    assert (trial['beta'],trial['gamma'])==(plan['design'][index]['beta'],plan['design'][index]['gamma'])
    assert trial['beta_bits']==struct.unpack('Q',struct.pack('d',trial['beta']))[0]
    assert trial['gamma_bits']==struct.unpack('Q',struct.pack('d',trial['gamma']))[0]
    source=read(Path(trial['source'])/'SOURCE.json')
    assert source['beta_bits']==trial['beta_bits'] and source['gamma_bits']==trial['gamma_bits']
    assert sha(trial['library'])==trial['library_sha256']==source['library_sha256']
    header=Path(trial['source'])/'include/focus/dynamics.hpp'
    assert sha(header)==source['header_sha256']
    assert header.read_text()==runner.model_source(original,trial['beta'],trial['gamma'])
    for p in (R/'prototype/include').rglob('*'):
        if p.is_file() and p.name!='dynamics.hpp':
            assert sha(Path(trial['source'])/'include'/p.relative_to(R/'prototype/include'))==sha(p)
            unchanged_headers += 1
    rows=trial['cases'];strict,material,clips,positive,records=checked_rows(rows)
    training_records += records
    reasons=trial['infeasible_reasons']
    assert strict==[(x['case'],x['record']) for x in reasons['strict_losses']]
    assert material==[(x['case'],x['record']) for x in reasons['material_regressions']]
    assert clips==[(x['case'],x['convention']) for x in reasons['clipping_count_increases']]
    if trial['finite']:
        names=[c['name'] for c in plan['training_cases']]
        expected=math.fsum(rows[n]['error_energy']/rows[n]['reference_energy'] for n in names)/5
        assert trial['objective']==expected
        m=independent_means(rows,names)
        for v in m:
            for k in m[v]:
                delta=abs(m[v][k]-trial['primary_means'][v][k]);max_mean_roundoff=max(max_mean_roundoff,delta)
                assert delta<1e-15
        # Use original frozen arithmetic values for tolerance decisions; fsum
        # reconstruction is separately bounded above and is not a gate change.
        means=trial['primary_means']
        expected_fail=[k for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]
                       if means['candidate'][k]>means['baseline'][k]+t]
        assert expected_fail==[x['metric'] for x in reasons['mean_protection_failures']]
    feasible=bool(trial['finite'] and not any(reasons.values()))
    assert feasible==trial['feasible']
    if index==0:
        assert all(row['exact_original_baseline_scalar_score'] for row in rows.values())
        assert sha(trial['library'])==read(R.parent/'BASELINE.json')['library_sha256']
        assert header.read_text()==original
feasible=[t for t in trace if t['feasible']]
best=min(feasible,key=lambda t:(t['objective'],t['trial']))
assert best['trial']==training['selected_trial']==measured['selected_trial']
freeze=read(R/'CANDIDATE-FREEZE.json')
assert freeze['reserved_render_count_so_far']==0
assert sha(R/'candidate/libcandidate.dylib')==best['library_sha256']
assert (R/'candidate/include/focus/dynamics.hpp').read_text()==runner.model_source(original,best['beta'],best['gamma'])
panel=read(R/'reserved-validation/RESULT.json')
rows={n:read(item['path']) for n,item in panel['cases'].items()}
strict,material,clips,positive,records=checked_rows(rows)
assert strict==[(x['case'],x['record']) for x in panel['strict_losses']]
assert material==[(x['case'],x['record']) for x in panel['material_regressions']]
assert clips==[(x['case'],x['convention']) for x in panel['clipping_count_increases']]
assert positive==panel['positive_delta_record_count']
for key,names in [('panel_means',plan['reserved_panel']),('target_means',plan['reserved_target_cases'])]:
    m=independent_means(rows,names)
    for v in m:
        for k in m[v]:
            delta=abs(m[v][k]-panel[key][v][k]);max_mean_roundoff=max(max_mean_roundoff,delta)
            assert delta<1e-15
tm=panel['target_means'];pm=panel['panel_means']
target=bool(tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms']
            and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10
            and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8)
gates=bool(not(strict or material or clips or panel['invalid_cases']) and
           all(pm['candidate'][k]<=pm['baseline'][k]+t for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]))
assert target==panel['primary_target_pass'] and gates==panel['panel_regression_gates_pass']
for pins in [plan['pins'],freeze['pins']]:
    for path,digest in pins.items():
        assert sha(path)==digest,path
assert not [p for p in R.rglob('*') if p.suffix in ['.npy','.f32','.f64','.wav','.flac','.aiff']]
result=dict(complete=True,passed=True,same_worker_saved_scalar_source_audit=True,second_waveform_render=False,
    design_positions_checked=33,trial_streams=165,training_records=training_records,
    feasible_trials=[t['trial'] for t in feasible],selected_trial=best['trial'],
    reserved_cases=len(rows),reserved_records=records,strict_losses=len(strict),material_records=len(material),
    clipping_entries=len(clips),positive_delta_records=positive,unchanged_other_header_comparisons=unchanged_headers,
    maximum_fsum_mean_roundoff=max_mean_roundoff,all_pins_unchanged=True,candidate_audio_arrays_saved=0)
with (R/'AUDIT.json').open('x') as f:
    f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('W041_AUDIT_PASS',best['trial'],len(strict),len(material),len(clips),flush=True)
