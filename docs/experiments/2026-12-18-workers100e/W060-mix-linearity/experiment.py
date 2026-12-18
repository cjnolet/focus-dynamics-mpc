"""W060: a direct same-Auto/Output shared-wet Mix necessary relation.

No vendor host calls, retained audio, fitted controls, alignment, or DSP edits.
"""
from pathlib import Path
import argparse
import ast
import datetime
import hashlib
import importlib.util
import json
import math
import shutil
import sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
OLD = W/'oracle07-autogain-routing'
NEW = W/'oracle08-fullwet-equal-target-attempt2'


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def builtin(v):
    if isinstance(v, dict):
        return {str(k): builtin(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [builtin(x) for x in v]
    if isinstance(v, np.generic):
        return v.item()
    return v


def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(builtin(v), indent=2, allow_nan=False)+'\n')


def module(p, name):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


E = module(W/'W038-autogain-scalar-mechanism/experiment.py', '_w060_generator')
G = module(M/'parallel20d/06-headroom-gain-oracle/common.py', '_w060_controls')


def check_case(c, report):
    assert report['complete'] and report['component'] == 'IDX LIVE Intelligent Dynamics Stereo'
    h = next(h for h in report['cases'] if h['name'] == c['name'])
    assert h['rate'] == c['rate'] and h['frames'] == c['frames']
    assert h['reported_latency_samples'] == 0 and len(h['events']) == 1
    event = h['events'][0]
    assert event['frame'] == 0
    assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
    pre = next(h for h in report['preflight'] if h['name'] == c['name'])['readbacks'][0]
    expected = c['expected_normalized_readbacks'][0]
    assert set(event['readbacks']) == set(pre) == set(expected) == G.CONTROL_KEYS
    ns = {}
    for key, n in expected.items():
        for rb in [pre[key], event['readbacks'][key]]:
            assert np.float32(rb['normalized_requested']) == np.float32(n), key
            assert np.float32(rb['normalized_readback']) == np.float32(n), key
        ns[key] = float(np.float32(event['readbacks'][key]['normalized_readback']))
    actual = G.inverse(ns, c['controls'][0])
    assert actual == c['actual_exposed_core_controls'][0]
    return h, ns, actual


def metadata():
    """Validate source/control provenance without reading any output samples."""
    old_plan = read(OLD/'reference/capture-plan.json')
    old_host = read(OLD/'reference/HOST-REPORT.json')
    old_manifest = read(W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT-MANIFEST.json')
    new_manifest = read(NEW/'ACQUISITION-RESULT.json')
    for m in [old_manifest, new_manifest]:
        for key in ['root_serialized_capture', 'cached_validation_uint32_exact',
                    'component_pins_verified', 'all_control_readbacks_exact',
                    'all_API_latencies_zero', 'once_only_no_retry']:
            assert m[key] is True, key
    assert old_plan['reference_component'] == 'IDX LIVE Intelligent Dynamics Stereo'
    pairs = []
    for rate in [48000, 96000]:
        for knee in ['hard', 'soft']:
            old_name = f'w038-{knee}-auto-r{rate:06d}'
            new_name = f'w055-{knee}-auto-r{rate:06d}'
            c63 = next(c for c in old_plan['cases'] if c['name'] == old_name)
            cp = NEW/'reference'/f'{new_name}-CAPTURE-PLAN.json'
            hp = NEW/'reference'/f'{new_name}-HOST-REPORT.json'
            new_plan = read(cp)
            assert new_plan['reference_component'] == old_plan['reference_component']
            assert new_plan['reference_bundle'] == old_plan['reference_bundle']
            assert len(new_plan['cases']) == 1
            c100 = new_plan['cases'][0]
            assert c100['name'] == new_name
            h63, n63, p63 = check_case(c63, old_host)
            h100, n100, p100 = check_case(c100, read(hp))
            for field in ['rate', 'frames', 'bounds', 'windows', 'input_formula_key',
                          'input_sha256', 'input_f32_sha256']:
                assert c63[field] == c100[field], field
            for pair in [(c63['controls'][0], c100['controls'][0]),
                         (p63, p100), (n63, n100)]:
                assert {k: v for k, v in pair[0].items() if k != 'mix'} == {
                    k: v for k, v in pair[1].items() if k != 'mix'}
            assert p63['mix'] == 63. and p100['mix'] == 100.
            assert p63['output'] == p100['output'] == -18.
            assert p63['auto_gain'] == p100['auto_gain'] == 'Auto '
            x = E.generate(c63)
            generated_hash = hashlib.sha256(x.tobytes()).hexdigest()
            assert generated_hash == c63['input_f32_sha256']
            assert generated_hash == sha(c63['input_f32'])
            del x
            r63 = next(r for r in old_manifest['cases'] if r['name'] == old_name)
            r100 = next(r for r in new_manifest['cases'] if r['name'] == new_name)
            assert r63['actual_process_controls'] == [p63]
            assert r100['actual_process_controls'] == [p100]
            assert r100['input_raw_sha256'] == generated_hash
            reference63 = OLD/'reference'/h63['output']
            reference100 = NEW/'reference'/h100['output']
            assert reference63 == Path(r63['reference'])
            assert reference100 == Path(r100['reference_raw'])
            pairs.append(dict(name=f'{knee}-r{rate:06d}', knee=knee, rate=rate,
                mix63_case=c63, mix100_case=c100,
                reference63=str(reference63), reference63_sha256=r63['reference_sha256'],
                reference100=str(reference100), reference100_sha256=r100['reference_raw_sha256'],
                normalized63=n63, normalized100=n100,
                input_raw_sha256=generated_hash, metadata_exact=True,
                input_and_all_nonmix_controls_equal=True,
                capture_API_latency_samples=[0, 0], capture_plan100=str(cp), host_report100=str(hp)))
    return pairs


def blend(rate, target, frames):
    a = 1-math.exp(-1/(rate*.020))
    b = 1.
    out = np.empty(frames)
    for n in range(frames):
        b += (target-b)*a
        out[n] = b
    return out


def blend_budget(rate, target, frames):
    # W050's independently audited geometric error bound, reimplemented here.
    u = np.finfo(np.float32).eps*.5
    a = 1-math.exp(-1/(rate*.020))
    af, tf = float(np.float32(a)), float(np.float32(target))
    q = max(1-a, 1-af)
    local = (4*u*max(1., abs(target)) + abs(af-a)*abs(1-target)
             + af*abs(tf-target))
    return local*(-np.expm1((np.arange(frames, dtype=float)+1)*math.log(q)))/(1-q)


def project(q, quantity):
    q = np.asarray(q, dtype=float)
    if quantity == 'stereo':
        return q
    return .5*(q[:, 0]+(1 if quantity == 'mid' else -1)*q[:, 1])


def score(y63, y100, x, c):
    assert y63.shape == y100.shape == x.shape == (c['frames'], 2)
    assert y63.dtype == y100.dtype == x.dtype == np.float32
    assert all(np.isfinite(q).all() for q in [y63, y100, x])
    xx, yf, yp = x.astype(float), y100.astype(float), y63.astype(float)
    target = float(np.float32(c['actual_exposed_core_controls'][0]['mix']))*.01
    b = blend(c['rate'], target, len(x))[:, None]
    db = blend_budget(c['rate'], target, len(x))[:, None]
    prediction = xx+b*(yf-xx)
    u32, u64 = np.finfo(np.float32).eps*.5, np.finfo(float).eps*.5
    e100 = 16*u32*(abs(yf)+abs(xx))
    e63 = 16*u32*(abs(yp)+abs(xx)+abs(b)*(abs(yf)+abs(xx)))
    budget = (e63+abs(b)*e100+db*(abs(yf-xx)+e100)
              +128*u64*(abs(prediction)+abs(xx)+abs(yf)+1e-30))
    rows = []
    for label, (a, z) in c['windows'].items():
        for quantity in ['stereo', 'mid', 'side']:
            yy, rr = project(prediction[a:z], quantity), project(yp[a:z], quantity)
            # Triangle inequality for MID/SIDE projection, no cancellation of uncertainty.
            bb = budget[a:z] if quantity == 'stereo' else .5*(budget[a:z, 0]+budget[a:z, 1])
            err = abs(yy-rr)
            excess = np.maximum(err-bb, 0.)
            perframe = excess.max(axis=1) if quantity == 'stereo' else excess
            rms = float(np.sqrt(np.mean(excess*excess)))
            fraction = float(np.mean(perframe > 0))
            rows.append(dict(label=label, quantity=quantity, bounds=[a, z], frames=z-a,
                **E.metric(yy, rr), budget_peak=float(bb.max()),
                positive_excess_rms=rms, positive_excess_peak=float(excess.max()),
                above_budget_channel_or_projection_samples=int(np.count_nonzero(excess > 0)),
                above_budget_frames=int(np.count_nonzero(perframe > 0)), above_budget_fraction=fraction,
                robust_active_rejection=bool(rms > 1e-6 and fraction >= .01)))
    prefix = next(q for q in rows if q['label'] == 'side_prefix' and q['quantity'] == 'stereo')
    active = next(q for q in rows if q['label'] == 'active_all' and q['quantity'] == 'stereo')
    return dict(records=rows, full=rows[0], active=active, prefix=prefix,
        headroom_pass=max(float(abs(q).max()) for q in [yp, yf, prediction]) < .9,
        prefix_numerics_pass=prefix['positive_excess_rms'] <= 1e-7 and prefix['positive_excess_peak'] <= 1e-6,
        all_budget_pass=all(q['above_budget_frames'] == 0 for q in rows),
        all_records_strict=all(q['strict'] for q in rows),
        peaks={k: float(abs(v).max()) for k, v in [('mix63', yp), ('mix100', yf), ('prediction', prediction)]},
        clipping={str(t): {k: int(np.count_nonzero(abs(q) >= t)) for k, q in [
            ('mix63', yp), ('mix100', yf), ('prediction', prediction)]} for t in [.989999, .99]},
        unexpected_prediction_ceiling={str(t): int(np.count_nonzero((abs(prediction) >= t)&(abs(yp) < .9))) for t in [.989999, .99]},
        full_frames=len(x), known_blend_target=target, known_blend_range=[float(b.min()), float(b.max())],
        maximum_blend_state_bound=float(db.max()), no_mask_or_dropped_frames=True)


def verdict(pairs, engineering=True):
    guards = (engineering and len(pairs) == 4
              and all(p['headroom_pass'] and p['prefix_numerics_pass'] for p in pairs.values()))
    rejected = {knee: all(pairs[f'{knee}-r{rate:06d}']['active']['robust_active_rejection']
                         for rate in [48000, 96000]) for knee in ['hard', 'soft']}
    status = ('INCONCLUSIVE_GUARD_FAILURE' if not guards else
              'REJECT_SHARED_WET_PARALLEL_MIX_BOTH_KNEES_RATES' if all(rejected.values()) else
              'PARTIAL_KNEE_REJECTION' if any(rejected.values()) else
              'NOT_REJECTED_WITHIN_REGISTERED_NUMERICS_CLASS' if all(p['all_budget_pass'] for p in pairs.values()) else
              'UNRESOLVED_INTERMEDIATE_RESIDUAL')
    return dict(status=status, engineering_prefix_headroom_guards=guards,
                two_rate_rejection=rejected, unique_vendor_architecture_identified=False,
                production_fix_accepted=False)


def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    for p in R.glob('*.py'):
        ast.parse(p.read_text())
    json.dumps(builtin(dict(n=np.int64(1), f=np.float64(.1), b=np.bool_(True), zero=None)), allow_nan=False)
    pairs = metadata()
    dump(R/'METADATA-PREFLIGHT.json', dict(complete=True, all_pass=True, pairs=pairs,
        output_audio_samples_read=0, metadata_checks_precede_output_hashing=True,
        manual_Output_quantization_irrelevant='Both compared streams are Auto and use exact public grid Output -18 dB. No Manual stream or makeup-law ratio enters the equation.'))
    baseline = read(W/'BASELINE.json')
    paths = list(R.glob('*.py'))+[R/'METADATA-PREFLIGHT.json', W/'CHARTER.md', W/'BASELINE.json',
        W/'libcurrent-main.dylib', W/'W038-autogain-scalar-mechanism/experiment.py',
        W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT-MANIFEST.json',
        W/'W050-autogain-neutral-discriminator/experiment.py',
        W/'W050-autogain-neutral-discriminator/PLAN-FREEZE.json',
        W/'W050-autogain-neutral-discriminator/BLEND-TEST-v2.json',
        W/'W050-autogain-neutral-discriminator/AUDIT.json',
        W/'W055-autogain-fullwet-equal-target/PLAN-FREEZE.json',
        W/'W059-output-quantization/PLAN-FREEZE.json',
        OLD/'reference/capture-plan.json', OLD/'reference/HOST-REPORT.json',
        OLD/'ROOT-ATTESTATION.json', OLD/'ROOT-ORACLE-FREEZE.json',
        NEW/'ACQUISITION-RESULT.json', NEW/'ROOT-ORACLE-FREEZE.json', HOST,
        M/'parallel20d/06-headroom-gain-oracle/common.py',
        M/'parallel20d/independent-denormal-review/scoped_core.py',
        M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']
    pins = {str(p.resolve()): sha(p) for p in paths}
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
        pins[p] = h
    assert sha(W/'libcurrent-main.dylib') == baseline['library_sha256']
    for pair in pairs:
        for field in ['reference63', 'reference100']:
            p = pair[field]
            assert sha(p) == pair[field+'_sha256']
            pins[p] = pair[field+'_sha256']
        for field in ['capture_plan100', 'host_report100']:
            pins[pair[field]] = sha(pair[field])
        p = pair['mix63_case']['input_f32']
        pins[p] = pair['input_raw_sha256']
    plan = dict(complete=True, worker='W060', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        hypothesis='A true parallel Mix shares the exact same wet path independent of Mix: y63=x+b(t)*(y100-x), with identical Auto/-18 controls, source, reset and raw sample clock.',
        novelty='Direct cross-capture Mix63 vs Mix100 with same AG and exact grid Output -18. Neither AG makeup formula nor off-grid Manual Output enters this relation; W038/W050/W055/W059 original gates and verdicts remain unchanged.',
        state='b reset1; before every sample b+=(.63-b)*(1-exp(-1/(fs*.020))). Actual inverse control becomes float32 63 exactly; fullwet b=1 throughout. No staging, priming, extra reset, delay, FIFO or audio-derived parameter.',
        relation='Predict raw double p=x+b*(y100-x); residual p-y63; no clipping of the prediction, no division by audio, no gain/time/phase/alignment fitting.',
        budget=dict(u='u32=2^-24,u64=2^-53; e100=16*u32*(abs(y100)+abs(x)); e63=16*u32*(abs(y63)+abs(x)+abs(b)*(abs(y100)+abs(x)))',
            blend='W050 geometric bound reimplemented: alpha=1-exp(-1/(fs*.020)); alphaF=f32(alpha); targetF=f32(.63); q=max(1-alpha,1-alphaF); A=4*u32*max(1,abs(target))+abs(alphaF-alpha)*abs(1-target)+alphaF*abs(targetF-target); db=A*(1-q^(n+1))/(1-q).',
            total='e63+abs(b)*e100+db*(abs(y100-x)+e100)+128*u64*(abs(p)+abs(x)+abs(y100)+1e-30). MID/SIDE budget=(budgetL+budgetR)/2 by triangle inequality.',
            derivation='Each terminal route allows16float32 unit-roundoffs scaled by all additive terms, including cancellation against x. Error of fullwet output propagates through b; independent blend-state deviation multiplies wet-minus-dry, including fullwet error. This is deliberately more permissive than double-state core. No error threshold is selected from reference outputs.'),
        guards=dict(metadata='All four exact generated input hashes and all non-Mix nominal/normalized/inverse controls match before reading output samples. Root capture attestations and API0 retained.',
            engineering='Current8 core streams all finite/API0 and all108 records within budget, four nonlinear-shared-wet positive mocks within budget, fixed active-only Mix-dependent one-pole profile negative detected both knees/rates; direct binary32 blend verification at48/96k targets.63/1 for4seconds and independent numerical audit.',
            prefix='Allfour side_prefix stereo positive-excess RMS<=1e-7 AND peak<=1e-6. This is a newly frozen numerical-class guard; old W055/W038 prefix limits/results are not altered.',
            headroom='Every frame of both actual outputs and raw prediction has abs<.9; allframes/clippingcounts retained regardless.',
            rejection='Each knee must have active_all stereo RMS(max(abs(residual)-budget,0))>1e-6 AND >=1percent active frames above budget at BOTH48/96k. Bothknees required for main rejection verdict.',
            not_rejected='All108 full/named stereo/MID/SIDE records have zero above-budget frames after guards. Otherwise partial/unresolved, never force architecture identification.'),
        order=[p['name'] for p in pairs], coverage='4pairs x9originalwindows x3quantities=108 scalar records for each reference/core/mock panel; full4seconds192k/384kframes perstream retained.',
        tests='Verify actual W050 blend proof only for needed48/96k,.63/1 programs4sec; re-use prior independent36-program proof as contextual evidence. Closed-form state/fsum scalar audit of full/prefix/active stereo/MID/SIDE only; no census or historical replay.',
        permits=dict(reference_calls=0, audio_files_saved=0, production_edits=0, git_mutations=0, device_actions=0, subagents=0),
        limits=['Necessary shared-wet20msparallel relation on seen cached4secondsource, not unique architecture.',
            'Mix-dependent upstream profile/filter gain, detector path, nonlinear stages or another dry/wet law remain alternatives.',
            'A robust failure may motivate one later separately frozen structural filter-gainMix candidate; no such candidate or acceptance in W060.',
            'No full248/fresh/native387/ARM/state/UI/hardwareCPU/listening/audibleidentity claim. API0 differs from causalfilter/envelopephase.'], pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('W060_FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)


def verify():
    p = read(R/'PLAN-FREEZE.json')
    for f, digest in p['pins'].items():
        assert sha(f) == digest, f
    return p


def engineering():
    verify()
    pairs = read(R/'METADATA-PREFLIGHT.json')['pairs']
    blend_checks = []
    for rate in [48000, 96000]:
        for target in [.63, 1.]:
            frames = 4*rate
            a = 1-math.exp(-1/(rate*.020))
            af, tf = np.float32(a), np.float32(target)
            exact, f = 1., np.float32(1.)
            budget = blend_budget(rate, target, frames)
            worst = fraction = 0.
            failures = 0
            for n in range(frames):
                exact += (target-exact)*a
                f = np.float32(f+np.float32(np.float32(tf-f)*af))
                err = abs(float(f)-exact)
                worst = max(worst, err)
                fraction = max(fraction, err/budget[n])
                failures += int(err > budget[n])
            blend_checks.append(dict(rate=rate, target=target, frames=frames,
                max_error=worst, max_fraction_of_bound=fraction, failures=failures))
    assert all(q['failures'] == 0 for q in blend_checks)
    host = module(HOST, '_w060_host')
    scope = module(M/'parallel20d/independent-denormal-review/scoped_core.py', '_w060_scope')
    Core = scope.make_scoped_core(host.Core, M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    cores, positive, negative = {}, {}, {}
    scope_calls = channel_samples = 0
    for pair in pairs:
        c63, c100 = pair['mix63_case'], pair['mix100_case']
        x = E.generate(c63)
        ys = []
        for c in [c63, c100]:
            with Core(W/'libcurrent-main.dylib', c['rate']) as core:
                assert core.latency == 0
                y = np.empty_like(x)
                for at in range(0, len(x), 128):
                    y[at:at+128] = core.process(x[at:at+128], c['actual_exposed_core_controls'][0])
                    assert core.latency == 0
                scope_calls += core.scope_calls
            channel_samples += y.size
            ys.append(y)
        cores[pair['name']] = score(ys[0], ys[1], x, c63)
        n = np.arange(len(x))
        wet = np.tanh(3*x.astype(float))*(.23+.05*np.sin(2*math.pi*7*n/c63['rate']))[:, None]
        b = blend(c63['rate'], .63, len(x))[:, None]
        y100 = wet.astype(np.float32)
        y63 = (x+b*(wet-x)).astype(np.float32)
        positive[pair['name']] = score(y63, y100, x, c63)
        # Fixed nonparallel structural mock: Mix63 uses an active-only filtered profile.
        hist = np.zeros(2)
        altered = wet.copy()
        for at in range(len(x)):
            hist += .15*(wet[at]-hist)
            if 2*c63['rate'] <= at < 15*c63['rate']//4:
                altered[at] = .7*wet[at]+.3*hist
        wrong = (x+b*(altered-x)).astype(np.float32)
        negative[pair['name']] = score(wrong, y100, x, c63)
        del x, ys, wet, y63, y100, wrong, altered
    assert all(q['all_budget_pass'] and q['all_records_strict'] for q in cores.values())
    assert verdict(positive)['status'] == 'NOT_REJECTED_WITHIN_REGISTERED_NUMERICS_CLASS'
    assert verdict(negative)['status'] == 'REJECT_SHARED_WET_PARALLEL_MIX_BOTH_KNEES_RATES'
    # Public controls mismatch must abort, rather than silently substitute controls.
    c = pairs[0]['mix100_case']
    h = read(pairs[0]['host_report100'])
    h['cases'][0]['events'][0]['readbacks']['mix']['normalized_readback'] = .5
    caught = False
    try:
        check_case(c, h)
    except AssertionError:
        caught = True
    assert caught
    verify()
    dump(R/'ENGINEERING.json', dict(complete=True, all_pass=True, blend_checks=blend_checks,
        core_pairs=cores, positive_pairs=positive, negative_pairs=negative,
        core_streams=8, core_channel_samples=channel_samples, scope_calls=scope_calls,
        core_API_latency_zero=True, positive_decision=verdict(positive), negative_decision=verdict(negative),
        wrong_control_readback_rejected=True, retained_audio_files=0, vendor_calls=0))
    print('W060_ENGINEERING_PASS', flush=True)


def references():
    verify()
    assert read(R/'ENGINEERING.json')['all_pass']
    pairs = read(R/'METADATA-PREFLIGHT.json')['pairs']
    rows = {}
    for pair in pairs:
        c = pair['mix63_case']
        x = E.generate(c)
        y63 = np.fromfile(pair['reference63'], np.float32).reshape(-1, 2)
        y100 = np.fromfile(pair['reference100'], np.float32).reshape(-1, 2)
        rows[pair['name']] = score(y63, y100, x, c)
        del x, y63, y100
    result = dict(complete=True, worker='W060', experiment_count=1,
        verdict=verdict(rows), pairs=rows, records=sum(len(v['records']) for v in rows.values()),
        reference_streams_read=8, reference_pairs=4, distinct_input_rates=2,
        all_frames_and_nine_windows_retained=True, metrics_are_overlapping_not_independent_trials=True,
        manual_Output_quantization_enters_relation=False, new_reference_calls=0,
        candidate_patch=False, development_eligible=False, production_acceptance=False,
        retained_generated_audio_files=0, no_fitted_gain_time_phase_alignment=True,
        original_W038_W050_W055_W059_unchanged=True, plan_sha256=sha(R/'PLAN-FREEZE.json'),
        engineering_sha256=sha(R/'ENGINEERING.json'),
        limits=read(R/'PLAN-FREEZE.json')['limits'])
    verify()
    dump(R/'RESULT.json', result)
    print(result['verdict']['status'], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['freeze', 'engineering', 'reference'])
    a = p.parse_args()
    {'freeze': freeze, 'engineering': engineering, 'reference': references}[a.command]()
