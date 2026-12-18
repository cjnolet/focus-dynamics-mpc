"""W053: fixed AutoGain-after-Mix forward test and scalar-free necessity check.

No vendor/plugin loads, production edits or retained generated media. Cached
references are processed one pair at a time and all samples enter full metrics.
"""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
S = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
LIVE = Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
P = W/'W038-autogain-scalar-mechanism'
O = W/'oracle07-autogain-routing/reference'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v, indent=2, allow_nan=False)+'\n')

def module(p, name):
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

E = module(P/'experiment.py', '_w053_original_generator')

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    ast.parse(Path(__file__).read_text())
    json.dumps({'finite': 0., 'null': None}, allow_nan=False)
    payload = read(O/'capture-plan.json')
    host = read(O/'HOST-REPORT.json')
    paths = [Path(__file__).resolve(), W/'CHARTER.md', W/'BASELINE.json',
             P/'experiment.py', P/'CAPTURE-PROPOSAL.json', P/'REFERENCE-REPORT.md',
             O/'capture-plan.json', O/'HOST-REPORT.json',
             W/'oracle07-autogain-routing/ROOT-ATTESTATION.json',
             W/'W050-autogain-neutral-discriminator/PLAN-FREEZE.json',
             M/'parallel20d/09-gain-placement/REPORT.md']
    assert len(payload['cases']) == len(host['cases']) == 8
    pins = {str(p): sha(p) for p in paths}
    pins.update(read(W/'BASELINE.json')['source_pins'])
    for c, h in zip(payload['cases'], host['cases']):
        assert c['name'] == h['name']
        for key in ['input', 'input_f32']:
            pins[c[key]] = sha(c[key])
        p = O/h['output']
        pins[str(p)] = sha(p)
    headers = []
    for p in sorted((S/'include/focus').glob('*.hpp')):
        live = LIVE/'include/focus'/p.name
        assert sha(p) == sha(live), p
        headers.append({'name': p.name, 'source_sha256': sha(p), 'live_sha256': sha(live)})
        pins[str(live)] = sha(live)
    assert len(headers) == 8
    plan = dict(complete=True, worker='W053', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        before_new_scientific_outputs=True,
        baseline_commit=read(W/'BASELINE.json')['main_commit'],
        live_main_audio_epoch_unchanged=headers,
        hypothesis='AutoGain makeup is a common scalar AFTER wet/dry Mix, while manual Output retains its current wet-path role and 20ms smoothing. Manual/Auto wet dynamics and Mix are otherwise identical.',
        novelty='Prior parallel20d/09 gain-placement variants relocate band gains within the BW6 cascade. W038 and W050 test a common scalar on dry-subtracted wet; W053 instead tests a common scalar on the entire mixed output and its one fixed known-law implementation.',
        equations=dict(manual='yM=clip((1-b)*x+b*gm*wet,-.99,.99), original Manual reference',
            auto='yA=clip(h*((1-b)*x+b*gm*wet),-.99,.99)',
            target='hTarget=existing exact float32 makeup law/table at the actual Auto controls with manual Output replaced by exactly0dB; E.target retains quantizedThreshold, float operations and .005dB amplitude table.',
            smoothing='h=1 at reset; a=1-exp(-1/(rate*.020)); h+=(hTarget-h)*a BEFORE each frame; no queue/staging or added reset',
            forward='predAuto=clip(h[:,None]*ManualReference,-.99,.99); only invertibility/headroom limitation is input Manual clipping, guarded explicitly',
            scalar_free='D=yM_L*yA_R-yM_R*yA_L. Any arbitrary common final scalar cancels; no scalar estimate, audio division, fitted gain/time/phase or regression.',
            scalar_budget='u=2^-24, eM=16*u*abs(yM),eA=16*u*abs(yA). B=abs(mL)*eA_R+abs(aR)*eM_L+eM_L*eA_R+abs(mR)*eA_L+abs(aL)*eM_R+eM_R*eA_L+32*2^-53*(abs(mL*aR)+abs(mR*aL)+1e-30).'),
        tests=dict(engineering='Independent toy wet/dry mix with known h must satisfy <=1e-7 sample forward error and zero scalar-budget excess. Fixed channel-asymmetric active perturbation must fail scalar necessity at both rates. Decimal80 verifies target smoother selected sample indices. Same source and generated input raw hashes required.',
            cached_reference='All four existing W038 pairs (Hard/Soft48/96k), all original9windows x stereo/MID/SIDE, plus fixed final0.5sec-prefix diagnostic. Entire full waves and all clipped samples retained; no new captures.',
            headroom='Every full Manual/Auto reference and unclamped fixed forward prediction peak<.9 for clean interpretation.',
            fixed_model_falsification='Engineering/headroom pass and same Knee full stereo RR>1e-3 AND peak>1e-5 at BOTH rates rejects this exact model. Otherwise all108originalrecords RRANDpeak<=1e-4 means not rejected; intermediate residual unresolved.',
            arbitrary_scalar_falsification='Engineering/headroom pass and BOTH rates same Knee active_all RMS(max(abs(D)-B,0))>1e-7 and >=1% frames have excess. Otherwise arbitrary-final-scalar relation unresolved/notrejected.',
            conditional_DSP='Only if all4pairs all108records strict AND necessity relation not rejected: implement exact fixed candidate in lane-only copied8headers/core_stream, common19+fast with unchanged CHARTER gates, then conditional248. If fixed model rejected stop before candidate DSP/scorer.'),
        exact_input='Reuse W038 dyadic generator, assert uint32 exact against original root-owned input f32 bytes.',
        prohibitions=['No output-derived coefficient, level/time/phase fit, mask scoring, resampling, FIFO, copied hostdelay, vendor load, production/Git/device changes or saved generated audio.'],
        limits='Cached pair routing diagnostic is not independent fresh acceptance, a unique vendor architecture identification, a sonic correction or a hardware/CPU/latency/listening certificate.',
        new_reference_calls=0, audio_arrays_saved=0, pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)

