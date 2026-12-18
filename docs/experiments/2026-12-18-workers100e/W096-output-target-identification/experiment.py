"""W096: fixed, bounded target-identity diagnostics; no plugin loads or audio writes."""
from pathlib import Path
import argparse, ast, datetime, hashlib, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
CLASSES = {'double_arithmetic_envelope': 8*2.**-53,
           'binary32_arithmetic_envelope': 8*2.**-24}

def dump(p, obj):
    with Path(p).open('x') as f:
        f.write(json.dumps(obj, indent=2, allow_nan=False)+'\n')

def qdb(p, mode):
    p = np.float32(min(24., max(-30., float(np.float32(p)))))
    if mode == 'physical_halfup':
        return np.float32(.1*min(240, max(-300, math.floor(float(np.float32(p*np.float32(10)))+.5))))
    if mode == 'old_away':
        return np.float32(math.copysign(math.floor(abs(float(p))*10+.5)*.1, float(p)))
    assert mode == 'continuous'
    return p

def amplitude(p):
    p = float(np.float32(p))
    if p == 0.: return 1.
    x = (min(60., max(-120., p))+120.)*200.
    k = math.floor(x)
    a, b = [float(np.float32(math.pow(10., (-120.+.005*j)/20.))) for j in (k,k+1)]
    return float(np.float32(a+(x-k)*(b-a)))

def rounding_radius(z):
    """Exact binary64 radius of the nearest-binary32 rounding cell."""
    v = np.asarray(z, np.float32)
    lo = np.nextafter(v, np.float32(-np.inf)).astype(np.float64)
    hi = np.nextafter(v, np.float32(np.inf)).astype(np.float64)
    return .5*np.maximum(v.astype(np.float64)-lo, hi-v.astype(np.float64))

def interval(z, s, e, rate, kappa):
    """No regression/fitting: one exact algebraic identity and forward bounds.

    h[n]=(1-alpha)*h[n-1]+alpha*T+delta[n]
    |delta[n]| <= kappa*(|h[n-1]|+|T|).
    z is the observed binary32 gain (dyadic input/output scaling is exact).
    """
    assert 0 < s < e <= len(z)
    alpha = 1.-math.exp(-1./(.020*rate))
    a, count = 1.-alpha, e-s
    v = z[s-1:e].astype(np.float64)
    eps = rounding_radius(z[s-1:e])
    assert np.isfinite(v).all() and np.all(v > 0)
    middle = math.fsum(float(x) for x in v[1:-1])
    numerator = math.fsum([alpha*middle, float(v[-1]), -a*float(v[0])])
    estimate = numerator/(alpha*count)
    quant = (alpha*math.fsum(float(x) for x in eps[1:-1]) +
             float(eps[-1])+a*float(eps[0]))/(alpha*count)
    # Conservative conditioning-aware binary64 reduction/quotient allowance.
    arithmetic = 64*2.**-53*(abs(alpha*middle)+abs(float(v[-1]))+
                              abs(a*float(v[0])))/(alpha*count)
    prev_mean_bound = math.fsum(float(abs(x)+y) for x,y in zip(v[:-1],eps[:-1]))/count
    beta = kappa/alpha
    assert beta < 1.
    p = beta*prev_mean_bound+quant+arithmetic
    low = max(0., (estimate-p)/(1.+beta))
    high = (estimate+p)/(1.-beta)
    assert low > 0 and high >= low
    return dict(estimate=estimate,lower=low,upper=high,alpha=alpha,kappa=kappa,
                beta=beta,quantization_allowance=quant,
                reduction_allowance=arithmetic,previous_gain_mean_bound=prev_mean_bound,
                db_width=20.*math.log10(high/low),
                db_lower=20.*math.log10(low),db_upper=20.*math.log10(high))

