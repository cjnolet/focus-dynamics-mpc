from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json
import math
import shutil

import numpy as np

LANE = Path(__file__).resolve().parent
ROOT = LANE.parent
sys.path.insert(0, str(ROOT))
import common as C


def scalar_metric(y, r):
    """Independent Python binary64/fsum reduction, with no NumPy reductions."""
    yy = [float(v) for v in y]
    rr = [float(v) for v in r]
    ee = [a - b for a, b in zip(yy, rr)]
    rp = math.fsum(v * v for v in rr)
    ep = math.fsum(v * v for v in ee)
    return dict(relative_rms=math.sqrt(ep) / max(math.sqrt(rp), 1e-20),
                absolute_rms=math.sqrt(ep / len(ee)),
                peak_error=max(abs(v) for v in ee),
                error_l2=math.sqrt(ep), reference_l2=math.sqrt(rp),
                reference_power=rp, current_power=math.fsum(v * v for v in yy),
                signed_h0_error=ee[0], reference_h0=rr[0], current_h0=yy[0])


def dominates(early, late):
    return early - late >= max(0.001, 0.5 * late)


def synthetic():
    n = 64
    r = np.asarray([0.25 * (0.8 ** i) for i in range(n)], dtype=float)
    y = r.copy()
    y[0] += 0.01
    y[17] -= 0.005
    a = scalar_metric(y, r)
    b = C.metric(y, r)
    for key in ['relative_rms', 'absolute_rms', 'peak_error']:
        assert abs(a[key] - b[key]) <= 2e-15
    assert abs(a['error_l2'] - math.sqrt(0.000125)) < 1e-15
    assert dominates(0.003, 0.001)
    assert not dominates(0.0011, 0.001)
    assert not dominates(0.0005, 0.0)
    assert not dominates(0.002, 0.003)
    json.dumps(dict(metric=a, numpy_metric=b, flags=[True, False]), allow_nan=False)
    return dict(complete=True,known_l2_error=math.sqrt(0.000125),
                max_numpy_scalar_metric_delta=max(abs(a[k]-b[k]) for k in ['relative_rms','absolute_rms','peak_error']),
                gate_boundary_checks=4,strict_json_serialization=True)


