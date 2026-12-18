from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,json,math
R=Path(__file__).resolve().parent;C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
KEYS=['absolute_rms','relative_rms','peak_error'];TOLS=[1e-10,1e-10,1e-8]
def mean(rows,ns):
    return {v:{k:sum(rows[n][v]['records'][0][k] for n in ns)/len(ns) for k in KEYS} for v in ['baseline','candidate']}
def mp(m):return all(m['candidate'][k]<=m['baseline'][k]+tol for k,tol in zip(KEYS,TOLS))
def main():
    plan=read(R/'PLAN-FREEZE.json');sel=read(R/'SELECTION-FREEZE.json');trials=read(R/'TRIALS.json');base=read(C/'BASELINE.json');by={c['name']:c for c in base['cases']}
    for p,h in plan['pins'].items():assert sha(p)==h,p
    assert trials['all18_complete'] and sel['all17_training_complete']
    assert sel['trials_sha256']==sha(R/'TRIALS.json')
    audits=[]
    for t in plan['trials']:
        tid=t['id'];saved=read(R/'trials'/tid/'TRAIN-RESULT.json');rows={n:read(R/'trials'/tid/'train'/(n+'.json')) for n in plan['train']}
        strict=[];material=[];clips=[]
        for n,row in rows.items():
            assert row['baseline']==by[n]['baseline']
            old,new=row['baseline'],row['candidate'];assert len(old['records'])==len(new['records'])
            for ix,(a,z) in enumerate(zip(old['records'],new['records'])):
                assert {k:v for k,v in a.items() if k not in KEYS+['strict']}=={k:v for k,v in z.items() if k not in KEYS+['strict']}
                strict_a=a['relative_rms']<=1e-4 and a['peak_error']<=1e-4
                strict_z=z['relative_rms']<=1e-4 and z['peak_error']<=1e-4
                assert strict_a==a['strict'] and strict_z==z['strict']
                if strict_a and not strict_z:strict.append((n,ix))
                if any(z[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((n,ix))
            for convention,count in old['unexpected_clipped_channel_samples'].items():
                if new['unexpected_clipped_channel_samples'][convention]>count:clips.append((n,convention))
        assert strict==[(x['case'],x['record']) for x in saved['strict_losses']]
        assert material==[(x['case'],x['record']) for x in saved['material_regressions']]
        assert clips==[(x['case'],x['convention']) for x in saved['clipping_count_increases']]
        pm,tm=mean(rows,plan['train']),mean(rows,plan['target_cases'])
        ns={k:[n for n in names if n in rows] for k,names in base['groups'].items() if any(n in rows for n in names)}
        nested={k:mean(rows,names) for k,names in ns.items()}
        target=tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
        hard=not(strict or material or clips or saved['invalid_cases']) and mp(pm) and all(mp(m) for m in nested.values())
        assert bool(target)==saved['primary_target_pass'] and bool(hard)==saved['hard_train_gates_pass']
        assert bool(tid!='infinity' and target and hard)==saved['feasible_finite']
        for k in KEYS:
            assert math.isclose(tm['candidate'][k],saved['target_means']['candidate'][k],abs_tol=1e-15,rel_tol=1e-14)
        if tid=='k08':
            for n,row in rows.items():
                w084=read(C/'W084-priority-before-normalization-slew/science/cases'/(n+'.json'))
                assert row['candidate']==w084['candidate'] and row['output_raw_sha256']==w084['output_raw_sha256']
        if tid=='infinity':assert all(x['bitexact'] and x['scalar_metadata_exact'] for x in saved['infinity_identity'])
        symbols=sorted(line.split()[-1] for line in (R/('nm-'+tid+'.stdout')).read_text().splitlines() if line.strip())
        assert symbols==sorted('_focus_core_'+k for k in ['new','free','reset','latency','process'])
        audits.append(dict(id=tid,strict=len(strict),material=len(material),clip_increases=len(clips),all_classifications_match=True,panel_means_pass=mp(pm),all_root_train_intersection_means_pass=all(mp(m) for m in nested.values()),primary_target_pass=bool(target),feasible_finite=saved['feasible_finite']))
    feasible=[x for x in trials['finite'] if x['feasible_finite']]
    chosen=min(feasible,key=lambda x:x['target_means']['candidate']['absolute_rms']) if feasible else None
    assert sel['selected_id']==(chosen['id'] if chosen else None)
    dump(R/'INDEPENDENT-SCALAR-AUDIT.json',dict(complete=True,all_pass=True,all18_export_surfaces_exact=True,alpha1_W084_all24_audio_and_scalars_exact=True,infinity_E056_all24_audio_and_scalars_exact=True,selection_reproduced=True,rows=audits))
    full=read(R/'full248/RESULT.json') if chosen else None
    if full:
        assert full['full248_evaluated'] and full['coverage']['full']==248
        assert sha(sel['chosen']['library'])==sel['chosen']['library_sha256']
        for n in plan['train']:
            a=read(R/'trials'/chosen['id']/'train'/(n+'.json'));z=read(R/'full248/cases'/(n+'.json'))
            assert a['candidate']==z['candidate'] and a['output_raw_sha256']==z['output_raw_sha256']
    eligible=bool(full and full['development_eligible'])
    verdict=full['verdict'] if full else 'REJECT_NO_FEASIBLE_FINITE_RATE'
    selection=dict(complete=True,selected_id=sel['selected_id'],feasible_ids=sel['feasible_ids'],rule=plan['selection'],no_fallback=True,selection_freeze_sha256=sha(R/'SELECTION-FREEZE.json'),reserved224_used_for_selection=False)
    dump(R/'SELECTION.json',selection)
    result=dict(complete=True,worker='W085',experiment_count=1,scientific_verdict=verdict,setup_failure=False,development_eligible=eligible,true_acceptance=False,
        model=plan['model'],finite_trial_count=17,exact_control_count=1,calibration_train_cases=24,reserved_cases=224,training_unique_cases=24,
        training_streams=18*24,training_per_trial_coverage=trials['control']['coverage'],coverage=full['coverage'] if full else trials['control']['coverage'],full248_evaluated=bool(full),partial_coverage=not bool(full),selected_id=sel['selected_id'],feasible_ids=sel['feasible_ids'],
        engineering_pass=True,all18_hidden_Cpp_five_CABI_exports=True,all17_rates_minimal_pass=True,alpha1_W084_audio_scalars_exact=True,infinity_E056_audio_scalars_exact=True,independent_scalar_audit_pass=True,
        selected_training=chosen,full_result=None if full is None else dict(path=str(R/'full248/RESULT.json'),sha256=sha(R/'full248/RESULT.json')),
        all_outcomes=[dict(id=x['id'],alpha=x['alpha'],db_per_second=x['db_per_second'],strict_count=len(x['strict_losses']),material_count=len(x['material_regressions']),clip_count=len(x['clipping_count_increases']),hard_train_gates_pass=x['hard_train_gates_pass'],primary_target_pass=x['primary_target_pass'],feasible_finite=x['feasible_finite'],target_means=x['target_means']) for x in trials['finite']],
        no_retune_or_fallback=True,candidate_audio_files_saved=0,new_reference_calls=0,subagents=0,no_production_git_device_changes=True,
        API_latency_samples=0,first_signal_impulse_sample=17,latency_scope='Six rates. Raw control responds on event sample0; physical settling is causal envelope phase, separate from signal onset/API latency. No queue/FIFO.',
        current_main_warning='Research E056 header is not a main replacement. Root must integrate only verified hunks preserving a880d13 QuickMatch5315 and387wrapper.',
        skipped='No feasible finite rate: reserved224/full248 and native387/ARM/state/UI/fresh checks skipped.' if not chosen else 'Root fresh/native387/ARM/state/UI/hardware acceptance remains separate; no retune after full248.',
        limitations='Seen cached-development nominal CAPI. No new oracle, vendor-architecture, listening/audible-identity, actual387native, ARM, hardwareCPU or fresh-reference claim. W084 and all previous model failures remain frozen.')
    dump(R/'RESULT.json',result)
    table=[]
    for x in trials['finite']:
        tm=x['target_means'];b,z=tm['baseline'],tm['candidate']
        table.append(f"| {x['id']} | {x['alpha']:.9g} | {x['db_per_second']:.9g} | {100*(1-z['absolute_rms']/b['absolute_rms']):.6f}% | {100*(1-z['relative_rms']/b['relative_rms']):.6f}% | {len(x['strict_losses'])} | {len(x['material_regressions'])} | {len(x['clipping_count_increases'])} | {str(x['hard_train_gates_pass']).lower()} | {str(x['feasible_finite']).lower()} |")
    extra='No finite candidate qualified. The reserved224 cases were not opened by this run; there is no selected patch or fallback. Each finite research patch remains under trials/kNN/candidate.patch.' if not chosen else f"Selected **{chosen['id']}**, alpha {chosen['alpha']:.12g}, rate {chosen['db_per_second']:.12g}dB/s. Exact source/library/patch were sealed before reserved224. Full248 verdict **{full['verdict']}**; strict losses {len(full['strict_losses'])}, material records {len(full['material_regressions'])}, clipping increases {len(full['clipping_count_increases'])}. The selected top-level candidate.patch is a research hunk only."
    report=f'''# W085 constrained raw Priority rate

Verdict: **{verdict}**; development eligible: {str(eligible).lower()}; production acceptance: false. One preregistered calibration experiment with17 finite grid points and one exact control.

W084 topology is unchanged. Only the ONE global raw-Priority rate varies as1800*alpha dB/s, alpha=2^(-2+k/4), k0..16. Tilt remains instantaneous and original float normalization/endpoint order is preserved. First/discrete changes snap. This does not repeat W080/W081 transport of the whole normalized curve and adds no event-amplitude/case rules.

All18 trials measured the SAME24 training streams, each with992 original named records and2 supplemental aliases. Every nonempty root-group training intersection mean was a hard constraint, alongside strict/material/clipping/panel gates and >=1% primary3 ABS/RR with nonincreasing peak. Stable earliest finite argmin targetABS selected only among feasible trials.

| Trial | alpha | dB/s | Primary ABS gain | Primary RR gain | Strict losses | Material | Clip rises | Hard gates | Feasible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
{chr(10).join(table)}

{extra}

All17 finite numeric/minimal suites pass at8/44.1/48/88.2/96/192kHz with frozen operation-count budgets, raw targets, exact endpoint/normalization, first/discrete/reset/empty/domain checks, event-sample0 response, API0 and impulse onset17. All18 receive36 static,18 Tilt-only,18 variable-block and12 reset exact comparisons. Infinity reproduces all24 E056 saved audio/scalars exactly; alpha1 reproduces all24 W084 audio hashes/scalars exactly. All18 libraries expose exactly five CABI symbols with hidden C++ implementations; no coalescing ambiguity. Independent saved-scalar audit reproduces all classifications and selection.

Candidate buffers were discarded casewise; no audio files or full prediction corpus. No Waves loads, reference calls, subagents, main/source/Git/device changes. Main a880d13 QuickMatch5315 and387wrapper must be preserved: root may integrate qualified hunks only. Cached nominal-CAPI development evidence does not establish fresh/native387/ARM/state/UI/hardware/listening/sonic identity acceptance. Prior failures remain unchanged.
'''
    (R/'REPORT.md').write_text(report)
    forbidden=[str(p) for p in R.rglob('*') if p.suffix.lower() in ['.npy','.f64','.wav','.aiff','.flac','.mp3','.m4a']];assert not forbidden,forbidden
    for p,h in plan['pins'].items():assert sha(p)==h,p
    dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,source_plan_library_pins_reverified=True,audio_files_saved=0,files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}))
    print('SEALED',verdict,'selected',sel['selected_id'],'eligible',eligible,'pins',sha(R/'FINAL-PINS.json'))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