def cases():
    return read(W/'W059-output-quantization/HOLDOUT-PROPOSAL.json')['cases']

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    ast.parse(Path(__file__).read_text())
    json.dumps(dict(zero=0.,none=None),allow_nan=False)
    manifest = read(W/'oracle09-output-quantization-holdout/ACQUISITION-RESULT.json')
    paths = [Path(__file__).resolve(), W/'CHARTER.md',W/'DISPATCH-NOTES.md',
             W/'W059-output-quantization/HOLDOUT-PROPOSAL.json',
             W/'W062-output-quantization-holdout/REPORT.md',
             W/'W062-output-quantization-holdout/RESULT.json',
             W/'W094-physical-output-halfup/PLAN-FREEZE.json',
             W/'W094-physical-output-halfup/candidate.patch',
             W/'oracle09-output-quantization-holdout/ACQUISITION-RESULT.json',
             SOURCE/'include/focus/dynamics.hpp']
    for c in manifest['cases']:
        folder=Path(c['reference_raw']).parent
        paths += [Path(c['reference_raw']),folder/(c['name']+'-HOST-REPORT.json'),folder/(c['name']+'-CAPTURE-PLAN.json')]
    paths.append(R/'SETUP-CORRECTION.json')
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W096',experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        scientific_reference_arrays_read_before_freeze=False,
        question='Do fixed bounded20ms recurrence identities identify W094 target bins despite retained strong waveform failures?',
        identity='T_hat=[alpha*sum(z[s:e-1])+z[e-1]-(1-alpha)*z[s-1]]/(alpha*N), alpha=1-exp(-1/(rate*.020)); terminal original50ms windows only. No fitting or corrected audio.',
        observation='z[n]=128*knownAlternatingSign[n]*leftReference[n], dyadic exact; require rightReference=-leftReference bitexact and allfinite/positive/headroom/API/readback/source pins.',
        error_class='h[n]=(1-alpha)*h[n-1]+alpha*T+delta[n], |delta[n]|<=kappa*(|h[n-1]|+|T|). kappa8u64 diagnostic and8u32 primary. This assumed envelope class is NOT a statement of vendor operation count or identified precision.',
        bound='eps[n]=half max adjacent binary32 ULP. O=(alpha*sum(eps[s:e-1])+eps[e-1]+(1-alpha)*eps[s-1])/(alpha*N) plus64u64 conditioning allowance. B=kappa/alpha; P=B*mean(abs(zprev)+epsprev)+O. PositiveT interval [(T_hat-P)/(1+B),(T_hat+P)/(1-B)].',
        primary='All46 physical-halfup targets lie within primary8u32 intervals; every interval excludes both neighboring0.1dB table targets. Each rate excludes at least one continuous and one old-away target. All metadata/engineering guards mandatory. No old gate changed.',
        negative_controls=['old_away','continuous','adjacent lower0.1dB','adjacent upper0.1dB'],
        engineering='Independently simulated double, binary32 delta-update, binary32 weighted-sum recurrences across fixed legal grid/extreme transitions at48/96k; actual perstep local residual bound and target containment; artificial1.02gain target rejected by reference-independent mock.',
        case_order=[c['name'] for c in cases()], windows='Original level_XX_settled: last50ms of each250ms segment, no additional mask or selected samples.',
        coverage='Two cached streams/46 prescribed windows; full historical W062 and W094 waveform outcomes retained, no new waveform acceptance.',
        no_sweep=True, vendor_loads=0, candidate_audio_saved=0,source_changes=0,
        limits=['Bounded identification diagnostic only; no waveform correction or production acceptance.',
                'Known alpha/neutral pureSIDE Manual threshold0 only; no AG/makeup placement/active/Mix/limiter inference.',
                'Neither compatibility nor8u32 bound uniquely identifies vendor arithmetic.',
                'No new latency,alignment,per-casefittedgain/time/phase or audioFIFO.'],
        pins={str(p):sha(p) for p in sorted(set(paths))}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)

def verify():
    p=read(R/'PLAN-FREEZE.json')
    for f,d in p['pins'].items():assert sha(f)==d,f
    return p

def engineering():
    verify()
    rows=[]
    # Deterministic transitions exercise large ratios and every signed target.
    targets=[amplitude(qdb(p,'physical_halfup')) for p in (-30.,24.,-3.75,.25,-1.25,.75,8.25,0.)]
    for rate in (48000,96000):
        alpha=1.-math.exp(-1./(.020*rate)); count=rate//4
        for mode in ('double','binary32_delta','binary32_weighted'):
            state=1.; previous=1.; chunks=[]; residual_max=0.; bound_ratio_max=0.
            for target in targets:
                z=np.empty(count,np.float32)
                for n in range(count):
                    previous=state
                    if mode=='double':state=state+alpha*(target-state)
                    elif mode=='binary32_delta':
                        f=np.float32
                        state=float(f(f(state)+f(f(alpha)*f(f(target)-f(state)))))
                    else:
                        f=np.float32
                        state=float(f(f(f(1.-alpha)*f(state))+f(f(alpha)*f(target))))
                    residual=abs(state-((1.-alpha)*previous+alpha*target))
                    budget=CLASSES['binary32_arithmetic_envelope']*(abs(previous)+abs(target))
                    assert residual <= budget
                    residual_max=max(residual_max,residual);bound_ratio_max=max(bound_ratio_max,residual/budget)
                    z[n]=np.float32(state)
                chunks.append(z)
            z=np.concatenate(chunks)
            records=[]
            for i,target in enumerate(targets):
                s=i*count+rate//5;e=(i+1)*count
                iv=interval(z,s,e,rate,CLASSES['binary32_arithmetic_envelope'])
                contains=iv['lower']<=target<=iv['upper'];assert contains
                assert not (iv['lower']<=target*1.02<=iv['upper'])
                records.append(dict(segment=i,target=target,contains=True,wrong_target_rejected=True,interval=iv))
            rows.append(dict(rate=rate,mode=mode,frames=len(z),max_local_residual=residual_max,
                             max_local_bound_utilization=bound_ratio_max,records=records))
            del z,chunks
    verify()
    dump(R/'ENGINEERING.json',dict(complete=True,all_pass=True,simulated_streams=len(rows),
         simulated_frames=sum(r['frames'] for r in rows),records=rows,audio_saved=0,vendor_loads=0))
    print('ENGINEERING_PASS',flush=True)

