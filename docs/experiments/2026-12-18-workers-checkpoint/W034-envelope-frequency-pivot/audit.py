from pathlib import Path
import sys
sys.dont_write_bytecode=True
import difflib,json,math
import numpy as np
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump
ORIGINAL='timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'
def main():
    plan=read(R/'PLAN-FREEZE.json');m=read(R/'MEASURED-RESULT.json');t=read(R/'TRAINING-RESULT.json');trace=t['training_trace']
    failures=[];checks=0
    def check(ok,tag):
        nonlocal checks
        checks+=1
        if not ok:failures.append(tag)
    for p,h in plan['pins'].items():check(sha(p)==h,'planpin:'+p)
    for p,h in read(R/'CANDIDATE-FREEZE.json')['pins'].items():check(sha(p)==h,'candidatepin:'+p)
    check(len(trace)==16,'trialcount');expected=[math.log2(500.),math.log2(125.),math.log2(4000.)]
    a,b=math.log2(125.),math.log2(4000.);phi=(math.sqrt(5.)-1.)/2.;c,d=b-phi*(b-a),a+phi*(b-a)
    expected.extend([c,d]);fc,fd=trace[3]['objective'],trace[4]['objective']
    for ix in range(5,16):
        if fc<=fd:b,d,fd=d,c,fc;c=b-phi*(b-a);expected.append(c);fc=trace[ix]['objective']
        else:a,c,fc=c,d,fd;d=a+phi*(b-a);expected.append(d);fd=trace[ix]['objective']
    original=(C.SOURCE/'include/focus/dynamics.hpp').read_text()
    for ix,row in enumerate(trace):
        check(row['trial']==ix and row['log2_coordinate']==expected[ix],f'position{ix}')
        check(125.<=row['pivot_hz']<=4000.,f'domain{ix}')
        folder=Path(row['source']);src=(folder/'include/focus/dynamics.hpp').read_text()
        if row['pivot_hz']==500.:check(src==original,'baseline_source');check(row['library_sha256']==read(ROOT/'BASELINE.json')['library_sha256'],'baseline_lib')
        else:
            requested=[500.,125.,4000.][ix] if ix<3 else 2.**expected[ix]
            actual=float(np.float32(requested));literal=actual.hex()+'f';bits=int(np.asarray(actual,dtype=np.float32).view(np.uint32))
            check(row['pivot_hz']==actual and row['cpp_literal']==literal and row['pivot_binary32_bits']==bits,f'binary32literal{ix}')
            expected_source=original.replace(ORIGINAL,'timeFactor[b]=std::max(1.f,std::sqrt('+literal+'/frequency[b]));')
            check(src==expected_source,f'source{ix}')
        for p in (folder/'include').rglob('*'):
            if p.is_file() and p.name!='dynamics.hpp':check(sha(p)==sha(C.SOURCE/'include'/p.relative_to(folder/'include')),f'otherheader{ix}:{p.name}')
        check(sha(row['library'])==row['library_sha256'],f'library{ix}')
        obj=math.fsum(z['error_energy']/z['reference_energy'] for z in row['cases'])/4
        check(obj==row['objective'],f'objective{ix}')
        check(all(z['finite'] for z in row['cases']),f'finite{ix}')
    check(all(z['exact_original_baseline_scalar_score'] for z in trace[0]['cases']),'allfour_baseline_exact')
    best=min(trace,key=lambda r:(r['objective'],r['trial']))
    check(best['trial']==t['selected_trial'] and best['pivot_hz']==t['selected_pivot_hz'],'selection')
    check(sha(R/'candidate/libcandidate.dylib')==best['library_sha256'],'candidate_exact_lib')
    check(sha(R/'candidate/include/focus/dynamics.hpp')==sha(Path(best['source'])/'include/focus/dynamics.hpp'),'candidate_exact_source')
    v=m['validation'];rows={};strict=[];material=[];clips=[];positive=[];record_count=0;flagchecks=0
    for name in plan['reserved_panel']:
        z=read(R/'reserved-validation/cases'/(name+'.json'));rows[name]=z
        check(sha(R/'reserved-validation/cases'/(name+'.json'))==v['cases'][name]['sha256'],'casepin:'+name)
        for ix,(old,new) in enumerate(zip(z['baseline']['records'],z['candidate']['records'])):
            record_count+=1
            check(all(old.get(k)==new.get(k) for k in ['label','kind','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored']),'record_metadata:'+name+':'+str(ix));flagchecks+=1
            check(new['strict']==(new['relative_rms']<=1e-4 and new['peak_error']<=1e-4),'strictdefinition:'+name+':'+str(ix))
            if old['strict'] and not new['strict']:strict.append((name,ix))
            if new['relative_rms']-old['relative_rms']>max(.001,.05*old['relative_rms'])+1e-10 or new['peak_error']-old['peak_error']>max(.001,.05*old['peak_error'])+1e-8:material.append((name,ix))
            if any(new[k]>old[k] for k in ['relative_rms','absolute_rms','peak_error']):positive.append((name,ix))
        for threshold,old in z['baseline']['unexpected_clipped_channel_samples'].items():
            if z['candidate']['unexpected_clipped_channel_samples'][threshold]>old:clips.append((name,threshold))
    check(strict==[(z['case'],z['record']) for z in v['strict_losses']],'strictlist')
    check(material==[(z['case'],z['record']) for z in v['material_regressions']],'materiallist')
    check(clips==[(z['case'],z['convention']) for z in v['clipping_count_increases']],'cliplist')
    maxmean=0.
    for names,kind in [(plan['reserved_panel'],'panel_means'),(plan['reserved_target_cases'],'target_means')]:
        for version in ['baseline','candidate']:
            for key in ['absolute_rms','relative_rms','peak_error']:
                val=math.fsum(rows[n][version]['records'][0][key] for n in names)/len(names)
                err=abs(val-v[kind][version][key]);maxmean=max(maxmean,err);check(err<=1e-15,kind+version+key)
    pm=v['panel_means'];tm=v['target_means']
    target=tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    meanpass=all(pm['candidate'][k]<=pm['baseline'][k]+tol for k,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    check(target==v['primary_target_pass'],'targetdecision')
    check((not(strict or material or clips or v['invalid_cases']) and meanpass and all(C.means_pass(z) for z in v['nested_means'].values()))==v['panel_regression_gates_pass'],'regressiondecision')
    audio=[str(p) for p in R.rglob('*') if p.is_file() and p.suffix.lower() in ['.npy','.f64','.f32','.wav','.aif','.flac','.mp3']]
    check(not audio,'no_saved_audio')
    result=dict(complete=True,all_pass=not failures,checks=checks,failures=failures,independent_same_worker_saved_scalar_source_audit=True,not_independent_capture=True,
        record_count=record_count,reference_metadata_checks=flagchecks,strict_losses=len(strict),material_regressions=len(material),clipping_entries=len(clips),positive_delta_records=len(positive),positive_delta_record_keys=[dict(case=n,record=ix) for n,ix in positive],maximum_fsum_mean_difference=maxmean,no_saved_audio=not audio)
    dump(R/'AUDIT.json',result);assert not failures,failures
if __name__=='__main__':main()
