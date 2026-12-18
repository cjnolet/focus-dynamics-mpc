from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json
import numpy as np
R=Path(__file__).resolve().parent
C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    before=read(R/'FINAL-PINS.json')
    for p,v in before['files'].items():assert sha(p)==v['sha256'],p
    b=read(C/'BASELINE.json')
    c=next(c for c in b['cases'] if c['name']=='speed-dev-soft-combined-r96000-q2p0')
    assert len(c['process_controls'])==1 and c['process_controls'][0]['mix']==63.
    old=np.load(c['baseline_output'],allow_pickle=False)
    raw_hash=hashlib.sha256(old.tobytes()).hexdigest();del old
    row=read(R/'science/cases'/f"{c['name']}.json")
    identity=read(R/'BASELINE-AND-FULLWET-IDENTITY.json')
    assert not identity['q2_included'] and not any(v['case']==c['name'] for v in identity['fullwet_panel'])
    assert raw_hash!=row['output_raw_sha256']
    correction=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        issue='The prospective engineering prose and initial REPORT/root progress mistakenly called actual canonicalq2 fullwet and bitexact. The raw identity JSON always correctly says q2_included=false and lists13 other fullwet streams. q2 was processed unchanged at originalMix63. No forcedfullwetq2 variant exists.',
        corrected_claim='Only13 genuinely fullwet panelstreams and6 procedural fullwet automationstreams are bitexact. Actual canonicalq2Mix63 changes/improves, remains0unexpectedclips, and is not a fullwet parity case.',
        correction_scope='Reporting only. Original source/model/controls/gates/main51results/oldreport/oldRESULT/oldFINALpins retained. No rerender, new model, gate relaxation or newaudio.',
        authoritative_files=['REPORT-v2.md','RESULT-v2.json','FINAL-PINS-v2.json'],
        actual_q2=dict(case=c['name'],process_controls=c['process_controls'],
            baseline_npy_sha256=c['baseline_output_sha256'],baseline_raw_sha256=raw_hash,
            candidate_raw_sha256=row['output_raw_sha256'],bitexact=False,
            baseline=row['baseline']['records'][0],candidate=row['candidate']['records'][0],
            baseline_unexpected_clips=row['baseline']['unexpected_clipped_channel_samples'],
            candidate_unexpected_clips=row['candidate']['unexpected_clipped_channel_samples'],checks=row['checks']),
        original_final_pins_sha256=sha(R/'FINAL-PINS.json'))
    dump(R/'Q2-REPORTING-CORRECTION.json',correction)
    result=read(R/'RESULT.json')
    result['reporting_correction']=correction
    result['fullwet_identity']['q2_bitexact']=False
    result['fullwet_identity']['q2_included']=False
    result['actual_q2']=correction['actual_q2']
    dump(R/'RESULT-v2.json',result)
    text=(R/'REPORT.md').read_text()
    old='Thirteen whole fixed-panel streams at full Mix, including E056 q2, are uint32-exact over 5,591,614 channel samples.'
    new='Thirteen genuinely full-wet fixed-panel streams are uint32-exact over 5,591,614 channel samples. Canonical q2 has actual Mix63 and is excluded from that identity set, as correctly recorded by the original identity JSON. Its original full-wave RR improves .220600723414→.197740100972, ABS .012125614985→.010869050175 and peak .128186777234→.123735859990, with zero unexpected clips; its raw sample hash changes. The initial prospective/progress/report prose mistakenly assumed q2 was full wet. Q2-REPORTING-CORRECTION.json preserves the correction and exact raw hashes; no forced-fullwet q2 variant was rendered.'
    assert text.count(old)==1
    text=text.replace(old,new)
    text=text.replace('# W064: amplitude-domain filter-gain Mix','# W064: amplitude-domain filter-gain Mix (corrected report)',1)
    with (R/'REPORT-v2.md').open('x') as f:f.write(text)
    files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS-v2.json')
    dump(R/'FINAL-PINS-v2.json',dict(complete=True,worker='W064',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        authoritative=True,all_prior_writers_closed=True,report='REPORT-v2.md',result='RESULT-v2.json',
        original_evidence_preserved=True,files={str(p):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files},
        retained_generated_audio_files=0,verdict=result['verdict']))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
