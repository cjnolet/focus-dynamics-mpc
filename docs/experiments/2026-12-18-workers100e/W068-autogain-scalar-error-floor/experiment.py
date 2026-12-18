"""W068: scalar-free stereo distance floors, not an inferred/corrected processor."""
from pathlib import Path
import argparse, ast, datetime, hashlib, importlib.util, json, math, shutil, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def builtin(q):
    if isinstance(q, dict): return {str(k): builtin(v) for k, v in q.items()}
    if isinstance(q, (list, tuple)): return [builtin(v) for v in q]
    if isinstance(q, np.generic): return q.item()
    return q

def dump(p, q):
    with Path(p).open('x') as f:
        f.write(json.dumps(builtin(q), indent=2, allow_nan=False)+'\n')

def module(p, name):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m

E = module(W/'W038-autogain-scalar-mechanism/experiment.py', '_w068_generator')
T = module(W/'W060-mix-linearity/experiment.py', '_w068_mix_metadata')

def metadata():
    mixes = T.metadata()
    plan = read(T.OLD/'reference/capture-plan.json')
    host = read(T.OLD/'reference/HOST-REPORT.json')
    manifest = read(W/'W038-autogain-scalar-mechanism/REFERENCE-RESULT-MANIFEST.json')
    out = []
    for mix in mixes:
        cm = next(c for c in plan['cases'] if c['name'] == mix['mix63_case']['name'].replace('-auto-', '-manual-'))
        ca = mix['mix63_case']
        hm, nm, pm = T.check_case(cm, host)
        ha, na, pa = T.check_case(ca, host)
        for key in ['rate', 'frames', 'bounds', 'windows', 'input_formula_key', 'input_sha256', 'input_f32_sha256']:
            assert cm[key] == ca[key], key
        for left, right in [(cm['controls'][0], ca['controls'][0]), (pm, pa), (nm, na)]:
            assert {k:v for k,v in left.items() if k != 'auto_gain'} == {k:v for k,v in right.items() if k != 'auto_gain'}
        assert pm['auto_gain'] == 'Manual ' and pa['auto_gain'] == 'Auto '
        rm = next(c for c in manifest['cases'] if c['name'] == cm['name'])
        ra = next(c for c in manifest['cases'] if c['name'] == ca['name'])
        assert rm['actual_process_controls'] == [pm] and ra['actual_process_controls'] == [pa]
        assert str(T.OLD/'reference'/hm['output']) == rm['reference']
        assert str(T.OLD/'reference'/ha['output']) == ra['reference'] == mix['reference63']
        out.append(dict(name=mix['name'], knee=mix['knee'], rate=mix['rate'],
            manual_case=cm, auto_case=ca, fullwet_case=mix['mix100_case'],
            manual_reference=rm['reference'], manual_reference_sha256=rm['reference_sha256'],
            auto_reference=ra['reference'], auto_reference_sha256=ra['reference_sha256'],
            fullwet_reference=mix['reference100'], fullwet_reference_sha256=mix['reference100_sha256'],
            metadata_exact=True, same_source_and_all_nonexperiment_controls=True,
            capture_API_latencies=[0,0,0], mix_metadata=mix))
    return out

def verify():
    p = read(R/'PLAN-FREEZE.json')
    assert shutil.disk_usage(R).free >= 4*1024**3
    for f,h in p['pins'].items(): assert sha(f) == h, f
    return p

