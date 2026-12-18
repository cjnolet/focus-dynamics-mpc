from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import math

R = Path(__file__).resolve().parent
def read(p):
    return json.loads(Path(p).read_text())
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def main():
    plan = read(R/'PLAN-FREEZE.json')
    freeze = read(R/'AUDIT-FREEZE.json')
    assert freeze['audit_script_sha256'] == sha(__file__)
    assert freeze['plan_sha256'] == sha(R/'PLAN-FREEZE.json')
    groups = dict(primary_speed26=plan['primary_speed26'], primary_fast3=plan['primary_fast3'],
                  default19=plan['default19'], train46=plan['train46'])
    groups.update({'root_intersection_'+k:v for k,v in plan['root_group_intersections'].items()})
    checked = []
    records = flags = 0
    feasible = []
    for arm in plan['trials']:
        t = read(R/'trials'/arm['name']/'TRAINING.json')
        strict, material, clips, positive = [], [], [], []
        rows = {}
        for name in plan['train46']:
            row = read(R/'trials'/arm['name']/'cases'/(name+'.json'))
            rows[name] = row
            assert all(x['before']==0 and x['after']==0 for x in row['latency_readbacks'])
            assert row['candidate_audio_saved'] is False
            a, b = row['baseline'], row['candidate']
            assert len(a['records']) == len(b['records'])
            for i, (old, new) in enumerate(zip(a['records'], b['records'])):
                old_strict = old['relative_rms']<=1e-4 and old['peak_error']<=1e-4
                new_strict = new['relative_rms']<=1e-4 and new['peak_error']<=1e-4
                assert old_strict == old['strict'] and new_strict == new['strict']
                if old_strict and not new_strict:
                    strict.append((name,i))
                if any(new[k]-old[k]>max(.001,.05*old[k])+eps for k,eps in [('relative_rms',1e-10),('peak_error',1e-8)]):
                    material.append((name,i))
                if any(new[k]>old[k] for k in ['relative_rms','absolute_rms','peak_error']):
                    positive.append((name,i))
                for k in ['kind','label','bounds','quantity','reference_rms','reference_zero_energy',
                          'relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored']:
                    assert new[k] == old[k], (arm['name'],name,i,k)
                    flags += 1
                assert all(math.isfinite(new[k]) for k in ['absolute_rms','relative_rms','peak_error'])
                records += 1
            for convention,count in a['unexpected_clipped_channel_samples'].items():
                if b['unexpected_clipped_channel_samples'][convention]>count:
                    clips.append((name,convention))
        assert strict == [(x['case'],x['record']) for x in t['strict_losses']]
        assert material == [(x['case'],x['record']) for x in t['material_regressions']]
        assert clips == [(x['case'],x['convention']) for x in t['clipping_count_increases']]
        assert len(positive) == t['positive_delta_records']
        means = {}
        for group,names in groups.items():
            means[group] = {v:{k:math.fsum(rows[n][v]['records'][0][k] for n in names)/len(names)
                              for k in ['absolute_rms','relative_rms','peak_error']} for v in ['baseline','candidate']}
            m=means[group]
            passes=all(m['candidate'][k]<=m['baseline'][k]+eps for k,eps in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
            assert passes == t['group_mean_checks'][group]
        targets = {}
        for group in ['primary_speed26','primary_fast3']:
            m=means[group]
            targets[group] = (m['candidate']['absolute_rms']<=.99*m['baseline']['absolute_rms'] and
                              m['candidate']['relative_rms']<=.99*m['baseline']['relative_rms']+1e-10 and
                              m['candidate']['peak_error']<=m['baseline']['peak_error']+1e-8)
        assert targets == t['targets']
        pass_regression = not(strict or material or clips) and all(t['group_mean_checks'].values())
        pass_all = arm['name'] != 'E056' and pass_regression and all(targets.values())
        assert pass_regression == t['regression_gates_pass'] and pass_all == t['feasible']
        if pass_all:
            feasible.append(t)
        changed=[]
        for p in sorted((R/'trials'/arm['name']/'include').rglob('*')):
            if p.is_file():
                source = Path(plan['pins'].get('_never_', '/'))
                rel = p.relative_to(R/'trials'/arm['name'])
                original = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')/rel
                if sha(p) != sha(original):
                    changed.append(str(rel))
        assert changed == ([] if arm['name']=='E056' else ['include/focus/dynamics.hpp'])
        checked.append(dict(name=arm['name'], strict_losses=len(strict), material_records=len(material),
                            clipping_entries=len(clips), clipping_unique_cases=len(set(n for n,_ in clips)),
                            positive_records=len(positive), feasible=pass_all, source_differences=changed))
    selection=read(R/'SELECTION-FREEZE.json')
    chosen=min(feasible,key=lambda t:(t['objective'],int(t['name'][1:]))) if feasible else None
    assert selection['selection'] == ('NO_FEASIBLE_TRIAL' if chosen is None else chosen['name'])
    assert not feasible and not (R/'full248').exists()
    unchanged=sum(sha(p)==h for p,h in plan['pins'].items())
    assert unchanged==len(plan['pins'])
    dense=[str(p.relative_to(R)) for p in R.rglob('*') if p.is_file() and p.suffix.lower() in ['.npy','.f32','.f64','.wav','.flac','.aiff','.pcm']]
    assert not dense
    dump(R/'INDEPENDENT-SCALAR-SOURCE-AUDIT.json',dict(complete=True,all_pass=True,
        scope='Same-worker separate implementation of saved-scalar guards/flags/means/selection and source pins; no waveform rerender, independent reviewer or new reference.',
        records_checked=records,metadata_or_reference_flags_checked=flags,original_pins_unchanged=unchanged,
        unique_training_streams=46,stream_arm_renders=828,arms=checked,selection_reproduced=selection['selection'],dense_audio_files_saved=dense))
    clarification = dict(complete=True,numerical_or_selection_change=False,
        decimal_scope='1530 sparse Decimal80 checks cover the17 quantized-offset arms (90 each). Unchanged E056 has exact C++ original interpolation/coefficient checks, not Decimal interpolation checks.',
        clipping_counts='Table entries6/8 are two conventions each across3/4 unique cases, not6/8 independent physical failures.',
        endpoint_description='Delta2.0 is illustrative predeclared grid endpoint, NOT a selected or eligible fallback.',
        patches='No top-level candidate.patch because no candidate selected. Each exact trial patch is retained under trials/D00..D16/candidate.patch.')
    dump(R/'REPORTING-CLARIFICATION.json',clarification)
    with (R/'REPORT.md').open('a') as f:
        f.write('\nReporting precision: the1,530 Decimal80 coefficient checks cover the17 quantized-offset arms; unchanged E056 uses exact original-expression C++ checks. Clipping increases in the table are entries for two retained conventions, representing three or four unique physical cases. No top-level candidate patch was selected; every exact trial patch remains under `trials/D00..D16/candidate.patch`. The separate saved-scalar/source audit reproduces every guard, reference flag and no-feasible selection without new waveform rendering.\n')

if __name__=='__main__':
    main()
