from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, collections, datetime, hashlib, json

R=Path(__file__).resolve().parent


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p,value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def main():
    ast.parse(Path(__file__).read_text())
    result=read(R/'RESULT.json')
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    for meta in result['cases'].values():
        assert sha(meta['path'])==meta['sha256']
    rows={n:read(meta['path']) for n,meta in result['cases'].items()}
    target=result['target_means']
    panel=result['panel_means']
    q2=rows['speed-dev-soft-combined-r96000-q2p0']
    detail=dict(complete=True,reporting_only=True,no_new_renders=True,
        coverage=dict(full_streams=len(rows),all_scalar_records=sum(len(z['candidate']['records']) for z in rows.values()),**result['coverage']),
        target_decrease_percent={k:100.*(1.-target['candidate'][k]/target['baseline'][k]) for k in target['baseline']},
        panel_increase_percent={k:100.*(panel['candidate'][k]/panel['baseline'][k]-1.) for k in panel['baseline']},
        material_original_record_count=sum(z['window']['kind']!='supplemental_alias' for z in result['material_regressions']),
        material_supplemental_alias_count=sum(z['window']['kind']=='supplemental_alias' for z in result['material_regressions']),
        material_record_counts_by_case=dict(collections.Counter(z['case'] for z in result['material_regressions'])),
        q2=dict(baseline_full=q2['baseline']['records'][0],candidate_full=q2['candidate']['records'][0],baseline_clipping=q2['baseline']['unexpected_clipped_channel_samples'],candidate_clipping=q2['candidate']['unexpected_clipped_channel_samples'],checks=q2['checks']),
        target_individual_cases={n:dict(baseline=rows[n]['baseline']['records'][0],candidate=rows[n]['candidate']['records'][0],checks=rows[n]['checks']) for n in plan['target_cases']},
        scientific_failure=True,setup_failure=False,partial_candidate_coverage=True,development_eligible=False,true_acceptance=False,
        no_model_or_gate_change=True)
    dump(R/'REPORT-DETAILS.json',detail)
    report=(R/'REPORT.md').read_text().replace('This is a completed negative or qualifying development experiment, never fresh acceptance or sonic identity.','This is a completed negative development experiment, with passing minimal engineering and no setup failure; there is no fresh acceptance or sonic identity claim.')
    report+='''
The247 material records comprise245 original full/named records plus2 supplemental prefix aliases. The4 clipping-count entries describe2 physical cases, each at both conventions: case08 rises1273→1495 channel samples, guard-auto-soft192k rises2978→3360. Panel mean ABS/RR/peak worsen4.753321%/4.757996%/.272543%. The fast/deep target improvement therefore does not qualify this model.

The q2 primary full ABS error rises .01212561498493106→.013130628656287746, RR .22060072341445686→.23888488823564138, and peak .12818677723407745→.13331525027751923; q2 has7 material records while unexpected clipping stays0. The E056 catastrophic-clipping correction remains present, but q2 waveform quality is worse. REPORT-DETAILS.json retains the individual target records, exact percentages and per-case material counts without further renders or changed gates.
'''
    (R/'REPORT.md').write_text(report)
    assert not any(p.suffix in {'.npy','.f64','.f32','.wav','.aif','.aiff','.flac'} for p in R.rglob('*') if p.is_file())
    pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,worker='W040',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed=True,scientific_plan_pins_reverified=True,files=pins))


if __name__=='__main__':
    main()