def verify():
    p = read(R/'PLAN-FREEZE.json')
    for f, h in p['pins'].items():
        assert sha(f) == h, f
    return p

def smoother(c, p):
    # Exactly the fixed new candidate, not the original combined-gain trajectory.
    q = dict(p, output=0.)
    target = E.target(q)
    a = 1.-math.exp(-1./(c['rate']*.020))
    h = 1.
    values = np.empty(c['frames'], np.float64)
    for n in range(c['frames']):
        h += (target-h)*a
        values[n] = h
    return values, target, a

def scalar_invariant(manual, auto, windows):
    m, a = manual.astype(float), auto.astype(float)
    d = m[:,0]*a[:,1]-m[:,1]*a[:,0]
    em = 16.*2.**-24*np.abs(m)
    ea = 16.*2.**-24*np.abs(a)
    budget = (abs(m[:,0])*ea[:,1]+abs(a[:,1])*em[:,0]+em[:,0]*ea[:,1]
              +abs(m[:,1])*ea[:,0]+abs(a[:,0])*em[:,1]+em[:,1]*ea[:,0]
              +32.*2.**-53*(abs(m[:,0]*a[:,1])+abs(m[:,1]*a[:,0])+1e-30))
    den = np.hypot(m[:,0],m[:,1])*np.hypot(a[:,0],a[:,1])
    sine = np.divide(d, den, out=np.zeros_like(d), where=den>0.)
    records = []
    for label, (start, end) in windows.items():
        x = d[start:end]
        b = budget[start:end]
        excess = np.maximum(abs(x)-b, 0.)
        rms = float(np.sqrt(np.mean(excess*excess)))
        fraction = float(np.mean(excess>0.))
        records.append(dict(label=label,bounds=[start,end],frames=end-start,
            determinant_rms=float(np.sqrt(np.mean(x*x))),determinant_peak=float(np.max(abs(x))),
            max_budget=float(np.max(b)),rms_positive_excess=rms,
            excess_frames=int(np.count_nonzero(excess>0.)),excess_fraction=fraction,
            zero_denominator_frames=int(np.count_nonzero(den[start:end]==0.)),
            normalized_sine_rms=float(np.sqrt(np.mean(sine[start:end]**2))),
            robust_rejection=bool(rms>1e-7 and fraction>=.01)))
    return dict(records=records,all_budget_pass=all(r['excess_frames']==0 for r in records),
                all_finite=bool(np.isfinite(d).all()))

