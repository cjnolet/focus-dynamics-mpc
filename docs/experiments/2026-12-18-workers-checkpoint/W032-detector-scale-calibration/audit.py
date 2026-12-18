from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json,math,re,struct
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan=read(R/'PLAN-FREEZE.json');training=read(R/'TRAINING-RESULT.json');measured=read(R/'MEASURED-RESULT.json')
trace=training['training_trace'];assert len(trace)==16
positions=[1.00953175,.9,1.1];a,b=.9,1.1;phi=(math.sqrt(5)-1)/2;c,d=b-phi*(b-a),a+phi*(b-a);positions += [c,d];ic,id=3,4
for _ in range(11):
    if trace[ic]['objective']<=trace[id]['objective']:
        b,d,id=d,c,ic;c=b-phi*(b-a);ic=len(positions);positions.append(c)
    else:
        a,c,ic=c,d,id;d=a+phi*(b-a);id=len(positions);positions.append(d)
original=(R/'prototype/include/focus/dynamics.hpp').read_text();pat=r'static constexpr float detectorScale\s*=\s*[^;]+;'
unchanged=0
for i,t in enumerate(trace):
    assert t['trial']==i and t['scale']==positions[i]
    actual=struct.unpack('f',struct.pack('f',t['scale']))[0]
    bits=struct.unpack('I',struct.pack('f',actual))[0]
    assert t['actual_float_scale']==actual and t['actual_float_bits']==bits
    source=read(Path(t['source'])/'SOURCE.json');assert source['actual_float_scale']==actual and source['actual_float_bits']==bits
    assert sha(t['library'])==t['library_sha256']==source['library_sha256']
    header=Path(t['source'])/'include/focus/dynamics.hpp';current=header.read_text()
    assert sha(header)==source['header_sha256']
    assert re.sub(pat,'SCALE',original)==re.sub(pat,'SCALE',current)
    parsed=float(re.search(pat,current)[0].split('=')[1].strip()[:-2])
    assert struct.pack('f',parsed)==struct.pack('f',actual)
    for p in (R/'prototype/include').rglob('*'):
        if p.is_file() and p.name!='dynamics.hpp':assert sha(Path(t['source'])/'include'/p.relative_to(R/'prototype/include'))==sha(p);unchanged+=1
    objective=math.fsum(c['error_energy']/c['reference_energy'] for c in t['cases'])/4
    assert objective==t['objective']
    if i==0:
        baseline=read(R.parent/'BASELINE.json')
        assert sha(t['library'])==baseline['library_sha256'] and current==original
        assert all(c['exact_original_baseline_scalar_score'] for c in t['cases'])
best=min(trace,key=lambda t:(t['objective'],t['trial']));assert best['trial']==training['selected_trial']
freeze=read(R/'CANDIDATE-FREEZE.json');assert freeze['reserved_render_count_so_far']==0
assert freeze['actual_float_bits']==best['actual_float_bits']
assert sha(R/'candidate/libcandidate.dylib')==best['library_sha256']
panel=read(R/'reserved-validation/RESULT.json');strict=[];material=[];clips=[];rows=[];positive=0;zeros=0;records=0
for name in plan['reserved_panel']:
    row=read(R/'reserved-validation/cases'/(name+'.json'));rows.append(row)
    old,new=row['baseline'],row['candidate'];assert len(old['records'])==len(new['records'])
    local_s=[];local_m=[]
    for ix,(x,y) in enumerate(zip(old['records'],new['records'])):
        records+=1
        for flag in ['reference_zero_energy','relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored']:assert x[flag]==y[flag]
        for key in ['kind','label','bounds','quantity']:assert x.get(key)==y.get(key)
        assert y['strict']==(y['relative_rms']<=1e-4 and y['peak_error']<=1e-4)
        zeros+=y['reference_zero_energy']
        positive+=any(y[k]>x[k] for k in ['relative_rms','absolute_rms','peak_error'])
        if x['strict'] and not y['strict']:local_s.append(ix);strict.append((name,ix))
        if any(y[k]-x[k]>max(.001,.05*x[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):local_m.append(ix);material.append((name,ix))
    assert local_s==[z['record'] for z in row['checks']['strict_losses']]
    assert local_m==[z['record'] for z in row['checks']['material_regressions']]
    for convention,count in old['unexpected_clipped_channel_samples'].items():
        if new['unexpected_clipped_channel_samples'][convention]>count:clips.append((name,convention))
assert strict==[(x['case'],x['record']) for x in panel['strict_losses']]
assert material==[(x['case'],x['record']) for x in panel['material_regressions']]
assert clips==[(x['case'],x['convention']) for x in panel['clipping_count_increases']]
max_mean_delta=0.
for target,names in [('panel_means',plan['reserved_panel']),('target_means',plan['reserved_target_cases'])]:
    selected=[r for r in rows if r['case'] in names]
    for v in ['baseline','candidate']:
        for k in ['absolute_rms','relative_rms','peak_error']:
            independent=math.fsum(r[v]['records'][0][k] for r in selected)/len(selected)
            delta=abs(independent-panel[target][v][k]);max_mean_delta=max(delta,max_mean_delta);assert delta<1e-15
target=panel['target_means'];target_pass=target['candidate']['absolute_rms']<=.99*target['baseline']['absolute_rms'] and target['candidate']['relative_rms']<=.99*target['baseline']['relative_rms']+1e-10 and target['candidate']['peak_error']<=target['baseline']['peak_error']+1e-8
assert bool(target_pass)==panel['primary_target_pass']
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in freeze['pins'].items():assert sha(p)==h,p
assert not [p for p in R.rglob('*') if p.suffix in ['.npy','.f64','.f32','.wav','.flac']]
result=dict(complete=True,passed=True,independent_saved_scalar_source_audit=True,second_waveform_render=False,optimizer_positions_checked=16,unchanged_other_header_comparisons=unchanged,selected_trial=best['trial'],records=records,strict_losses=len(strict),material_records=len(material),clipping_entries=len(clips),positive_delta_records=positive,zero_reference_records=zeros,maximum_fsum_mean_roundoff=max_mean_delta,all_pins_unchanged=True,candidate_audio_arrays_saved=0)
with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('AUDIT_PASS',len(strict),len(material),len(clips),flush=True)
