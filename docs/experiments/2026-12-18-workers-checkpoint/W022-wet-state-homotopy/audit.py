from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,collections,datetime,hashlib,json,math,subprocess
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
sha,read,dump=C.sha,C.read,C.dump

def main():
    plan=read(R/'PLAN-FREEZE.json');train=read(R/'TRAINING-RESULT.json');v=read(R/'reserved-validation/RESULT.json');b=read(ROOT/'BASELINE.json');trace=train['training_trace'];by={c['name']:c for c in b['cases']}
    for p,h in plan['pins'].items():assert sha(p)==h,p
    cf=read(R/'CANDIDATE-FREEZE.json')
    for p,h in cf['pins'].items():assert sha(p)==h,p
    correction=read(R/'REPORTING-CORRECTION-FREEZE.json');assert sha(R/'run_v2.py')==correction['corrected_runner_sha256']
    assert len(trace)==14 and [trace[j]['alpha'] for j in [0,1]]==[0.,1.]
    # Independent golden-step replay of saved scalar outcomes; no DSP execution.
    lo,hi=0.,1.;invphi=(math.sqrt(5.)-1.)/2.
    c=hi-invphi*(hi-lo);d=lo+invphi*(hi-lo)
    assert trace[2]['alpha']==c and trace[3]['alpha']==d
    fc,fd=trace[2]['objective'],trace[3]['objective']
    positions=[0.,1.,c,d]
    for row in trace[4:]:
        if fc<=fd:
            hi,d,fd=d,c,fc;c=hi-invphi*(hi-lo);positions.append(c);assert row['alpha']==c;fc=row['objective']
        else:
            lo,c,fc=c,d,fd;d=lo+invphi*(hi-lo);positions.append(d);assert row['alpha']==d;fd=row['objective']
    for row in trace:
        assert row['objective']==math.fsum(q['mean_squared_error'] for q in row['cases'])/2
        sf=read(Path(row['source'])/'SOURCE-FREEZE.json')
        for p,h in sf['pins'].items():assert sha(p)==h,p
        assert row['alpha']==sf['alpha'] and sha(row['library'])==row['library_sha256']
        for p in (Path(row['source'])/'include/focus').glob('*.hpp'):
            if p.name=='homotopy_alpha.hpp':assert p.read_text()=='#pragma once\nnamespace focus {inline constexpr double homotopyAlpha='+format(row['alpha'],'.17g')+';}\n'
            else:assert sha(p)==sha(R/'prototype/include/focus'/p.name)
        for case in row['cases']:
            value=case['full_score']['records'][0]['absolute_rms'];assert abs(value*value-case['mean_squared_error'])<=1e-18
    best=min(trace,key=lambda q:(q['objective'],q['alpha'],q['trial']))
    assert best['trial']==train['selected_trial']==cf['selected_trial']
    assert best['alpha']==train['selected_alpha']==cf['selected_alpha']
    assert sha(R/'candidate/libcandidate.dylib')==best['library_sha256']
    for p in (R/'candidate/include/focus').glob('*.hpp'):assert sha(p)==sha(Path(best['source'])/'include/focus'/p.name)
    # Shared source stages are byte-identical except explicit branch plumbing.
    unchanged=[]
    for p in (C.SOURCE/'include/focus').glob('*.hpp'):
        if p.name!='dynamics.hpp':assert sha(p)==sha(R/'candidate/include/focus'/p.name);unchanged.append(p.name)
    phy=(ROOT.parent/'parallel20c/04-physical-svf/source/include/focus/live_shelf.hpp').read_text().replace('namespace focus::live {','namespace focus::physical {',1)
    assert phy==(R/'candidate/include/focus/physical_shelf.hpp').read_text()
    # Independently recompute every unchanged gate from saved scalar records.
    strict=[];material=[];clips=[];positive=[];rows={};totals=collections.Counter();bycase=collections.Counter();zero=0;aliases=0;strict_baseline=0
    for name,entry in v['cases'].items():
        p=Path(entry['path']);assert sha(p)==entry['sha256'];row=read(p);rows[name]=row
        assert row['baseline']==by[name]['baseline']
        for ix,(a,z) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            for key in ['kind','label','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored','reference_rms']:assert a[key]==z[key],(name,ix,key)
            zero+=a['reference_zero_energy'];strict_baseline+=a['strict'];aliases+=a['kind']=='supplemental_alias';totals['records']+=1
            if a['strict'] and not z['strict']:strict.append((name,ix))
            fail=False
            for key,slack in [('relative_rms',1e-10),('peak_error',1e-8)]:
                if z[key]-a[key]>max(.001,.05*a[key])+slack:fail=True
            if fail:material.append((name,ix));bycase[name]+=1;totals['material_aliases']+=a['kind']=='supplemental_alias'
            if any(z[k]>a[k] for k in ['absolute_rms','relative_rms','peak_error']):positive.append((name,ix))
        for t,a in row['baseline']['unexpected_clipped_channel_samples'].items():
            z=row['candidate']['unexpected_clipped_channel_samples'][t]
            if z>a:clips.append((name,t,a,z))
    assert strict==[(q['case'],q['record']) for q in v['strict_losses']]
    assert material==[(q['case'],q['record']) for q in v['material_regressions']]
    assert clips==[(q['case'],q['convention'],q['baseline'],q['candidate']) for q in v['clipping_count_increases']]
    assert positive==[(q['case'],q['record']) for q in v['all_positive_delta_records']]
    assert list(rows)==plan['reserved_panel'] and len(rows)==19 and set(plan['training_names']).isdisjoint(rows)
    means={};maxmeanerror=0.
    for label,names in [('panel',plan['reserved_panel']),('target',plan['reserved_target_cases'])]:
        m={version:{k:math.fsum(rows[n][version]['records'][0][k] for n in names)/len(names) for k in ['absolute_rms','relative_rms','peak_error']} for version in ['baseline','candidate']}
        means[label]=m
        for version in m:
            for key in m[version]:maxmeanerror=max(maxmeanerror,abs(m[version][key]-v[label+'_means'][version][key]))
    assert maxmeanerror<=1e-15
    pm,tm=means['panel'],means['target'];meanpass=all(pm['candidate'][k]<=pm['baseline'][k]+s for k,s in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    target=(tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8)
    assert target==v['primary_target_pass'] and (not(strict or material or clips) and meanpass)==v['panel_regression_gates_pass']
    parity=read(R/'ALPHA0-E056-PARITY-V2.json');assert parity['passed'] and len(parity['cases'])==21 and all(z['bitexact'] for z in parity['cases'])
    domain=read(R/'BRANCH-PREFLIGHT-V2.json');engineering=read(R/'ENGINEERING-RESULT.json');assert domain['passed'] and engineering['passed']
    audio=[]
    for p in R.rglob('*'):
        if p.is_file() and p.suffix.lower() in ['.npy','.npz','.wav','.flac','.aiff','.f64','.f32','.pcm']:audio.append(str(p))
    assert not audio
    result=dict(complete=True,passed=True,method='Independent same-worker saved-scalar/source audit, no new render or capture.',optimizer_positions_rechecked=len(positions),trial_source_library_rechecks=len(trace),alpha0_bitexact_streams=21,unchanged_original_headers=unchanged,physical_equations_exactly_prior20c04_except_namespace=True,
      original_records=totals['records']-aliases,supplemental_aliases=aliases,baseline_strict_records_retained=strict_baseline,zero_reference_records=zero,
      strict_losses=len(strict),material_records=len(material),material_alias_records=totals['material_aliases'],material_records_by_case=dict(bycase),clipping_increase_entries=len(clips),positive_delta_records=len(positive),max_fsum_mean_error=maxmeanerror,
      target_relative_improvements={k:1.-tm['candidate'][k]/tm['baseline'][k] for k in ['absolute_rms','relative_rms','peak_error']},training_fraction_improvement=1.-train['selected_objective']/train['baseline_objective'],candidate_audio_paths=audio,
      original_filehash_vs_rawhash_setup_failure_retained=True,reporting_correction_before_calibration=True)
    dump(R/'AUDIT.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['unchanged_original_headers']},indent=2,allow_nan=False))
if __name__=='__main__':main()
