"""Separate scalar reducer/source audit, without rerendering audio."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import math
import subprocess

R=Path(__file__).resolve().parent
ROOT=R.parent
sys.path.insert(0,str(ROOT))
from common import dump,read,sha,SOURCE


def main():
    plan=read(R/'PLAN-FREEZE.json')
    result=read(R/'RESULT.json')
    baseline=read(ROOT/'BASELINE.json')
    original=(SOURCE/'include/focus/dynamics.hpp').read_text()
    old='            analysis[b].prepare(b?crossovers[b-1]:0.,b+1<bands?crossovers[b]:double(sr)*.5,sr,b==0,b+1==bands);'
    selection=read(R/'CANDIDATE-FREEZE.json')
    ordered=[]
    record_checks=source_checks=0
    max_mean_error=0.
    for index in plan['evaluation_order']:
        spec=plan['trials'][index]
        path=Path(spec['path'])
        beta=spec['beta']
        header=Path(spec['header']).read_text()
        if beta==1.:
            assert header==original and (path/'candidate.patch').read_text()==''
        else:
            new=('            constexpr double detectorBandwidthBeta = '+format(beta,'.17g')+';\n'
                 '            const double detectorCenter = double(frequency[b]);\n'
                 '            const double detectorLower = b ? detectorCenter*std::pow(crossovers[b-1]/detectorCenter,detectorBandwidthBeta) : 0.;\n'
                 '            const double detectorUpper = b+1<bands ? detectorCenter*std::pow(crossovers[b]/detectorCenter,detectorBandwidthBeta) : double(sr)*.5;\n'
                 '            analysis[b].prepare(detectorLower,detectorUpper,sr,b==0,b+1==bands);')
            assert header==original.replace(old,new)
        for other in (SOURCE/'include/focus').glob('*.hpp'):
            if other.name!='dynamics.hpp':
                assert sha(path/'include/focus'/other.name)==sha(other)
                source_checks+=1
        symbols=[l.split()[-1] for l in subprocess.check_output(['nm','-gU',spec['library']],text=True).splitlines() if l.strip()]
        assert len(symbols)==5 and all(s.startswith('_focus_core_') for s in symbols)
        t=read(path/'TRAINING-RESULT.json')
        e=read(path/'ENGINEERING.json')
        if not t['scientific_evaluated']:
            assert not e['all_pass'] and not t['feasible']
            continue
        rows={n:read(path/'cases'/(n+'.json')) for n in plan['training_cases']}
        strict=material=clips=positive=0
        for name,row in rows.items():
            for a,b in zip(row['baseline']['records'],row['candidate']['records']):
                for key in ['label','kind','bounds','quantity','relative_rms_defined','reference_zero_energy',
                            'relative_rms_denominator','relative_rms_denominator_floored','reference_rms']:
                    assert a.get(key)==b.get(key),(name,key)
                strict+=a['strict'] and not b['strict']
                material+=any(b[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)])
                positive+=any(b[k]>a[k] for k in ['absolute_rms','relative_rms','peak_error'])
                record_checks+=1
            clips+=sum(row['candidate']['unexpected_clipped_channel_samples'][key]>value for key,value in row['baseline']['unexpected_clipped_channel_samples'].items())
        assert strict==len(t['strict_losses']) and material==len(t['material_regressions'])
        assert clips==len(t['clipping_count_increases']) and positive==t['positive_delta_records']
        def calc(names):
            return {version:{key:math.fsum(rows[n][version]['records'][0][key] for n in names)/len(names)
                    for key in ['absolute_rms','relative_rms','peak_error']} for version in ['baseline','candidate']}
        def ok(values):
            return all(values['candidate'][key]<=values['baseline'][key]+tol for key,tol in
                       [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
        groups=plan['root_group_training_intersections']
        mean_values=[(calc(plan['training_cases']),t['panel_means'])]
        mean_values += [(calc(names),t['nested_means'][group]) for group,names in groups.items()]
        mean_values += [(calc(plan['target_cases']),t['target_means'])]
        for ours,saved in mean_values:
            for version in ['baseline','candidate']:
                for key in ['absolute_rms','relative_rms','peak_error']:
                    delta=abs(ours[version][key]-saved[version][key]);max_mean_error=max(max_mean_error,delta)
                    assert delta<=2e-15*(1.+abs(ours[version][key]))
        means_pass=all(ok(value[0]) for value in mean_values[:-1])
        target=calc(plan['target_cases'])
        primary=(target['candidate']['absolute_rms']<=target['baseline']['absolute_rms']*.99
                 and target['candidate']['relative_rms']<=target['baseline']['relative_rms']*.99
                 and target['candidate']['peak_error']<=target['baseline']['peak_error']+1e-8)
        feasible=bool(index!=8 and e['all_pass'] and primary and not(strict or material or clips) and means_pass)
        assert feasible==t['feasible'] and primary==t['primary_target_pass']
        if feasible:ordered.append(t)
    selected=min(ordered,key=lambda t:t['objective_target_absolute_rms']) if ordered else None
    assert selection['selected_grid_index']==(selected['grid_index'] if selected else None)
    assert selection['feasible_count']==len(ordered)
    if selected:
        spec=plan['trials'][selected['grid_index']]
        assert (R/'candidate.patch').read_bytes()==(Path(spec['path'])/'candidate.patch').read_bytes()
    else:
        assert not (R/'candidate.patch').exists() and not (R/'reserved').exists()
        assert result['verdict']=='REJECT_NO_FEASIBLE_GLOBAL_BETA'
    for path,digest in plan['pins'].items():assert sha(path)==digest,path
    assert not any(p.suffix in ['.npy','.f32','.f64','.wav','.aiff','.flac'] for p in R.rglob('*') if p.is_file())
    dump(R/'AUDIT.json',dict(complete=True,all_pass=True,independent_saved_scalar_record_checks=record_checks,
         unchanged_other_header_checks=source_checks,independent_fsum_max_mean_delta=max_mean_error,
         feasible_selection_reconstructed=True,all_source_and_preoutput_pins_unchanged=True,
         all_libraries_only_five_CABI_symbols=True,candidate_audio_files=0,
         limitation='Same-worker independent scalar/source implementation, not second-person review or a waveform recapture.'))


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
