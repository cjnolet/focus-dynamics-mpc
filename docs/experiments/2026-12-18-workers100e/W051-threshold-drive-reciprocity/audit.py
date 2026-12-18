"""Saved-scalar/source audit: no DSP or frozen scorer imports, no audio render."""
from pathlib import Path
import datetime,difflib,hashlib,json,math
R=Path(__file__).resolve().parent
C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
checks=[]

def check(label,value):
    checks.append(dict(label=label,pass_=bool(value)))
    assert value,label

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():check('frozen pin '+p,sha(p)==h)
    source=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
    before=(source/'include/focus/dynamics.hpp').read_text()
    after=(R/'candidate/include/focus/dynamics.hpp').read_text()
    line='            thresholdAmplitude+=(amplitudeTarget-thresholdAmplitude)*controlSmoothing;'
    check('exact one assignment replacement',after==before.replace(line,'            thresholdAmplitude=1./thresholdDrive;') and before.count(line)==1)
    for p in (source/'include/focus').glob('*.hpp'):
        if p.name!='dynamics.hpp':check('unchanged header '+p.name,sha(p)==sha(R/'candidate/include/focus'/p.name))
    check('unchanged CAPI',sha(source/'tools/core_stream.cpp')==sha(R/'candidate/tools/core_stream.cpp'))
    check('patch exact',''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp'))==(R/'candidate.patch').read_text())
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    result=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    rows={};strict=[];material=[];clips=[];positive=[];all_records=[]
    for name in plan['panel']:
        p=R/'science/cases'/(name+'.json');row=read(p);rows[name]=row
        check('row report pin '+name,sha(p)==result['cases'][name]['sha256'])
        check('all original baseline scores '+name,row['baseline']==by[name]['baseline'])
        old=row['baseline'];new=row['candidate']
        check('record count '+name,len(old['records'])==len(new['records']))
        for i,(a,b) in enumerate(zip(old['records'],new['records'])):
            check(f'all scalar fields exact {name} {i}',a==b)
            all_records.append(b)
            check(f'strict conjunction {name} {i}',b['strict']==(b['relative_rms']<=1e-4 and b['peak_error']<=1e-4))
            if a['strict'] and not b['strict']:strict.append((name,i))
            if any(b[k]-a[k]>max(.001,.05*a[k])+t for k,t in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((name,i))
            if any(b[k]>a[k] for k in ['relative_rms','absolute_rms','peak_error']):positive.append((name,i))
        for threshold,count in old['unexpected_clipped_channel_samples'].items():
            check('clip exact '+name+' '+threshold,count==new['unexpected_clipped_channel_samples'][threshold])
            if new['unexpected_clipped_channel_samples'][threshold]>count:clips.append((name,threshold))
        check('API0 '+name,all(x['before']==x['after']==0 for x in row['latency_readbacks']))
    for name,panel_names,key in [('panel',plan['panel'],'panel_means'),('targets',plan['target_cases'],'target_means')]:
        for version in ['baseline','candidate']:
            for metric in ['absolute_rms','relative_rms','peak_error']:
                mean=math.fsum(rows[n][version]['records'][0][metric] for n in panel_names)/len(panel_names)
                check('independent fsum '+name+' '+version+' '+metric,abs(mean-panel[key][version][metric])<=1e-15)
    check('no strict losses',strict==result['strict_losses']==[])
    check('no material',material==result['material_regressions']==[])
    check('no clip losses',clips==result['clipping_count_increases']==[])
    check('no positive delta records',positive==[])
    check('target fails',panel['primary_target_pass'] is False and result['primary_target_pass'] is False)
    check('initial panel only',result['coverage']['full']==23 and not result['full248_evaluated'])
    check('complete reject not eligible',result['complete'] and result['verdict']=='REJECT_PROSPECTIVE_TEST' and result['development_eligible'] is False)
    check('coverage count',len(all_records)==23+927+2)
    check('all minimal engineering pass',read(R/'MINIMAL-ENGINEERING.json')['all_pass'] is True)
    files=list(R.rglob('*.npy'))+list(R.rglob('*.f64'))+list(R.rglob('*.wav'))
    check('no saved arrays/media',files==[])
    value=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_pass=True,
               checks=len(checks),failures=0,check_details=checks,scalar_records=len(all_records),
               strict_records=sum(r['strict'] for r in all_records),positive_delta_records=positive,
               frozen_helpers_not_imported=True,audio_renders=0,new_reference_calls=0)
    with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')
    print('AUDIT PASS',len(checks),'records',len(all_records))

if __name__=='__main__':main()
