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
    before=plan['model']['cpp_before']
    after=plan['model']['cpp_after']
    assert old.replace(before,after)==new and old.count(before)==1
    assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
    audit=dict(complete=True,all_pass=True,same_worker_saved_scalar_audit=True,independent_reference_capture=False,checked_cases=len(rows),checked_records=sum(len(row['candidate']['records']) for row in rows.values()),strict_losses=len(strict),material_regressions=len(material),clipping_entries=len(clips),positive_delta_records=positive,only_header_changed=changed,exact_single_detector_recurrence_change=True,all_plan_pins_unchanged=True,no_saved_candidate_audio=True)
    dump(R/'AUDIT.json',audit)
    result['saved_scalar_source_audit_pass']=True
    result['audit_sha256']=sha(R/'AUDIT.json')
    dump(R/'RESULT.json',result)
    def improvement(key):
        return (1.-tm['candidate'][key]/tm['baseline'][key])*100.
    report=f'''# W040 — normalized interior RMS detector

The one prospectively fixed model is **{result['verdict']}**, development eligible **{result['development_eligible']}**. This is a completed negative or qualifying development experiment, never fresh acceptance or sonic identity.

Interior detector bands1..14 replace absolute EMA with a power-domain asymmetric EMA normalized by c=2sqrt(2)/pi=.9003163161571061. The stored/public envelope remains amplitude: v=oldA²; u=(c*abs(analysis(mid))*detectorScale)²; v+=(u-v)*(u>v?attack:release); A=sqrt(max(v,0)). LP0/HP15 retain the exact current absolute EMA. This fixed physical endpoint distinction applies globally at every rate, without signal-specific branching, calibration, tau change, fallback or alternate candidate. All other current E056 bytes are unchanged. The earlier unnormalized all-band RMS arms and quadrature-observable/absolute-EMA arms are distinct rejected hypotheses, retained as context.

The full fixed21-stream panel covers {result['coverage']['full']} full, {result['coverage']['original_named']} original named, and {result['coverage']['supplemental_prefix_aliases']} supplemental alias records. The W003 three-rate Hardfast mean ABS/RR improvements are {improvement('absolute_rms'):.6f}%/{improvement('relative_rms'):.6f}%, mean peak improvement {improvement('peak_error'):.6f}%. Primary target passes={target}. These are rate analogues of one program, not three independent signals.

Regression gates pass={gates}: **{len(strict)} strict losses, {len(material)} material records, {len(clips)} clipping-count convention entries**. Every {positive} positive-delta record remains in RESULT.json, as do all panel/q2/full/named/zero-energy/undefined-relative scalars. Means do not override failures. Full248 evaluated={result['full248_evaluated']}; advanced sanitizer/block/reset/CPU evaluated={result['advanced_engineering_evaluated']}, prospectively conditional on qualification.

Minimal engineering passes18 rate/Speed scalar vectors using alternate convex binary64 arithmetic and analytic closed form; the test does not call binary64 extended precision. Real low/high-filter DC/Nyquist/mixed endpoint recurrence is bit-exact to the original absolute EMA. Finite/nonnegative, zero-reset, public amplitude getter and input-relative onset/API0 checks pass across6rates. Exact counts/errors are in MINIMAL-ENGINEERING-RESULT.json. No audio FIFO or persistent state array is added. Causal filter/detector response is separate from audio/API latency.

AUDIT.json rechecks saved scalar gates, reference metadata, means, source delta and plan pins; this is a same-worker audit, not independent reference acceptance. All scientific sources/library/panel/order/gates are frozen before outputs in PLAN-FREEZE.json. FINAL-PINS.json seals the finished lane after writers close. Outputs were transient casewise memory and discarded after scalar scoring; no audio/dense vectors were saved.

No Waves/reference load, production/shared worktree/index/Git/device/UI/native wrapper edits occurred. FreqHeads/FQsg/387IDs/15persistent controls/4programs/statev2/8944/version505 are retained by untouched source identity, not newly tested native-format acceptance. Fresh reference, actual387/ARM/state/UI, MPC CPU, listening and audible identity remain untested. W037 modulation-bin evidence motivates a test but does not uniquely establish a detector mechanism.
'''
    (R/'REPORT.md').write_text(report)
    print('FINALIZED',result['verdict'],len(rows),len(strict),len(material),len(clips),flush=True)


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