def scores(manual, auto, c, h):
    raw = h[:,None]*manual.astype(float)
    pred = np.clip(raw,-.99,.99).astype(np.float32)
    records = []
    windows = dict(c['windows'])
    windows['prefix_last_half_second'] = [3*c['rate']//2, 2*c['rate']]
    for label,(start,end) in windows.items():
        for quantity in ['stereo','mid','side']:
            def project(y):
                return y[start:end] if quantity=='stereo' else (y[start:end,0].astype(float)+(1 if quantity=='mid' else -1)*y[start:end,1].astype(float))*.5
            records.append(dict(label=label,bounds=[start,end],quantity=quantity,
                                supplemental=label=='prefix_last_half_second',
                                **E.metric(project(pred),project(auto))))
    peaks={k:float(np.max(abs(v))) for k,v in [('manual',manual),('auto',auto),('prediction',pred),('raw_prediction',raw)]}
    return dict(records=records,headroom_pass=all(v<.9 for v in peaks.values()),peaks=peaks,
        all_original_records_strict=all(r['strict'] for r in records if not r['supplemental']),
        counts={str(t):{k:int(np.count_nonzero(abs(v.astype(float))>=t)) for k,v in [('manual',manual),('auto',auto),('prediction',pred)]} for t in [.989999,.99]},
        unexpected_prediction_ceiling={str(t):int(np.count_nonzero((abs(pred.astype(float))>=t)&(abs(auto.astype(float))<.9))) for t in [.989999,.99]},
        scalar_invariant=scalar_invariant(manual,auto,windows)), pred

def engineering():
    verify()
    import decimal
    decimal.getcontext().prec=80
    D = decimal.Decimal
    by={c['name']:c for c in read(O/'capture-plan.json')['cases']}
    rows=[]
    for pair in read(P/'CAPTURE-PROPOSAL.json')['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']]
        x=E.generate(cm); p=cm['actual_exposed_core_controls'][0]
        h,target,alpha=smoother(ca,ca['actual_exposed_core_controls'][0])
        gm,b=E.states(cm,cm['actual_exposed_core_controls'])
        # A fixed causal toy sidechain with deterministic per-channel shape.
        t=np.arange(len(x),dtype=float)/cm['rate']
        wet=x.astype(float)*(0.25+0.04*np.sin(2*math.pi*3*t))[:,None]
        manual_raw=(1-b[:,None])*x+b[:,None]*gm[:,None]*wet
        manual=manual_raw.astype(np.float32)
        auto=(h[:,None]*manual_raw).astype(np.float32)
        scored,pred=scores(manual,auto,cm,h)
        maxerr=float(np.max(abs(pred.astype(float)-auto.astype(float))))
        altered=auto.copy();altered[2*cm['rate']:,0]*=np.float32(1.25)
        negative=scalar_invariant(manual,altered,cm['windows'])
        neg=next(r for r in negative['records'] if r['label']=='active_all')
        q=D(1)-D.from_float(alpha);ht=D.from_float(target)
        checks=[]
        for n in [1,37,128,cm['rate'],2*cm['rate'],cm['frames']]:
            exact=ht+(D(1)-ht)*q**n
            err=abs(D.from_float(float(h[n-1]))-exact)
            # Standard affine recurrence bound, not a measured tolerance.
            bound=D(8)*D(2)**-53*max(D(1),abs(ht))/D.from_float(alpha)
            checks.append(dict(frame=n,error=float(err),roundoff_bound=float(bound),pass_bound=err<=bound))
        row=dict(pair=pair['name'],sample_forward_max_error=maxerr,
            invariant_all_budget_pass=scored['scalar_invariant']['all_budget_pass'],
            negative_active=neg,decimal_smoother_checks=checks,
            all_pass=maxerr<=1e-7 and scored['scalar_invariant']['all_budget_pass'] and neg['robust_rejection'] and all(c['pass_bound'] for c in checks))
        rows.append(row)
        assert row['all_pass'],row
        del x,wet,manual_raw,manual,auto,pred,altered,h,gm,b
    dump(R/'ENGINEERING.json',dict(complete=True,all_pass=True,rows=rows,new_reference_calls=0,audio_arrays_saved=0))
    print('ENGINEERING PASS',len(rows),flush=True)