def freeze():
    assert shutil.disk_usage(R).free >= 4*1024**3
    for p in R.glob('*.py'): ast.parse(p.read_text())
    json.dumps(builtin(dict(n=np.int64(1), f=np.float64(.1), b=np.bool_(True), undef=None)), allow_nan=False)
    pairs = metadata()
    preflight=dict(complete=True, pairs=pairs, output_samples_scored=0,
        exact_source_controls_windows_readbacks=True, before_output_audio_hashing=True)
    if (R/'METADATA-PREFLIGHT.json').exists():
        assert read(R/'METADATA-PREFLIGHT.json') == preflight
    else: dump(R/'METADATA-PREFLIGHT.json', preflight)
    paths = list(R.glob('*.py'))+[R/'METADATA-PREFLIGHT.json', W/'CHARTER.md',
        W/'BASELINE.json', W/'libcurrent-main.dylib', HOST,
        M/'parallel20d/independent-denormal-review/scoped_core.py',
        M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        M/'parallel20d/06-headroom-gain-oracle/common.py',
        T.OLD/'reference/capture-plan.json', T.OLD/'reference/HOST-REPORT.json',
        T.OLD/'ROOT-ATTESTATION.json', T.OLD/'ACQUISITION-RESULT.json',
        T.NEW/'ACQUISITION-RESULT.json', T.NEW/'ROOT-ORACLE-FREEZE.json']
    for lane, files in {
        'W038-autogain-scalar-mechanism':['experiment.py','REFERENCE-RESULT.json','REFERENCE-RESULT-MANIFEST.json'],
        'W050-autogain-neutral-discriminator':['experiment.py','REPORT.md','REFERENCE-DISCRIMINATOR.json','BLEND-TEST-v2.json','AUDIT.json'],
        'W053-autogain-postblend':['REPORT.md','RESULT.json'],
        'W060-mix-linearity':['experiment.py','PLAN-FREEZE.json','METADATA-PREFLIGHT.json','REPORT.md','RESULT.json','AUDIT.json'],
    }.items(): paths += [W/lane/f for f in files]
    for pair in pairs:
        for key in ['manual_reference','auto_reference','fullwet_reference']:
            assert sha(pair[key]) == pair[key+'_sha256']
            paths.append(Path(pair[key]))
        for case in [pair['manual_case'], pair['auto_case']]:
            assert sha(case['input_f32']) == case['input_f32_sha256']
            paths.append(Path(case['input_f32']))
        # The fullwet host used an owned per-case temporary input, now cleaned.
        # Its generated raw hash and exact source equality are checked in metadata().
        assert pair['fullwet_case']['input_f32_sha256'] == pair['auto_case']['input_f32_sha256']
        paths += [Path(pair['mix_metadata'][k]) for k in ['capture_plan100','host_report100']]
    if (R/'SETUP-CORRECTION.json').exists(): paths.append(R/'SETUP-CORRECTION.json')
    base = read(W/'BASELINE.json')
    pins = {str(p.resolve()):sha(p) for p in paths}
    for p,h in base['source_pins'].items(): assert sha(p) == h; pins[p] = h
    assert sha(W/'libcurrent-main.dylib') == base['library_sha256']
    dump(R/'PLAN-FREEZE.json', dict(complete=True, worker='W068', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), before_scientific_outputs=True,
        question='Does exact common-scalar rejection imply a large irreducible waveform error, or does a dominant scalar correction remain geometrically possible?',
        novelty='W050/W053 reject determinants in V^2; W060 scores a fixed Mix relation in V. This distinct diagnostic converts scalar-free determinants to an exact Euclidean distance in V and energy fractions, without estimating or rendering any scalar. Not W044 steady spectral radial geometry.',
        equations=dict(units='V is normalized digital sample amplitude, full scale1; not measured analog volts. det has V^2, hypot has V, distance has V; RR dimensionless.',
            AutoGain='b=known20ms unity-reset before-audio Mix63 state; d=(1-b)x; u=yManual-d; v=yAuto-d. Distance min_{a in real} ||v-a*u||_2=abs(det(u,v))/hypot(uL,uR) when ||u||>0.',
            Mix='Same b,d; u=yAutoMix100 (its dry term is0); v=yAutoMix63-d. Span(b*u)=span(u) since b>0; fixed law is d+b*u. No AG/Output law enters the Mix floor.',
            whole_output='For each panel separately use u=entire source output, v=entire target output; same distance formula, removes the common-dry constraint. Different model class, not necessarily ordered versus common-dry floor.',
            zero='If hypot(u)==0 EXACTLY, span(u)={0}, distance=hypot(v). If u!=0,v==0 distance0. No audio epsilon, frame mask or sample drop. All exact-zero/nonfinite/underflow/nearzero counts retained.',
            aggregation='For N stereo frames channel-RMS floor=sqrt(sum(distance^2)/(2N)); output-relative RR floor=sqrt(sum(distance^2))/max(||entire target||_F,1e-20); undefined/zero/floored flags explicit. This is not per-channel corrected audio.',
            peak='max(distance)/sqrt(2) is a LOWER BOUND on any corrected worst-channel absolute peak error, not a rendered peak or exact attainable l-infinity minimum.',
            fractions='sum(distance^2)/sum(fixed_knownlaw_full_stereo_error^2), plus ratio to whole-output-scalar floor energy. Zero denominator yields null+undefined flag. Original all27 fixed-law waveform scores perpair unchanged.',
            optimistic_class='Arbitrary independent real scalar each frame permits negative/unbounded/discontinuous/noncausal scalars. Never compute scalar, projection/corrected waveform, gain curve, fit, delay/phase/alignment or candidate.'),
        numerical_budget=dict(common='em=16*u32*(abs(source)+abs(dry_source)); ea=16*u32*(abs(target)+abs(dry_target)); determinant product perturbations |uL|eaR+|vR|emL+emL*eaR plus swapped channels; add32*u64*(abs(uL*vR)+abs(uR*vL)+1e-30).',
            blend='Use reimplemented W060/W050 conservative binary32 state bound db, not data-fitted tolerance. AutoGain correlated shared dry error adds db*abs(det(x,v-u))+db*(abs(xL)*(eaR+emR)+abs(xR)*(eaL+emL)); db^2 term cancels exactly. Norm upper=||u||+||em+db*abs(x)||.',
            mix='Use source em=16*u32*(abs(y100)+abs(x)) conservatively; ea=16*u32*(abs(y63)+abs(dry)). Only v dry changes, add db*(abs(det(u,x))+emL*abs(xR)+emR*abs(xL)); norm upper=||u||+||em||.',
            floor='Conservative true-distance lower bound=max(abs(D)-detBudget,0)/(norm(u)+normError). If normupper0, source uncertainty0, use max(norm(v)-norm(ea),0). Keep raw geometric floor separately; budgeted floor need not be the exact infimum over the uncertainty set.',
            raw_compute='Additional computational-only floor subtracts32*u64 product budget and uses norm*(1+16*u64)+tiny. Nonzero u norm must not underflow; fail if nonfinite or a nonzero vector yields0 norm.',
            interpretation='Observed float32 outputs are exact cached data. Budgeted lower bound allows independent terminal float32 arithmetic and a much looser binary32 blend state. Original W050 rejection/budget/results retained unchanged; added cross-terms make this derivation explicit.'),
        coverage=dict(order=[p['name'] for p in pairs], panels=['W038-AutoGain','W060-Mix'],
            windows='All9 original windows, including full4seconds; no mask. 4pairs/panel; both48/96k andHard/Soft;72 geometry window records, each with common-dry and whole-output floors;216 untouched fixed waveform records.',
            original_W038='Use exact E.forward/pair_score at actual exposed controls; original inconclusive startup guard unchanged.',
            original_W060='Use exact prior T.score; fixed dry+b*y100 model, original rejection unchanged.'),
        engineering='8 unique W038 core streams plus4 fullwet streams, casewise raw128 fresh scoped-denormal core/API0, all geometry budgeted floors0. Arbitrary scalar nonlinear positive synthetic; fixed active-only opposite-channel one-pole spectral negative at bothrates. Analytic zero/parallel/orthogonal/very-small vectors and Decimal-selected-frame audit; no candidate builds.',
        audit='Independent stdlib script, no runner/NumPy/DSP imports; closed-form known blend and scalar generation from original dyadic formula. Recompute raw floors using unit perpendicular dot product and math.fsum for full/prefix/active windows, bothpanels/allpairs; Decimal80 digits for prospectively first/quarter/mid/last frames of those windows, numerical tolerance1e-11V/RR and1e-9fraction. No parameter fitting.',
        interpretation=dict(energy='Report continuous floor energy fraction. >=.5 rules out removing a majority of that fixed-law error energy by the unrestricted scalar class. <=.1 leaves >=90percent energy reduction geometrically possible, not physically established. Intermediate fractions reported without forcing a binary outcome. Do not select a model or tolerance from outputs.',
            audible='No objective floor threshold proves audibility, inaudibility, listening identity or perceptual similarity. Strongly constrain practical priority by floor magnitude and remaining energy, not exact nonzero verdict alone.',
            relevance='These floors compare matched cached vendor references and frozen algebraic predictors, not direct currentFOCUS-vendor error; no candidate acceptance or gain-law identification.'),
        permits=dict(reference_calls=0, audio_files=0, DSP_patches=0, production_edits=0, git=0, devices=0, subagents=0, maximum_jobs=2, free_guard_GiB=4), pins=pins))
    print('W068_FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)

def ratio(a,b):
    return dict(value=float(a/b) if b>0 else None, defined=bool(b>0), zero_denominator=bool(b==0))

def geometry(source, target, x, c, kind):
    sm, ta, xx = [np.asarray(q,dtype=float) for q in [source,target,x]]
    assert sm.shape == ta.shape == xx.shape == (c['frames'],2)
    assert all(np.isfinite(q).all() for q in [sm,ta,xx])
    _,b = E.states(c,c['actual_exposed_core_controls'])
    dry = (1-b[:,None])*xx
    db = T.blend_budget(c['rate'], float(np.float32(c['actual_exposed_core_controls'][0]['mix']))*.01, len(x))
    u32,u64 = 2.**-24,2.**-53
    if kind == 'whole':
        u,v = sm,ta
        em,ea = 16*u32*abs(sm),16*u32*abs(ta)
        norm_extra = np.hypot(em[:,0],em[:,1])
        blend_term = np.zeros(len(x))
    else:
        u,v = (sm-dry if kind=='autogain' else sm),ta-dry
        em = 16*u32*(abs(sm)+(abs(dry) if kind=='autogain' else abs(xx)))
        ea = 16*u32*(abs(ta)+abs(dry))
        if kind == 'autogain':
            dv = v-u
            deriv = xx[:,0]*dv[:,1]-xx[:,1]*dv[:,0]
            cross = abs(xx[:,0])*(ea[:,1]+em[:,1])+abs(xx[:,1])*(ea[:,0]+em[:,0])
            ee = em+db[:,None]*abs(xx)
            norm_extra = np.hypot(ee[:,0],ee[:,1])
        else:
            assert kind == 'mix'
            deriv = u[:,0]*xx[:,1]-u[:,1]*xx[:,0]
            cross = em[:,0]*abs(xx[:,1])+em[:,1]*abs(xx[:,0])
            norm_extra = np.hypot(em[:,0],em[:,1])
        blend_term = db*(abs(deriv)+cross)
    prod0,prod1=u[:,0]*v[:,1],u[:,1]*v[:,0]
    D = prod0-prod1
    underflow=((prod0==0)&(u[:,0]!=0)&(v[:,1]!=0))|((prod1==0)&(u[:,1]!=0)&(v[:,0]!=0))
    n = np.hypot(u[:,0],u[:,1]); nv = np.hypot(v[:,0],v[:,1])
    assert not np.any((n==0)&np.any(u!=0,axis=1))
    arithmetic = (abs(u[:,0])*ea[:,1]+abs(v[:,1])*em[:,0]+em[:,0]*ea[:,1]
        +abs(u[:,1])*ea[:,0]+abs(v[:,0])*em[:,1]+em[:,1]*ea[:,0])
    compute = 32*u64*(abs(u[:,0]*v[:,1])+abs(u[:,1]*v[:,0])+1e-30)
    budget = arithmetic+blend_term+compute
    raw = np.divide(abs(D),n,out=nv.copy(),where=n>0)
    compute_floor = np.divide(np.maximum(abs(D)-compute,0),n*(1+16*u64)+1e-300,
        out=nv.copy(),where=n>0)
    upper = n+norm_extra
    budgeted = np.divide(np.maximum(abs(D)-budget,0),upper,
        out=np.maximum(nv-np.hypot(ea[:,0],ea[:,1]),0),where=upper>0)
    assert all(np.isfinite(q).all() for q in [D,raw,compute_floor,budgeted,budget])
    assert np.all(budgeted <= raw+1e-12)
    return dict(raw=raw, compute=compute_floor, budgeted=budgeted, determinant=D,
        determinant_budget=budget, source_norm=n, target_wet_norm=nv,
        source_exact_zero=n==0,target_exact_zero=nv==0,
        both_exact_zero=(n==0)&(nv==0),source_very_small=(n>0)&(n<1e-12),
        determinant_product_underflow=underflow,nonfinite_frames=0)

def records(source,target,x,c,kind,fixed):
    dry = geometry(source,target,x,c,kind)
    whole = geometry(source,target,x,c,'whole')
    rows=[]
    for label,(a,z) in c['windows'].items():
        fs = next(q for q in fixed['records'] if q['label']==label and q['quantity']=='stereo')
        energy_fixed = fs['absolute_rms']**2*(2*(z-a))
        ref_energy = float(np.sum(target[a:z].astype(float)**2))
        norm_ref = math.sqrt(ref_energy)
        den = max(norm_ref,1e-20)
        floors={}
        for title,g in [('common_dry',dry),('whole_output',whole)]:
            vals={}
            for tag in ['raw','compute','budgeted']:
                ds=g[tag][a:z];energy=float(np.sum(ds*ds))
                vals[tag]=dict(distance_energy_V2=energy,
                    channel_rms_floor_V=math.sqrt(energy/(2*(z-a))),
                    relative_rms_floor=math.sqrt(energy)/den,
                    rms_dBFS=20*math.log10(math.sqrt(energy/(2*(z-a)))) if energy>0 else None,
                    rms_dBFS_defined=energy>0,
                    worst_channel_peak_lower_bound_V=float(ds.max())/math.sqrt(2),
                    fraction_of_fixed_error_energy=ratio(energy,energy_fixed))
            vals.update({k:int(np.count_nonzero(g[k][a:z])) for k in [
                'source_exact_zero','target_exact_zero','both_exact_zero','source_very_small','determinant_product_underflow']})
            vals.update(nonfinite_frames=0,
                determinant_rms_V2=float(np.sqrt(np.mean(g['determinant'][a:z]**2))),
                determinant_budget_peak_V2=float(g['determinant_budget'][a:z].max()))
            floors[title]=vals
        assert floors['common_dry']['raw']['distance_energy_V2'] <= energy_fixed*(1+1e-8)+1e-25
        row=dict(label=label,bounds=[a,z],frames=z-a,channel_samples=2*(z-a),
            fixed_knownlaw_stereo=fs,fixed_error_energy_V2=energy_fixed,
            target_whole_output_energy_V2=ref_energy,
            reference_zero_energy=norm_ref==0,relative_rms_defined=norm_ref>0,
            relative_rms_denominator=den,relative_rms_denominator_floored=norm_ref<1e-20,
            floors=floors,common_dry_vs_whole_floor_energy=ratio(
                floors['common_dry']['raw']['distance_energy_V2'],floors['whole_output']['raw']['distance_energy_V2']),
            all_original_frames_retained=True)
        rows.append(row)
    return dict(records=rows,full=rows[0],active=next(q for q in rows if q['label']=='active_all'),
        prefix=next(q for q in rows if q['label']=='side_prefix'),original_fixed_scores=fixed,
        scalar_estimated=False,corrected_waveform_computed=False)

def fixed_scores(panel,source,target,x,pair):
    c=pair['auto_case']
    if panel=='W038-AutoGain':
        return E.pair_score(source,target,x,pair['manual_case'],c,
            pair['manual_case']['actual_exposed_core_controls'],c['actual_exposed_core_controls'])
    return T.score(target,source,x,c)

def engineering():
    verify()
    host=module(HOST,'_w068_host')
    scope=module(M/'parallel20d/independent-denormal-review/scoped_core.py','_w068_scope')
    Core=scope.make_scoped_core(host.Core,M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    rows={};calls=streams=samples=0
    for pair in read(R/'METADATA-PREFLIGHT.json')['pairs']:
        c=pair['auto_case'];x=E.generate(c);ys=[]
        for case in [pair['manual_case'],c,pair['fullwet_case']]:
            y=np.empty_like(x)
            with Core(W/'libcurrent-main.dylib',case['rate']) as core:
                assert core.latency==0
                for at in range(0,len(x),128):
                    y[at:at+128]=core.process(x[at:at+128],case['actual_exposed_core_controls'][0])
                    assert core.latency==0
                calls+=core.scope_calls
            streams+=1;samples+=y.size;ys.append(y)
        one={}
        for panel,source,target,kind in [('W038-AutoGain',ys[0],ys[1],'autogain'),('W060-Mix',ys[2],ys[1],'mix')]:
            fixed=fixed_scores(panel,source,target,x,pair)
            q=records(source,target,x,c,kind,fixed)
            assert all(t['floors']['common_dry']['budgeted']['distance_energy_V2']==0 for t in q['records'])
            one[panel]=q
        # Nonlinear shared wet, arbitrary strongly time-varying gains: positive.
        _,b=E.states(c,c['actual_exposed_core_controls']);d=(1-b[:,None])*x
        n=np.arange(len(x));wet=np.tanh(3*x.astype(float))
        gm=.2+.03*np.sin(2*math.pi*3*n/c['rate']);ga=.5+.07*np.cos(2*math.pi*7*n/c['rate'])
        sm=(d+b[:,None]*gm[:,None]*wet).astype(np.float32)
        ta=(d+b[:,None]*ga[:,None]*wet).astype(np.float32)
        pos=geometry(sm,ta,x,c,'autogain')
        assert np.count_nonzero(pos['budgeted'])==0
        # Fixed active-only opposite-channel lowpass blend, a spectral negative.
        hist=np.zeros(2);altered=wet.copy()
        for i in range(len(x)):
            hist+=.15*(wet[i]-hist)
            if 2*c['rate']<=i<15*c['rate']//4:
                altered[i]=.65*wet[i]+.35*hist*np.array([1.,-1.])
        bad=(d+b[:,None]*ga[:,None]*altered).astype(np.float32)
        neg=geometry(sm,bad,x,c,'autogain')
        sl=slice(2*c['rate'],15*c['rate']//4)
        nrms=float(np.sqrt(np.mean(neg['budgeted'][sl]**2)/2))
        assert nrms>1e-5
        one['synthetic']=dict(arbitrary_scalar_positive_budgeted_energy=float(np.sum(pos['budgeted']**2)),
            spectral_negative_active_budgeted_channel_rms_V=nrms,
            active_frames=c['rate']*7//4,scalar_estimated=False)
        rows[pair['name']]=one
        del x,ys,sm,ta,bad,wet,altered,pos,neg
    # Analytic geometry, independent fsum determinant; explicit zero and tiny.
    analytic=[]
    for u,v,expected in [((0.,0.),(0.,0.),0.),((0.,0.),(3.,4.),5.),
        ((3.,4.),(6.,8.),0.),((3.,4.),(-4.,3.),5.),
        ((3e-150,4e-150),(-4e-150,3e-150),5e-150)]:
        n=math.hypot(*u);d=abs(math.fsum([u[0]*v[1],-u[1]*v[0]]))/n if n else math.hypot(*v)
        assert abs(d-expected)<=max(1e-300,abs(expected)*1e-14)
        analytic.append(dict(source=list(u),target=list(v),expected=expected,observed=d,pass_check=True))
    # Deliberately wrong readback must fail metadata validation.
    pair=read(R/'METADATA-PREFLIGHT.json')['pairs'][0]
    h=read(T.OLD/'reference/HOST-REPORT.json')
    case=next(q for q in h['cases'] if q['name']==pair['manual_case']['name'])
    case['events'][0]['readbacks']['mix']['normalized_readback']=.5
    caught=False
    try:T.check_case(pair['manual_case'],h)
    except AssertionError:caught=True
    assert caught
    verify()
    dump(R/'ENGINEERING.json',dict(complete=True,all_pass=True,pairs=rows,core_streams=streams,
        core_channel_samples=samples,scope_calls=calls,all_API_latency_zero=True,
        analytic_checks=analytic,wrong_readback_rejected=caught,
        new_reference_calls=0,retained_audio=0,corrected_waveforms_computed=0))
    print('W068_ENGINEERING_PASS',flush=True)

def references():
    verify();assert read(R/'ENGINEERING.json')['all_pass']
    old=read(W/'W050-autogain-neutral-discriminator/REFERENCE-DISCRIMINATOR.json')['pairs']
    mixold=read(W/'W060-mix-linearity/RESULT.json')['pairs']
    panels={'W038-AutoGain':{},'W060-Mix':{}}
    maxdiff=0.
    for pair in read(R/'METADATA-PREFLIGHT.json')['pairs']:
        x=E.generate(pair['auto_case'])
        ym,ya,yf=[np.fromfile(pair[key],np.float32).reshape(-1,2) for key in ['manual_reference','auto_reference','fullwet_reference']]
        assert all(y.shape==x.shape and np.isfinite(y).all() for y in [ym,ya,yf])
        for panel,source,target,kind,original in [
            ('W038-AutoGain',ym,ya,'autogain',old[pair['name']]['original_W038_forward']),
            ('W060-Mix',yf,ya,'mix',mixold[pair['name']])]:
            fixed=fixed_scores(panel,source,target,x,pair)
            # Original waveform scores are reproduced, never replaced by floors.
            for left,right in zip(fixed['records'],original['records']):
                assert (left['label'],left['quantity'],left['bounds'])==(right['label'],right['quantity'],right['bounds'])
                for k in ['relative_rms','absolute_rms','peak_error']:
                    diff=abs(left[k]-right[k]);maxdiff=max(maxdiff,diff);assert diff<=1e-12
                for k in ['strict','reference_zero_energy','relative_rms_defined','relative_rms_denominator_floored']:
                    assert left[k]==right[k]
            panels[panel][pair['name']]=records(source,target,x,pair['auto_case'],kind,fixed)
        del x,ym,ya,yf
    verify()
    dump(R/'RESULT.json',dict(complete=True,worker='W068',experiment_count=1,
        status='MEASURED_GEOMETRIC_LOWER_BOUNDS_NO_PROCESSOR_CANDIDATE',panels=panels,
        geometry_window_records=72,original_fixed_waveform_records=216,
        original_fixed_maximum_metric_difference=maxdiff,all_original_frames_windows_retained=True,
        source_streams_read=12,unique_reference_streams=12,reference_pairs_perpanel=4,
        seen_development_data=True,new_reference_calls=0,scalar_estimated=False,
        corrected_processor_or_waveform_computed=False,candidate_patch=False,
        development_eligible=False,production_acceptance=False,
        no_listening_or_audibility_claim=True,plan_sha256=sha(R/'PLAN-FREEZE.json'),
        engineering_sha256=sha(R/'ENGINEERING.json'),original_W038_W050_W053_W060_results_unchanged=True,
        retained_generated_audio=0))
    print('W068_REFERENCE_COMPLETE',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['freeze','engineering','reference'])
    args=p.parse_args();globals()[{'freeze':'freeze','engineering':'engineering','reference':'references'}[args.command]]()
