"""W054: test manual Output post-Mix / Auto Gain wet-only dry routing.

No vendor plugin is loaded. Original cached captures are read pairwise; generated
inputs and core/mock outputs are held in memory and discarded after scalar scoring.
"""
from pathlib import Path
import ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
O = W / 'oracle07-autogain-routing/reference'
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def module(p, name):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

E = module(W / 'W038-autogain-scalar-mechanism/experiment.py', '_w054_equations')

def freeze():
    assert shutil.disk_usage(R).free > 4 * 1024**3
    ast.parse(Path(__file__).read_text())
    payload = read(O / 'capture-plan.json')
    host = read(O / 'HOST-REPORT.json')
    paths = [Path(__file__).resolve(), W/'CHARTER.md', W/'BASELINE.json',
             W/'W038-autogain-scalar-mechanism/experiment.py',
             W/'W038-autogain-scalar-mechanism/CAPTURE-PROPOSAL.json',
             W/'W050-autogain-neutral-discriminator/PLAN-FREEZE.json',
             W/'W050-autogain-neutral-discriminator/RESULT.json',
             W/'W050-autogain-neutral-discriminator/REPORT.md',
             O/'capture-plan.json', O/'HOST-REPORT.json', W/'libcurrent-main.dylib',
             HOST, M/'parallel20d/independent-denormal-review/scoped_core.py',
             M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib']
    for c, h in zip(payload['cases'], host['cases']):
        assert c['name'] == h['name']
        assert c['controls'][0]['output'] == -18.
        assert c['actual_exposed_core_controls'][0]['output'] != 0.
        paths.extend([Path(c['input']), Path(c['input_f32']), O/h['output']])
    pins = {str(p): sha(p) for p in paths}
    pins.update(read(W/'BASELINE.json')['source_pins'])
    plan = dict(complete=True, worker='W054', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        before_new_scientific_outputs=True,
        hypothesis='Manual Output multiplies dry as well as wet; Auto Gain multiplies only a common wet waveform. A necessary relation is det(yM-gM*(1-b)*x,yA-gM*(1-b)*x)=0, without knowing/fitting the Auto Gain law.',
        novelty='W050 assumes unscaled dry coefficient1-b; W053 tests Auto Gain multiplying the whole postblend signal. This tests manual Output postblend with Auto Gain wet-only. Output is actually-18dB, so the two dry coefficients differ and this test is identifiable.',
        equations=dict(manual='yM=gM*((1-b)*x+b*w)', auto='yA=gM*((1-b)*x+b*a*w), with arbitrary scalar a and common vector w',
            states='Original exact float target/table for Manual Output; unity-reset20ms recursive gain gM and blend b, update before each sample at actual exposed controls. No fit or delay.',
            dry='c=gM*(1-b); u=yM-c*x; v=yA-c*x; D=uL*vR-uR*vL',
            gain_blend_bound='For any target t: uf=2^-24; alphaF=float32(alpha); tF=float32(t); q=max(1-alpha,1-alphaF); A=4uf*max(1,abs(t))+abs(alphaF-alpha)*abs(1-t)+alphaF*abs(tF-t); delta=A*(1-q^n)/(1-q). Same deliberately permissive binary32 recurrence class asW050.',
            dry_bound='delta_c=abs(1-b)*delta_g+abs(g)*delta_b+delta_g*delta_b',
            determinant_bound='Triangle bound for16uf*(abs(y)+abs(c*x)) channel arithmetic +abs(B)*delta_c +32ud product terms, B=xL*(yMR-yAR)+xR*(yAL-yML). No quadratic dry uncertainty term because shared dry subtraction makes determinant affine in c.',
            zero_flags='All denominator-zero frames retained as counts; normalized sine is descriptive only.'),
        tests=dict(mock='Four cached-metadata pairs, exact procedural MID/SIDE; common nonlinear stereo vector .4*tanh(fixed2x2matrix*x), arbitrary scalar gains. Post-Output-dry positive must fit budget; unscaled-dry negative must reject active_all. This validates identifiability without estimating any scalar.',
            core='Eight current-core streams, raw128 actual controls, scoped FP. Hypothesis is expected to reject on known unscaled-dry core; source introspection independently establishes its routing. All API latencies0. No DSP edit.',
            reference='Same four cached W038 pairs, all9original windows and every raw frame. Clean interpretation requires full manual/auto peaks<.9 and finite. For each knee robust rejection requires active_all positive-excess RMS>1e-7 AND at least1%frames beyond budget at both48/96k; else unresolved/not-rejected. This is a necessary-relation test, not waveform acceptance.',
            audit='Recompute closed-form gain/blend and determinant with independent fsum reductions; compare scalar records and robust decisions. Finite/JSON/source/pin checks.'),
        limitations=['Conditional on stated common-wet/scalar and dry-routing class; arbitrary nonlinear or active-dependent dry routing remains possible.',
            'No invented parameter combination, optimization, fitted gain/phase/time/blend, per-case alignment, resampling, priming or reset.',
            'No candidateDSP/newreference/fresh248/native387/ARM/UI/CPU/listening or sonic-identity acceptance.'],
        permissions=dict(reference_calls=0, audio_files_saved=0, production_edits=0, Git_mutations=0, device_actions=0),
        pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)

def verify():
    for p, h in read(R/'PLAN-FREEZE.json')['pins'].items():
        assert sha(p) == h, p

def state_bound(rate, target, n):
    alpha = 1-math.exp(-1/(rate*.020))
    af, tf = float(np.float32(alpha)), float(np.float32(target))
    q = max(1-alpha, 1-af)
    local = 4*2.**-24*max(1., abs(target)) + abs(af-alpha)*abs(1-target) + af*abs(tf-target)
    return local * (1-np.power(q, np.arange(1, n+1, dtype=float))) / (1-q)

def dry_state(c, closed=False):
    p = c['actual_exposed_core_controls'][0]
    if closed:
        alpha = 1-math.exp(-1/(c['rate']*.020))
        n = np.arange(1, c['frames']+1, dtype=float)
        gt = E.target(p)
        bt = float(np.float32(p['mix']))*.01
        g = gt + (1-gt)*np.power(1-alpha, n)
        b = bt + (1-bt)*np.power(1-alpha, n)
    else:
        g, b = E.states(c, [p])
        gt = E.target(p)
        bt = float(np.float32(p['mix']))*.01
    dg = state_bound(c['rate'], gt, c['frames'])
    db = state_bound(c['rate'], bt, c['frames'])
    return g*(1-b), abs(1-b)*dg+abs(g)*db+dg*db, g, b

def score(ym, ya, x, c, closed=False, independent_reductions=False):
    coeff, dc, g, b = dry_state(c, closed)
    x = x.astype(float)
    ym, ya = ym.astype(float), ya.astype(float)
    dry = coeff[:, None]*x
    u, v = ym-dry, ya-dry
    det = u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]
    B = x[:, 0]*(ym[:, 1]-ya[:, 1])+x[:, 1]*(ya[:, 0]-ym[:, 0])
    em = 16*2.**-24*(abs(ym)+abs(dry))
    ea = 16*2.**-24*(abs(ya)+abs(dry))
    budget = (abs(u[:, 0])*ea[:, 1]+abs(v[:, 1])*em[:, 0]+em[:, 0]*ea[:, 1]
              +abs(u[:, 1])*ea[:, 0]+abs(v[:, 0])*em[:, 1]+em[:, 1]*ea[:, 0]
              +abs(B)*dc+32*2.**-53*(abs(u[:, 0]*v[:, 1])+abs(u[:, 1]*v[:, 0])+1e-30))
    denom = np.hypot(u[:, 0], u[:, 1])*np.hypot(v[:, 0], v[:, 1])
    sine = np.divide(det, denom, out=np.zeros_like(det), where=denom>0)
    rms = lambda z: math.sqrt(math.fsum(float(t)*float(t) for t in z)/len(z)) if independent_reductions else float(np.sqrt(np.mean(z*z)))
    records = []
    for label, (a, z) in c['windows'].items():
        d, bu = det[a:z], budget[a:z]
        ex = np.maximum(abs(d)-bu, 0.)
        rex, count = rms(ex), int(np.count_nonzero(ex>0))
        records.append(dict(label=label, bounds=[a, z], frames=z-a,
            determinant_rms=rms(d), determinant_peak=float(np.max(abs(d))),
            maximum_rounding_budget=float(np.max(bu)), rms_positive_excess=rex,
            excess_frames=count, excess_fraction=count/(z-a),
            normalized_sine_rms=rms(sine[a:z]), zero_denominator_frames=int(np.count_nonzero(denom[a:z]==0)),
            robust_rejection=bool(rex>1e-7 and count/(z-a)>=.01)))
    return dict(records=records, full_frames=len(x), all_finite=bool(np.isfinite(det).all()),
        headroom_pass=bool(max(float(np.max(abs(ym))), float(np.max(abs(ya))))<.9),
        peak_manual=float(np.max(abs(ym))), peak_auto=float(np.max(abs(ya))),
        all_budget_pass=all(r['excess_frames']==0 for r in records),
        dry_coefficient_range=[float(np.min(coeff)), float(np.max(coeff))],
        unscaled_dry_coefficient_range=[float(np.min(1-b)), float(np.max(1-b))])