def run():
    plan=verify()
    assert read(R/'ENGINEERING.json')['all_pass']
    by={c['name']:c for c in read(O/'capture-plan.json')['cases']}
    hosts={h['name']:h for h in read(O/'HOST-REPORT.json')['cases']}
    rows={}
    for pair in read(P/'CAPTURE-PROPOSAL.json')['pairs']:
        cm,ca=by[pair['manual']],by[pair['auto']]
        x=E.generate(cm)
        original=np.fromfile(cm['input_f32'],np.float32).reshape(-1,2)
        assert np.array_equal(x.view(np.uint32),original.view(np.uint32))
        ys=[np.fromfile(O/hosts[c['name']]['output'],np.float32).reshape(-1,2) for c in [cm,ca]]
        for y in ys:
            assert y.shape==x.shape and np.isfinite(y).all()
        assert {k:v for k,v in cm['actual_exposed_core_controls'][0].items() if k!='auto_gain'}=={k:v for k,v in ca['actual_exposed_core_controls'][0].items() if k!='auto_gain'}
        h,target,alpha=smoother(ca,ca['actual_exposed_core_controls'][0])
        scored,pred=scores(*ys,cm,h)
        rows[pair['name']]=dict(scored,controls=dict(manual=cm['actual_exposed_core_controls'][0],auto=ca['actual_exposed_core_controls'][0]),
            rate=cm['rate'],makeup_only_target=target,smoothing_alpha=alpha,
            input_raw_sha256=hashlib.sha256(x.tobytes()).hexdigest(),
            reference_raw_sha256=[hashlib.sha256(y.tobytes()).hexdigest() for y in ys],
            prediction_raw_sha256=hashlib.sha256(pred.tobytes()).hexdigest(),all_audio_discarded=True)
        del x,original,ys,h,pred
    guards=all(r['headroom_pass'] for r in rows.values())
    forward_rejected=[]; scalar_rejected=[]
    for knee in ['hard','soft']:
        group=[rows[f'{knee}-r{rate:06d}'] for rate in [48000,96000]]
        full=[next(r for r in x['records'] if r['label']=='full' and r['quantity']=='stereo') for x in group]
        inv=[next(r for r in x['scalar_invariant']['records'] if r['label']=='active_all') for x in group]
        if guards and all(r['relative_rms']>1e-3 and r['peak_error']>1e-5 for r in full):forward_rejected.append(knee)
        if guards and all(r['robust_rejection'] for r in inv):scalar_rejected.append(knee)
    original_records=[r for x in rows.values() for r in x['records'] if not r['supplemental']]
    status=('INCONCLUSIVE_HEADROOM_FAILURE' if not guards else 'REJECT_FIXED_AUTOGAIN_POSTBLEND' if forward_rejected else
            'NOT_REJECTED_FIXED_PANEL' if all(r['strict'] for r in original_records) else 'UNRESOLVED_INTERMEDIATE_RESIDUAL')
    result=dict(complete=True,worker='W053',experiment_count=1,verdict=status,
        development_eligible=False,true_acceptance=False,
        plan_sha256=sha(R/'PLAN-FREEZE.json'),engineering_pass=True,headroom_guards_pass=guards,
        two_rate_fixed_model_rejections=forward_rejected,two_rate_arbitrary_final_scalar_rejections=scalar_rejected,
        coverage=dict(pairs=4,reference_streams_read=8,original_records=len(original_records),
                      supplemental_records=sum(r['supplemental'] for x in rows.values() for r in x['records']),
                      invariant_records=sum(len(x['scalar_invariant']['records']) for x in rows.values())),
        strict_original_records=sum(r['strict'] for r in original_records),pairs=rows,
        conditional_DSP_run=False,conditional_DSP_skipped_reason='Exact fixed routing forward hypothesis rejected; no source candidate/scorer/248 run justified.' if forward_rejected else 'Root review required before any DSP implementation.',
        candidate_patch=False,original_W038_and_W050_results_unchanged=True,
        no_gain_time_phase_fitting=True,no_latency_added=True,
        API_or_onset_latency_measured_this_diagnostic=False,
        new_reference_calls=0,audio_arrays_saved=0,production_Git_or_device_changes=0,
        limits='Common-postblend routing diagnostic on seen8references only. No broad sonic/native/ARM/UI/MPC/CPU/listening acceptance; does not uniquely identify a vendor architecture.')
    verify()
    dump(R/'RESULT.json',result)
    print(status,'fixed',forward_rejected,'arbitraryscalar',scalar_rejected,'strict',sum(r['strict'] for r in original_records),'/',len(original_records),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['freeze','engineering','run']);a=p.parse_args()
    globals()[a.action]()