def analyze():
    verify();assert read(R/'ENGINEERING.json')['all_pass']
    acquisition=read(W/'oracle09-output-quantization-holdout/ACQUISITION-RESULT.json')
    for k in ['complete','root_serialized_capture','cached_validation_uint32_exact',
              'all_control_readbacks_exact','all_API_latencies_zero','once_only_no_retry']:
        assert acquisition[k] is True
    result=[]
    for c,rec in zip(cases(),acquisition['cases']):
        assert c['name']==rec['name']; assert sha(rec['reference_raw'])==rec['reference_raw_sha256']
        assert c['actual_exposed_core_controls']==rec['actual_process_controls']
        raw=np.fromfile(rec['reference_raw'],np.float32).reshape(-1,2)
        assert raw.shape==(c['frames'],2) and np.isfinite(raw).all()
        assert np.array_equal(raw[:,1].view(np.uint32),(-raw[:,0]).view(np.uint32))
        assert float(np.max(abs(raw)))<.9
        z=raw[:,0].copy();z[1::2]*=np.float32(-1);z*=np.float32(128)
        assert np.all(z>0) and np.isfinite(z).all()
        records=[]
        for i,p in enumerate(c['actual_exposed_core_controls']):
            assert p['threshold']==0 and p['auto_gain']=='Manual ' and p['mix']==100 and not p['bypass']
            s,e=c['windows'][f'level_{i:02d}_settled'];iv={name:interval(z,s,e,c['rate'],k) for name,k in CLASSES.items()}
            dbs={name:float(qdb(p['output'],name)) for name in ('physical_halfup','old_away','continuous')}
            targets={name:amplitude(db) for name,db in dbs.items()}
            primary=iv['binary32_arithmetic_envelope']
            compatible={cls:{name:(row['lower']<=target<=row['upper']) for name,target in targets.items()} for cls,row in iv.items()}
            adjacent={direction:amplitude(np.float32(dbs['physical_halfup']+step)) for direction,step in [('lower',-.1),('upper',.1)]}
            excludes={direction:not (primary['lower']<=target<=primary['upper']) for direction,target in adjacent.items()}
            records.append(dict(segment=i,nominal_output=c['controls'][i]['output'],actual_output=p['output'],
                bounds=[s,e],output_dbs=dbs,targets=targets,intervals=iv,compatible=compatible,
                adjacent_targets=adjacent,adjacent_excluded=excludes,
                primary_pass=compatible['binary32_arithmetic_envelope']['physical_halfup'] and all(excludes.values())))
        result.append(dict(name=c['name'],rate=c['rate'],frames=c['frames'],all_metadata_guards_pass=True,
            reference_onset=int(np.flatnonzero(np.any(raw!=0,axis=1))[0]),
            target_records=records,all_primary_pass=all(x['primary_pass'] for x in records),
            excluded_negatives={name:sum(not x['compatible']['binary32_arithmetic_envelope'][name] for x in records) for name in ('old_away','continuous')}))
        del raw,z
    success=all(x['all_primary_pass'] and all(n>0 for n in x['excluded_negatives'].values()) for x in result)
    verify()
    dump(R/'RESULT.json',dict(complete=True,worker='W096',experiment_count=1,
        plan_sha256=sha(R/'PLAN-FREEZE.json'),verdict='BOUNDED_TARGET_IDENTIFICATION_SUPPORTED' if success else 'REJECT_BOUNDED_TARGET_IDENTIFICATION',
        diagnostic_primary_pass=success,cases=result,
        summary=dict(target_records=sum(len(x['target_records']) for x in result),
            primary_compatible=sum(y['compatible']['binary32_arithmetic_envelope']['physical_halfup'] for x in result for y in x['target_records']),
            exact_double_compatible=sum(y['compatible']['double_arithmetic_envelope']['physical_halfup'] for x in result for y in x['target_records']),
            adjacent_exclusion_pass=sum(all(y['adjacent_excluded'].values()) for x in result for y in x['target_records']),
            max_primary_interval_db_width=max(y['intervals']['binary32_arithmetic_envelope']['db_width'] for x in result for y in x['target_records'])),
        original_W062_W094_waveform_gates_unchanged=True, fresh_acceptance=False,
        production_acceptance=False,unique_vendor_algorithm_identified=False,
        gained_latency_or_delay=0,vendor_loads=0,saved_audio=0,source_or_device_edits=0,
        limits=read(R/'PLAN-FREEZE.json')['limits']))
    print('TARGET_IDENTIFICATION_SUPPORTED' if success else 'TARGET_IDENTIFICATION_REJECTED',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['freeze','engineering','analyze']);a=p.parse_args();globals()[a.action]()