def active(row):
    return next(r for r in row['records'] if r['label']=='active_all')

def run():
    verify()
    cs = {c['name']: c for c in read(O/'capture-plan.json')['cases']}
    host = {c['name']: c for c in read(O/'HOST-REPORT.json')['cases']}
    pairs = read(W/'W038-autogain-scalar-mechanism/CAPTURE-PROPOSAL.json')['pairs']
    H = module(HOST, '_w054_host')
    S = module(M/'parallel20d/independent-denormal-review/scoped_core.py', '_w054_scope')
    Core = S.make_scoped_core(H.Core, M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    mocks, core_rows, refs, audits = {}, {}, {}, []
    max_audit_difference = 0.
    total_samples = 0
    for pair in pairs:
        cm, ca = cs[pair['manual']], cs[pair['auto']]
        x = E.generate(cm)
        g, b = E.states(cm, cm['actual_exposed_core_controls'])
        n = np.arange(len(x), dtype=float)
        ga = .8 + .3*np.sin(2*math.pi*7*n/cm['rate'])
        wet = .4*np.tanh(x.astype(float) @ np.array([[.7, .3], [.1, .8]]))
        dry = g[:, None]*(1-b[:, None])*x
        ym = (dry+g[:, None]*b[:, None]*wet).astype(np.float32)
        ya = (dry+g[:, None]*b[:, None]*ga[:, None]*wet).astype(np.float32)
        positive = score(ym, ya, x, cm)
        wrong_dry = (1-b[:, None])*x
        ym_bad = (wrong_dry+g[:, None]*b[:, None]*wet).astype(np.float32)
        ya_bad = (wrong_dry+g[:, None]*b[:, None]*ga[:, None]*wet).astype(np.float32)
        negative = score(ym_bad, ya_bad, x, cm)
        assert positive['all_budget_pass'] and active(negative)['robust_rejection']
        mocks[pair['name']] = dict(positive=positive, negative=negative)
        ys, scope_calls = [], []
        for c in [cm, ca]:
            with Core(W/'libcurrent-main.dylib', c['rate']) as h:
                assert h.latency == 0
                parts = [h.process(x[a:a+128], c['actual_exposed_core_controls'][0]) for a in range(0, len(x), 128)]
                y = np.concatenate(parts)
                assert h.latency == 0
                scope_calls.append(h.scope_calls)
            ys.append(y)
        core_rows[pair['name']] = score(*ys, x, cm) | dict(API_latency=0, scope_calls=scope_calls,
            output_hashes=[hashlib.sha256(y.tobytes()).hexdigest() for y in ys])
        assert active(core_rows[pair['name']])['robust_rejection']
        total_samples += sum(y.size for y in ys)
        ys = [np.fromfile(O/host[c['name']]['output'], np.float32).reshape(-1, 2) for c in [cm, ca]]
        ref = score(*ys, x, cm)
        assert ref['all_finite']
        refs[pair['name']] = ref
        audit = score(*ys, x, cm, closed=True, independent_reductions=True)
        comparisons = 0
        for old, new in zip(ref['records'], audit['records']):
            for key in ['determinant_rms', 'determinant_peak', 'maximum_rounding_budget', 'rms_positive_excess', 'normalized_sine_rms']:
                delta = abs(old[key]-new[key]); max_audit_difference = max(max_audit_difference, delta)
                assert delta < 1e-10+1e-10*abs(old[key]), (pair['name'], key, delta)
                comparisons += 1
            for key in ['excess_frames', 'zero_denominator_frames', 'robust_rejection']:
                assert old[key] == new[key]
                comparisons += 1
        audits.append(dict(pair=pair['name'], all_pass=True, scalar_comparisons=comparisons))
        del x, ys, wet, ym, ya, ym_bad, ya_bad, parts
    verdicts = {knee: all(refs[f'{knee}-r{rate:06d}']['headroom_pass'] and active(refs[f'{knee}-r{rate:06d}'])['robust_rejection'] for rate in [48000, 96000]) for knee in ['hard', 'soft']}
    dump(R/'MOCK-TEST.json', dict(complete=True, all_pass=True, pairs=mocks))
    dump(R/'CORE-TEST.json', dict(complete=True, known_unscaled_dry_negative_control_rejects=True, pairs=core_rows,
        core_streams=8, channel_samples=total_samples, audio_saved=0))
    dump(R/'REFERENCE-RESULT.json', dict(complete=True, hypothesis='Manual Output postMix / Auto Gain wet-only commonwet',
        pairs=refs, two_rate_rejection_by_knee=verdicts, all_raw_frames_included=True, new_reference_calls=0))
    dump(R/'AUDIT.json', dict(complete=True, all_pass=True, pairs=audits, maximum_scalar_difference=max_audit_difference,
        independence='Separate closed-form control states and math.fsum reductions; determinant/budget function shared, so not an independent DSP or complete second scorer.',
        notes='Original W050/W038 outcomes unchanged.'))
    result = dict(complete=True, worker='W054', experiment_count=1,
        verdict='REJECT_MANUAL_OUTPUT_POSTMIX_COMMON_WET_RELATION' if all(verdicts.values()) else 'UNRESOLVED_OR_NOT_REJECTED',
        development_eligible=False, true_acceptance=False, source_promotion=False,
        two_rate_rejection_by_knee=verdicts,
        active_summary={k: active(v) for k, v in refs.items()},
        coverage=dict(cached_reference_pairs=4, original_windows=36, core_streams=8, core_channel_samples=total_samples,
                      synthetic_positive_pairs=4, synthetic_negative_pairs=4, audit_scalar_comparisons=sum(x['scalar_comparisons'] for x in audits)),
        identifiability='Actual manual Output=-18dB; differs from0, so unscaled1-b versus manualGain*(1-b) are distinguishable with active non-collinear stereo wet/input. PureSIDE prefix alone remains degenerate.',
        implication='Together with W050, rules out both tested standard dry coefficient placements under a common wet scalar. Does not identify whether remaining departure is active profile/detector, internal nonlinearity, or another dry-routing law.',
        candidate_patch=None, additional_capture_needed_for_this_test=False,
        unchanged_prior_verdicts=True, reference_calls=0, new_audio_files=0, production_edits=0, Git_mutations=0, device_actions=0)
    verify()
    dump(R/'RESULT.json', result)

if __name__ == '__main__':
    {'freeze': freeze, 'run': run}[sys.argv[1]]()
