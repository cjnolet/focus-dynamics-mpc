from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, json
R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump = C.read,C.sha,C.dump


def main():
    plan=read(R/'PLAN-FREEZE.json')
    result=read(R/'MEASURED-RESULT.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    rows={n:read(v['path']) for n,v in result['cases'].items()}
    for n,v in result['cases'].items():
        assert sha(v['path'])==v['sha256']
    strict,material,clips,positive=[],[],[],0
    for n,row in rows.items():
        # Independent scalar threshold implementation, retaining all aliases.
        for index,(a,z) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            assert (a['relative_rms']<=1e-4 and a['peak_error']<=1e-4)==a['strict']
            assert (z['relative_rms']<=1e-4 and z['peak_error']<=1e-4)==z['strict']
            for key in ['kind','label','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator_floored','relative_rms_denominator','reference_rms']:
                assert a.get(key)==z.get(key),(n,index,key)
            if a['strict'] and not z['strict']:strict.append((n,index))
            if any(z[k]-a[k]>max(.001,.05*a[k])+t for k,t in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((n,index))
            positive+=any(z[k]>a[k] for k in ['absolute_rms','relative_rms','peak_error'])
        for t,a in row['baseline']['unexpected_clipped_channel_samples'].items():
            if row['candidate']['unexpected_clipped_channel_samples'][t]>a:clips.append((n,t))
    assert len(strict)==len(result['strict_losses'])
    assert len(material)==len(result['material_regressions'])
    assert len(clips)==len(result['clipping_count_increases'])
    assert positive==result['positive_delta_record_count']
    pm=C.means(rows,plan['panel']);tm=C.means(rows,plan['target_cases'])
    assert pm==result['panel_means'] and tm==result['target_means']
    target=tm['candidate']['absolute_rms']<=.99*tm['baseline']['absolute_rms'] and tm['candidate']['relative_rms']<=.99*tm['baseline']['relative_rms']+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    gates=not(strict or material or clips or result['invalid_cases']) and C.means_pass(pm)
    assert target==result['primary_target_pass'] and gates==result['panel_regression_gates_pass']
    changed=[]
    for path in (R/'candidate/include').rglob('*'):
        if path.is_file():
            rel=path.relative_to(R/'candidate/include')
            if sha(path)!=sha(C.SOURCE/'include'/rel):changed.append(str(rel))
    assert changed==['focus/dynamics.hpp'],changed
    old=(C.SOURCE/'include/focus/dynamics.hpp').read_text()
    new=(R/'candidate/include/focus/dynamics.hpp').read_text()
    before='timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'
    after=plan['model']['cpp_expression']
    assert old.replace(before,after)==new and old.count(before)==1
    assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
    audit=dict(complete=True,all_pass=True,same_worker_saved_scalar_audit=True,independent_reference_capture=False,checked_cases=len(rows),checked_records=sum(len(row['candidate']['records']) for row in rows.values()),strict_losses=len(strict),material_regressions=len(material),clipping_entries=len(clips),positive_delta_records=positive,only_header_changed=changed,exact_single_assignment_change=True,all_plan_pins_unchanged=True,no_saved_candidate_audio=True)
    dump(R/'AUDIT.json',audit)
    result['saved_scalar_source_audit_pass']=True
    result['audit_sha256']=sha(R/'AUDIT.json')
    dump(R/'RESULT.json',result)
    def improvement(key):
        return (1.-tm['candidate'][key]/tm['baseline'][key])*100.
    report=f'''# W033 — capped low-frequency envelope time

The single fixed candidate is **{result['verdict']}**. Development eligible: **{result['development_eligible']}**. No promotion or true acceptance claim is made.

Only timeFactor preparation changes to min(M,max(1,pow(500/f,1.5))), with M the original float sqrt(500/frequency[0]) from the unchanged16-band grid. The cap is analytic and uncalibrated; one candidate was evaluated, with no alternate caps or sweeps. All other current E056 headers/controls/Speed interpolation remain exact. The original LP0 and all f>=500Hz coefficient tables are bit-exact. No FIFO, new state or latency was added.

The fixed21-stream panel retains {result['coverage']['full']} full, {result['coverage']['original_named']} original named and {result['coverage']['supplemental_prefix_aliases']} supplemental alias records. Three Hard/fast rate analogues yield mean ABS/RR improvements of {improvement('absolute_rms'):.6f}%/{improvement('relative_rms'):.6f}% and mean peak improvement {improvement('peak_error'):.6f}%. Primary target passes={target}. These are three rate analogues of one program, not independent program samples.

Protection gates pass={gates}: **{len(strict)} strict losses, {len(material)} material records, {len(clips)} clipping-count convention entries**. All {positive} positive-delta records are retained. Panel means and q2 protections remain in RESULT.json; averages do not waive individual failures. Full248 evaluated={result['full248_evaluated']}. Advanced block/reset/sanitizer engineering evaluated={result['advanced_engineering_evaluated']} because it was prospectively conditional on science qualification.

Minimal C++ engineering passes across six sample rates: coefficient domain/finite checks, exact LP0 and high-band coefficients, neutral input-relative onset/API0. AUDIT.json independently rechecks saved scalar gates/metadata/means and the single-assignment source delta; this is a same-worker audit, not an independent capture. W030-DIAGNOSTIC-COMPARISON.json compares pinned beta1.5 scalar means on identical shared19/shared2 cases only. The W033 baseline remains current E056 throughout; no W032 results were consulted.

No Waves/reference load, production/wrapper/Git/device edit or audio-array file occurred. Outputs were processed one case at a time in memory and discarded after scoring. Fresh reference, actual387/native/ARM/state/UI, hardware CPU and listening acceptance remain untested. PLAN-FREEZE.json seals equations/source/library/order/gates before outputs; FINAL-PINS.json seals this lane after writers close.
'''
    (R/'REPORT.md').write_text(report)
    print('FINALIZED',result['verdict'],len(rows),len(strict),len(material),len(clips),flush=True)


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