def freeze():
    assert not (LANE / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(LANE).free > 4 * 1024 ** 3
    f = C.read(ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json')
    b = C.read(ROOT / 'BASELINE.json')
    assert len(f['cases']) == 12
    assert b['main_commit'] == '24b2344c79671a05df915f083f3846def5ed91bc'
    source_pins = b['source_pins']
    for p, h in source_pins.items():
        assert C.sha(p) == h, p
    for p, h in f['pins'].items():
        assert C.sha(p) == h, p
    paths = [Path(__file__).resolve(), ROOT / 'common.py', ROOT / 'BASELINE.json',
             ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json',
             ROOT / 'oracle02-fast/SOURCE-CHECKS.json',
             ROOT / 'oracle02-fast/SETUP-CORRECTION.json',
             ROOT / 'oracle02-fast/INTERRUPTION-AND-CONTINUATION.json',
             ROOT / 'W003-fast-dynamics/REPORT.md',
             ROOT / 'W003-fast-dynamics/NEXT-ORACLE-PROPOSAL.json',
             Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    pins = {str(p): C.sha(p) for p in paths}
    pins.update(source_pins)
    pins.update(f['pins'])
    preflight = synthetic()
    C.dump(LANE / 'SYNTHETIC-PREFLIGHT.json', preflight)
    plan = dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                worker='W011-early-late-discriminator',
                frozen_before_new_scientific_output_read=True,
                hypothesis='Current-minus-reference normalized SIDE h0 discrepancy is physically and relatively larger early than late, consistent with a nonstationary response mismatch.',
                scope='Diagnostic only; no DSP candidate, captures, plugin calls, acceptance or audibility claim.',
                cases=[c['name'] for c in f['cases']],
                primary_equation='e0(t,s,d)=h_current[0]-h_reference[0]; A=abs(e0); h[k]=((L-R)_probe-(L-R)_matched_control)/(2*(1/128)) at original event+k, k=0..63.',
                primary_pair_gate='Aearly-Alate >= max(0.001, 0.5*Alate). Physical floor0.001 normalized gain corresponds7.8125e-6 output SIDE for known1/128 input; relative gate1.5x.',
                primary_global_gate='At least3of4 threshold/Speed pairs pass early-dominant gate, zero pairs pass symmetric late-dominant gate, and all8 probe reference/current outputMID invariance peaks<=1e-8. This is deterministic practical significance, not a statistical confidence test.',
                secondary_gate='Use same dominance rule on L2 norm of fixed64tap current-reference error; report separately, never substitute for failed h0 primary.',
                stationary_additive_h0_check='abs(e0early-e0late)>0.001 rejects constant signed additive h0-error for that pair only; not a universal steady-state gain-law rejection.',
                ratio_diagnostic='Unfitted h0current/h0reference where abs(reference_h0)>=1e-6; early-minus-late ratio abs>0.005 is a descriptive nonconstant multiplicative ratio flag.',
                factorial_contrasts='Signed h0errors and kernel L2errors: Speed1-Speed25 at each depth/location; threshold-42 minus-24 at each Speed/location. All retained, no directional selection.',
                required_guards='Exact sourceMID uint32+float64, sourceSIDE64, npy/raw bitidentity; root pins/schema/normalized readbacks/API0; reference/current outputMID invariance<=1e-8. Invalid differential interpretation retained if guard fails.',
                scoring='Re-render immutable current-main CAPI freshperstream, raw128/originalbounds and actual exposed controls; original full stereo plus every declared window and both clipping conventions. No fit, offset, alignment, omission, resampling, reset or priming.',
                independent_reduction='Recompute all64kernel metrics with separate Pythonfloat/math.fsum scalar loops; compare to NumPy metrics <=2e-12. Do not retain kernel vectors.',
                uncertainty='Report conservative per-h0 and64tapL2 binary32 half-ULP quantization propagation. It bounds representation rounding only, not model error or plugin nondeterminism; no repeated capture was authorized.',
                storage='Onecontrol+oneprobe pair at a time in memory; no derived audio/kernel arrays written. Only scalar JSON and source/report/hash artifacts.',
                pins=pins)
    C.dump(LANE / 'PLAN-FREEZE.json', plan)
    print('FROZEN', C.sha(LANE / 'PLAN-FREEZE.json'))


def mids(a):
    return (a[:,0].astype(float) + a[:,1].astype(float)) * 0.5


def kernel(a, control, event, amp):
    q = a[event:event+64].astype(float)
    z = control[event:event+64].astype(float)
    return ((q[:,0] - q[:,1]) - (z[:,0] - z[:,1])) / (2.0 * amp)


def rounding_bound(a, control, event, amp):
    q = np.abs(a[event:event+64])
    z = np.abs(control[event:event+64])
    # Each stored binary32 sample is assigned a half-ULP input interval;
    # four samples contribute to normalized SIDE subtraction.
    u = np.spacing(q).astype(float) + np.spacing(z).astype(float)
    return np.sum(u, axis=1) / (4.0 * amp)


def max_difference(a, b):
    if isinstance(a, dict):
        assert set(a) == set(b)
        return max([0.0] + [max_difference(a[k], b[k]) for k in a])
    if isinstance(a, list):
        assert len(a) == len(b)
        return max([0.0] + [max_difference(x,y) for x,y in zip(a,b)])
    if isinstance(a, (float, int)) and not isinstance(a, bool):
        return abs(float(a)-float(b))
    assert a == b, (a,b)
    return 0.0


def analyze():
    plan = C.read(LANE / 'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        assert C.sha(p) == h, p
    f = C.read(ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json')
    b = C.read(ROOT / 'BASELINE.json')
    # First read of root scientific results occurs only after own freeze.
    root_result_path = ROOT / 'oracle02-fast/RESULTS.json'
    root_result = C.read(root_result_path)
    assert root_result['complete'] and root_result['new_reference_streams'] == 12
    root_rows = {r['name']: r for r in root_result['cases']}
    host_path = ROOT / 'oracle02-fast/reference/HOST-REPORT.json'
    host = C.read(host_path)
    assert host['complete'] and host['component'] == f['component']
    assert len(host['cases']) == 12
    result_pins = {str(root_result_path): C.sha(root_result_path), str(host_path): C.sha(host_path)}
    C.dump(LANE / 'EXECUTION-FREEZE.json', dict(complete=True,
           created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           plan_sha256=C.sha(LANE / 'PLAN-FREEZE.json'), result_pins=result_pins))
    H = C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w011_core')
    expected_mid = np.zeros(100800, np.float32)
    t = np.arange(76800, dtype=float) / 48000
    expected_mid[14400:91200] = np.asarray(np.rint(0.25*np.sin(2*np.pi*1000*t)*65536)/65536, np.float32)
    expected_mid[expected_mid == 0] = np.float32(0.0)
    records = []
    probes = {}
    source_guards = []
    control = None
    max_scalar_delta = 0.0
    max_root_metric_delta = 0.0
    for c, hr in zip(f['cases'], host['cases']):
        assert c['name'] == hr['name']
        assert hr['reported_latency_samples'] == 0
        for event, expected in zip(hr['events'], c['expected_normalized_readbacks']):
            assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
            for k, value in expected.items():
                assert np.float32(event['readbacks'][k]['normalized_readback']) == np.float32(value)
        x = np.load(c['input'], allow_pickle=False)
        xr = np.fromfile(c['input_f32'], np.float32).reshape(-1,2)
        assert x.shape == (100800,2) and x.dtype == np.float32 and np.isfinite(x).all()
        assert np.array_equal(x.view(np.uint32), xr.view(np.uint32))
        m32 = np.asarray((x[:,0]+x[:,1])*0.5, np.float32)
        m64 = mids(x)
        s64 = (x[:,0].astype(float)-x[:,1].astype(float))*0.5
        expected_side = np.zeros(len(x), float)
        if c['side_event'] is not None:
            expected_side[c['side_event']] = c['side_amplitude']
        assert np.array_equal(m32.view(np.uint32), expected_mid.view(np.uint32))
        assert np.array_equal(m64, expected_mid.astype(float))
        assert np.array_equal(s64, expected_side)
        source_guards.append(dict(case=c['name'],mid32_exact=True,mid64_exact=True,side64_exact=True,raw_npy_uint32_exact=True))
        raw = ROOT / 'oracle02-fast/reference' / hr['output']
        assert C.sha(raw) == root_rows[c['name']]['reference_raw_sha256']
        result_pins[str(raw)] = C.sha(raw)
        ref = np.fromfile(raw, np.float32).reshape(-1,2)
        assert ref.shape == x.shape and np.isfinite(ref).all()
        cc = dict(c, process_controls=c['actual_exposed_core_controls'], windows=[dict(kind='named',label=k,bounds=v,quantity='stereo') for k,v in c['windows'].items()])
        y, lat = C.render(H.Core, f['baseline_library'], cc, x)
        assert np.isfinite(y).all()
        scores = C.score(y, ref, cc)
        root_delta = max_difference(scores, root_rows[c['name']]['currentmain'])
        max_root_metric_delta = max(max_root_metric_delta, root_delta)
        assert root_delta <= 2e-12
        row = dict(case=c['name'],kind=c['kind'],original_scores=scores,
                   output_sha256=hashlib.sha256(y.tobytes()).hexdigest(),latencies=lat)
        if c['kind'] == 'control':
            assert control is None
            control = (c['name'], ref.copy(), y.copy())
        else:
            control_name, cr, cy = control
            assert control_name == c['matched_control']
            at = c['side_event']; amp = c['side_amplitude']
            kr = kernel(ref, cr, at, amp)
            ky = kernel(y, cy, at, amp)
            km = C.metric(ky, kr)
            independent = scalar_metric(ky, kr)
            delta = max(abs(km[k]-independent[k]) for k in ['relative_rms','absolute_rms','peak_error'])
            assert delta <= 2e-12
            max_scalar_delta = max(max_scalar_delta, delta)
            ub = rounding_bound(ref, cr, at, amp) + rounding_bound(y, cy, at, amp)
            mr = float(np.max(np.abs(mids(ref)-mids(cr))))
            my = float(np.max(np.abs(mids(y)-mids(cy))))
            ratio_defined = abs(float(kr[0])) >= 1e-6
            p = dict(case=c['name'],threshold=c['controls'][0]['threshold'],speed=c['controls'][0]['speed'],
                     kind=c['kind'],event=at,amplitude=amp,reference_mid_invariance_peak=mr,
                     current_mid_invariance_peak=my,mid_invariance_pass=mr<=1e-8 and my<=1e-8,
                     first64=km,independent_first64=independent,
                     abs_h0_error=abs(independent['signed_h0_error']),
                     h0_ratio_current_over_reference=float(ky[0]/kr[0]) if ratio_defined else None,
                     h0_ratio_defined=ratio_defined,
                     h0_representation_error_bound=float(ub[0]),
                     kernel_error_l2_representation_bound=float(np.linalg.norm(ub)),
                     error_over_h0_representation_bound=abs(independent['signed_h0_error'])/max(float(ub[0]),1e-20),
                     reference_fixed_peak_index=int(np.argmax(np.abs(kr))),current_fixed_peak_index=int(np.argmax(np.abs(ky))),
                     first64_scalar_audit_max_delta=delta)
            row['probe'] = p
            probes[(p['threshold'],p['speed'],p['kind'])] = p
            if c['kind'] == 'late':
                control = None
        records.append(row)
        del x, xr, ref, y
    pairs=[]
    for depth in [-24.0,-42.0]:
        for speed in [1.0,25.0]:
            early=probes[(depth,speed,'early')]; late=probes[(depth,speed,'late')]
            ea=early['abs_h0_error']; la=late['abs_h0_error']
            ek=early['independent_first64']['error_l2']; lk=late['independent_first64']['error_l2']
            signed_change=early['independent_first64']['signed_h0_error']-late['independent_first64']['signed_h0_error']
            ratio_change=early['h0_ratio_current_over_reference']-late['h0_ratio_current_over_reference'] if early['h0_ratio_defined'] and late['h0_ratio_defined'] else None
            pairs.append(dict(threshold=depth,speed=speed,early_abs_h0_error=ea,late_abs_h0_error=la,
                              abs_h0_early_minus_late=ea-la,early_dominant_h0=dominates(ea,la),late_dominant_h0=dominates(la,ea),
                              early_kernel_error_l2=ek,late_kernel_error_l2=lk,kernel_l2_early_minus_late=ek-lk,
                              early_dominant_kernel=dominates(ek,lk),late_dominant_kernel=dominates(lk,ek),
                              signed_h0_error_early_minus_late=signed_change,constant_additive_h0_error_rejected=abs(signed_change)>0.001,
                              h0_ratio_early_minus_late=ratio_change,constant_multiplicative_ratio_flag=abs(ratio_change)>0.005 if ratio_change is not None else None))
    contrasts=[]
    for kind in ['early','late']:
        for depth in [-24.0,-42.0]:
            a=probes[(depth,1.0,kind)]; z=probes[(depth,25.0,kind)]
            contrasts.append(dict(axis='Speed1-Speed25',threshold=depth,kind=kind,
                                  signed_h0_error_difference=a['independent_first64']['signed_h0_error']-z['independent_first64']['signed_h0_error'],
                                  kernel_error_l2_difference=a['independent_first64']['error_l2']-z['independent_first64']['error_l2']))
        for speed in [1.0,25.0]:
            a=probes[(-42.0,speed,kind)]; z=probes[(-24.0,speed,kind)]
            contrasts.append(dict(axis='Threshold-42-minus-24',speed=speed,kind=kind,
                                  signed_h0_error_difference=a['independent_first64']['signed_h0_error']-z['independent_first64']['signed_h0_error'],
                                  kernel_error_l2_difference=a['independent_first64']['error_l2']-z['independent_first64']['error_l2']))
    all_mid = all(p['mid_invariance_pass'] for p in probes.values())
    primary = all_mid and sum(p['early_dominant_h0'] for p in pairs)>=3 and not any(p['late_dominant_h0'] for p in pairs)
    secondary = all_mid and sum(p['early_dominant_kernel'] for p in pairs)>=3 and not any(p['late_dominant_kernel'] for p in pairs)
    for p,h in plan['pins'].items():
        assert C.sha(p) == h, p
    for p,h in result_pins.items():
        assert C.sha(p) == h, p
    C.dump(LANE / 'RESULT.json',dict(complete=True,scientific_hypothesis_supported=primary,
           verdict='SUPPORTED_DIAGNOSTIC_ONLY' if primary else 'PRIMARY_EARLY_DOMINANCE_NOT_SUPPORTED',
           secondary_kernel_early_dominance_supported=secondary,
           output_mid_invariance_all_pass=all_mid,
           coverage=dict(streams=12,probe_kernels=8,kernel_taps_each=64,original_score_records=sum(len(r['original_scores']['records']) for r in records),rate=48000),
           cases=records,pair_contrasts=pairs,factorial_contrasts=contrasts,source_guards=source_guards,
           root_full_window_score_max_delta=max_root_metric_delta,independent_kernel_metric_max_delta=max_scalar_delta,
           new_reference_calls=0,new_plugin_calls=0,candidate_audio_saved=False,kernel_vectors_saved=False,
           source_unchanged=True,development_candidate_eligibility='NOT_APPLICABLE_NO_CANDIDATE',fresh_acceptance=False,
           limitations=['One deterministic capture perstream; no stochastic confidence interval.','Binary32 interval only bounds sample representation rounding.','These are state-dependent differential responses, not globally LTI impulse responses.','OutputMID invariance constrains detector contamination but does not establish internal architecture.','No candidate or listening/hardware/native-format acceptance.'],
           result_pins=result_pins))
    print('DONE', 'primary',primary,'secondary',secondary,'pairs',len(pairs),'mid',all_mid)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    if sys.argv[1:] == ['freeze']:
        freeze()
    elif sys.argv[1:] == ['analyze']:
        analyze()
    else:
        raise SystemExit('expected freeze or analyze')
