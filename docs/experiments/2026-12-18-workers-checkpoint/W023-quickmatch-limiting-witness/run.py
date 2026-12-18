"""W023 fixed eight-case strong-clipping functional witness; scalar-only retention."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import ctypes as ct
import datetime
import hashlib
import importlib.util
import json
import platform
import shutil
import tempfile
import traceback
import numpy as np
import scipy
from scipy.signal import lfilter

R = Path(__file__).resolve().parent
B = R.parent
F = ct.POINTER(ct.c_float)
U = ct.POINTER(ct.c_uint64)
BASE = 'E056_ratio'
CAND = 'W008_signbit_covariance'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def dump(path, value):
    with Path(path).open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def verify(pins):
    for path, expected in pins.items():
        assert sha(path) == expected, path


def freeze():
    ast.parse(Path(__file__).read_text())
    source = read(B/'W008-quickmatch-signbit/PLAN-FREEZE.json')
    models = {BASE: source['models']['A1B0_E056_ratio'],
              CAND: source['models']['A1B1_E056_covariance']}
    cases = []
    for rate_index, rate in enumerate([48000, 96000]):
        for mix_index, mix in enumerate([35., 100.]):
            for class_index, signal in enumerate(['colored_gaussian', 'sparseburst_plus_noise']):
                index = len(cases)
                soft_auto = (rate_index + mix_index + class_index) % 2
                controls = [0., -18. if soft_auto else -12., float(soft_auto), 18., 8.6,
                            float(soft_auto), 0., 0., mix, 1000., 0., 0.]
                cases.append(dict(id=f'strong-{index:02d}-r{rate}-m{int(mix)}-{signal}',
                    rate=rate, frames=11*rate, signal=signal, seed=230081729 + index*104729,
                    controls=controls, parameter_events=[]))
    assert len(cases) == 8
    pinpaths = [Path(__file__), R/'scope.cpp', R/'scope.dylib', R/'SETUP-PREFLIGHT.json',
                B/'CHARTER.md', B/'W005-quickmatch-quadratic/run.py',
                B/'W005-quickmatch-quadratic/host.cpp', B/'W008-quickmatch-signbit/host.cpp',
                B/'W008-quickmatch-signbit/PLAN-FREEZE.json',
                B/'W008-quickmatch-signbit/REPORT.md', B/'W017-qm-notification-snapshot/REPORT.md']
    for model in models.values():
        assert sha(model['library']) == model['library_sha256']
        pinpaths.append(Path(model['library']))
        pinpaths.extend(sorted((Path(model['source'])/'include').rglob('*.hpp')))
    pins = {str(path.resolve()): sha(path) for path in pinpaths}
    plan = dict(complete=True, worker='W023', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        experiment='Reachable strong-clipping stationary Quick Match necessary-condition witness',
        hypothesis='Every independently bracketed stationary candidate first and third future RMS error is within0.1dB, retaining every E0560.1dB pass.',
        source_candidate=False, candidate_exact_W008=True, baseline_exact_accepted_E056=True,
        controls_order=['Bypass','Threshold','AutoGain','Output','Speed','Knee','Priority','Tilt','Mix','PriorityFrequency','PriorityType','PriorityOnOff'],
        models=models, cases=cases,
        generator=dict(numpy=np.__version__, scipy=scipy.__version__, rng='numpy.random.Generator(numpy.random.PCG64(case.seed)); standard_normal float64',
            common='Generate13seconds in float64 from zero filter state, discard first2seconds of SIGNAL GENERATOR only, retain11seconds, convert once to interleavedfloat32. No amplitude normalization/rescaling, no plugin priming.',
            colored_gaussian='Draw g[n,c] independentN(0,1); z[n,c]=0.72*z[n-1,c]+sqrt(1-0.72^2)*g[n,c]; x=0.56*z. scipy.signal.lfilter([sqrt(1-.72**2)],[1,-.72],g,axis=0).',
            sparseburst_plus_noise='Draw independent gN(0,1),uUniform[0,1),hN(0,1) in that array order; e=(u<0.015)*h; b[n,c]=0.90*b[n-1,c]+e[n,c]; x=0.25*g+1.7*b. scipy.signal.lfilter([1],[1,-.90],e,axis=0).',
            theoretical_rms=dict(colored_gaussian=.56, sparseburst_plus_noise=float(np.sqrt(.25**2 + 1.7**2*.015/(1-.90**2)))),
            validity_gates='All8 actual pooledRMS in[0.45,0.65], absolutepeak>1 and crestfactor>1; no case replacement or level adjustment if a gate fails.'),
        protocol=dict(input='One procedural case in ownedTemporaryDirectory; transient input.npy is removed at context exit; regenerate identically for endpoint/click phases; no retained audioarrays.',
            processing='Freshcore perstream; raw128frames shortened only at frozen5/7/9s click boundaries for allstreams; no resets/priming/resampling/fittedgain/alignment/audioFIFO.',
            fp='Frozen standaloneARM64 shim setsFPCR.FZ(bit24) only around each exactCAPIprocess/click and restores priorFPCR; checks every scope.',
            endpoint_authority='Exact acceptedE056 constantOutput−30 and+24, allothercontrolsconstant, no clicks. Complete and sealALL8 endpointpairs before ANYcandidate or baseline clickreplay. W008 unusedbutton process equivalence previously proven; newpairedpreclick hashes required.',
            endpoint_windows_seconds=[[6,7],[8,9],[10,11]],
            bracket='For firstANDthirdfuturewindows, finite endpointdB with low<=0<=high. This sufficient continuity reachability test is not a numerical rootfit. Unbracketed are retained with unproved-unreachable caveat and never counted as successes.',
            clicks_seconds=[5,7,9], future_windows_seconds=[[6,7],[8,9],[10,11]], warm_window_seconds=[4,5],
            metric='PooledstereoRMS:10log10(sum(y*y)/sum(x*x)), every sample includingclippedaudio. Track absY>=.989999 and legacyabsY>=.99 for fullstream,warm,andEACHfuturewindow; no validitymask.',
            strong_clipping='Bothmodels warmwindow[4,5) has at least1% of channelsamples absY>=.989999 beforefirstclick atinitialOutput+18.'),
        gates=dict(exact_coverage8=True, input_level_and_crest=True, all8_preclick_strong_clipping=True,
            endpoint_sealed_before_any_click=True, at_least_one_bracketed_case=True,
            all_bracketed_candidate_first_third_within_0p1_db=True, no_E056_first_third_0p1_pass_lost=True,
            only_Output_mutates=True, controls_finite_legal=True, paired_preclick_bitexact=True,
            all_audio_finite=True, api_latency_zero=True, fp_scope_restored=True,
            deterministic_casewise_input_hashes=True, all_temporary_audio_cleaned=True),
        diagnostics_not_promotion_gates=['Secondclickerror','Allfutureclippingcountdifferences','Meanerrorandabsoluteerrorincreases'],
        execution_order='All8 E056 endpointpairs first, FEASIBILITY.json sealed, then8 paired E056/W008 clickstreams in originalcaseorder. Always completefixedpanel evenifscientifichypothesisfails.',
        prohibited='NoWaves/reference/device/Git/productioncalls; noW020results; no sourcecandidate, fallback, tuning or leveladjustment after outcomes.',
        limitations='Local functional necessarycondition only; not IDXbuttonalgorithm equivalence, waveformoracle acceptance, audibleidentity, hardwareCPU/UI/device certification.',
        pins=pins)
    json.dumps(plan, allow_nan=False)
    dump(R/'PLAN-FREEZE.json', plan)


class Host:
    def __init__(self, library, rate, controls):
        self.lib = q = ct.CDLL(str(library))
        for name, args, result in [
            ('review_create',[ct.c_float,F],ct.c_void_p), ('review_free',[ct.c_void_p],None),
            ('review_process',[ct.c_void_p,F,F,ct.c_size_t],None),
            ('review_click',[ct.c_void_p],ct.c_float), ('review_controls',[ct.c_void_p,F],None),
            ('review_statistics',[ct.c_void_p,ct.POINTER(ct.c_double)],None),
            ('review_latency',[ct.c_void_p],ct.c_int)]:
            function = getattr(q,name)
            function.argtypes, function.restype = args,result
        self.scope = s = ct.CDLL(str(R/'scope.dylib'))
        s.w023_fz_process.argtypes = [ct.c_void_p,ct.c_void_p,F,F,ct.c_size_t,U]
        s.w023_fz_process.restype = None
        s.w023_fz_click.argtypes = [ct.c_void_p,ct.c_void_p,U]
        s.w023_fz_click.restype = ct.c_float
        values = np.asarray(controls,np.float32)
        self.h = q.review_create(rate,values.ctypes.data_as(F))
        assert self.h
        self.scope_states = set()
        self.scope_calls = 0

    def note(self, observed):
        values = tuple(int(x) for x in observed)
        assert values[0] == values[2] and values[1] == (values[0] | (1<<24)), values
        self.scope_states.add(values)
        self.scope_calls += 1

    def process(self,left,right,count):
        observed = (ct.c_uint64*3)()
        self.scope.w023_fz_process(ct.cast(self.lib.review_process,ct.c_void_p),self.h,
            left.ctypes.data_as(F),right.ctypes.data_as(F),count,observed)
        self.note(observed)

    def click(self):
        observed = (ct.c_uint64*3)()
        result = self.scope.w023_fz_click(ct.cast(self.lib.review_click,ct.c_void_p),self.h,observed)
        self.note(observed)
        return result

    def controls(self):
        values = np.empty(12,np.float32)
        self.lib.review_controls(self.h,values.ctypes.data_as(F))
        return values

    def statistics(self):
        values = np.empty(6,np.float64)
        self.lib.review_statistics(self.h,values.ctypes.data_as(ct.POINTER(ct.c_double)))
        return dict(zip(['Pdry','Poutput','Pwet','Cross','blend','gain'],values.tolist()))

    def close(self):
        self.lib.review_free(self.h)
        self.h = None


def generate(case, scratch):
    rate, frames = case['rate'],case['frames']
    count = frames + 2*rate
    rng = np.random.Generator(np.random.PCG64(case['seed']))
    gaussian = rng.standard_normal((count,2))
    if case['signal'] == 'colored_gaussian':
        values = .56*lfilter([np.sqrt(1-.72**2)],[1.,-.72],gaussian,axis=0)
    else:
        uniforms = rng.random((count,2))
        amplitudes = rng.standard_normal((count,2))
        events = (uniforms < .015)*amplitudes
        burst = lfilter([1.],[1.,-.90],events,axis=0)
        values = .25*gaussian + 1.7*burst
    audio = np.asarray(values[2*rate:],np.float32,order='C')
    assert audio.shape == (frames,2) and np.isfinite(audio).all()
    destination = Path(scratch)/'input.npy'
    np.save(destination,audio,allow_pickle=False)
    power = float(np.mean(audio.astype(np.float64)**2))
    peak = float(np.max(np.abs(audio)))
    info = dict(raw_sha256=hashlib.sha256(audio.tobytes()).hexdigest(),npy_sha256=sha(destination),
        frames=frames,channels=2,dtype=str(audio.dtype),pooled_rms=float(np.sqrt(power)),peak=peak,
        crest_factor=peak/np.sqrt(power),input_abs_ge1_channel_samples=int(np.count_nonzero(np.abs(audio)>=1)),
        valid_fixed_level_and_crest=bool(.45<=np.sqrt(power)<=.65 and peak>1 and peak/np.sqrt(power)>1),
        amplitude_rescaled=False)
    return audio,info


def window_state(rate,a,z):
    return dict(bounds_frames=[a*rate,z*rate],input_sum_squares=0.,output_sum_squares=0.,
        channel_samples=0,clipped_ge_0p989999=0,clipped_ge_0p99=0,output_peak=0.)


def finish_window(state):
    samples = 2*(state['bounds_frames'][1]-state['bounds_frames'][0])
    assert state['channel_samples'] == samples
    pi,po = state['input_sum_squares']/samples,state['output_sum_squares']/samples
    error = float(10*np.log10(po/pi)) if pi>0 and po>0 else None
    return state | dict(input_rms=float(np.sqrt(pi)),output_rms=float(np.sqrt(po)),
        input_zero=pi==0,output_zero=po==0,output_minus_input_db=error,
        within_0p1_db=bool(error is not None and abs(error)<=.1),
        clipped_fraction=state['clipped_ge_0p989999']/samples)


def render(model,case,audio,static_output=None):
    controls = case['controls'].copy()
    if static_output is not None:
        controls[3] = float(static_output)
    rate = case['rate']
    bounds = [0,5*rate,7*rate,9*rate,len(audio)]
    clickframes = bounds[1:-1] if static_output is None else []
    windows = [window_state(rate,a,z) for a,z in [(4,5),(6,7),(8,9),(10,11)]]
    host = Host(model['library'],rate,controls)
    initial = host.controls()
    left,right = np.empty(128,np.float32),np.empty(128,np.float32)
    interleaved = np.empty((128,2),np.float32)
    allhash,prefix = hashlib.sha256(),hashlib.sha256()
    clicks,latencies = [],set()
    fullclips,legacyclips,fullsamples,fullpeak = 0,0,0,0.
    try:
        for start,stop in zip(bounds,bounds[1:]):
            if start in clickframes:
                before = host.controls()
                statistics = host.statistics()
                returned = host.click()
                after = host.controls()
                other = np.arange(12)!=3
                clicks.append(dict(click=len(clicks)+1,frame=start,controls_before=before.tolist(),
                    controls_after=after.tolist(),statistics_before=statistics,
                    only_output_changed=bool(np.array_equal(before[other].view(np.uint32),after[other].view(np.uint32))),
                    output_finite_and_legal=bool(np.isfinite(after[3]) and -30<=after[3]<=24),
                    return_matches_stored=bool(np.float32(returned).view(np.uint32)==after[3].view(np.uint32))))
            latencies.add(int(host.lib.review_latency(host.h)))
            for at in range(start,stop,128):
                end = min(at+128,stop)
                count = end-at
                left[:count],right[:count] = audio[at:end,0],audio[at:end,1]
                host.process(left,right,count)
                interleaved[:count,0],interleaved[:count,1] = left[:count],right[:count]
                output = interleaved[:count]
                assert np.isfinite(output).all(), (case['id'],at,'nonfinite')
                allhash.update(output.tobytes())
                if at<5*rate:
                    prefix.update(output[:min(count,5*rate-at)].tobytes())
                absolute = np.abs(output)
                fullclips += int(np.count_nonzero(absolute>=.989999))
                legacyclips += int(np.count_nonzero(absolute.astype(np.float64)>=.99))
                fullsamples += output.size
                fullpeak = max(fullpeak,float(np.max(absolute)))
                for window in windows:
                    a,z = max(at,window['bounds_frames'][0]),min(end,window['bounds_frames'][1])
                    if a>=z:
                        continue
                    xx = audio[a:z].astype(np.float64)
                    yy = output[a-at:z-at].astype(np.float64)
                    window['input_sum_squares'] += float(np.sum(xx*xx))
                    window['output_sum_squares'] += float(np.sum(yy*yy))
                    window['channel_samples'] += int(yy.size)
                    window['clipped_ge_0p989999'] += int(np.count_nonzero(np.abs(yy)>=.989999))
                    window['clipped_ge_0p99'] += int(np.count_nonzero(np.abs(yy)>=.99))
                    window['output_peak'] = max(window['output_peak'],float(np.max(np.abs(yy))))
            latencies.add(int(host.lib.review_latency(host.h)))
        final = host.controls()
        scored = [finish_window(window) for window in windows]
        for action,window in zip(clicks,scored[1:]):
            action['future_window'] = window
        return dict(warm_window=scored[0],future_windows=scored[1:],clicks=clicks,
            initial_controls=initial.tolist(),final_controls=final.tolist(),
            constant_controls_unchanged=bool(np.array_equal(initial.view(np.uint32),final.view(np.uint32))) if static_output is not None else None,
            preclick_raw_sha256=prefix.hexdigest(),full_output_raw_sha256=allhash.hexdigest(),
            fullstream_channel_samples=fullsamples,fullstream_clipped_ge_0p989999=fullclips,
            fullstream_clipped_ge_0p99=legacyclips,fullstream_peak=fullpeak,
            api_latencies=sorted(latencies),all_audio_finite=True,
            fp_scope_calls=host.scope_calls,fp_scope_states=[list(value) for value in sorted(host.scope_states)],
            all_fp_scopes_restored=True,audioarrays_retained=False)
    finally:
        host.close()


def summaries(rows,group):
    return {model:[dict(click=j+1,cases=len(group),
        within_0p1_db=sum(row['models'][model]['future_windows'][j]['within_0p1_db'] for row in group),
        mean_absolute_error_db=float(np.mean([abs(row['models'][model]['future_windows'][j]['output_minus_input_db']) for row in group])) if group else None,
        maximum_absolute_error_db=max([abs(row['models'][model]['future_windows'][j]['output_minus_input_db']) for row in group],default=None),
        clipped_ge_0p989999=sum(row['models'][model]['future_windows'][j]['clipped_ge_0p989999'] for row in group),
        clipped_ge_0p99=sum(row['models'][model]['future_windows'][j]['clipped_ge_0p99'] for row in group))
        for j in range(3)] for model in [BASE,CAND]}


def main():
    plan = read(R/'PLAN-FREEZE.json')
    verify(plan['pins'])
    assert platform.machine()=='arm64'
    assert shutil.disk_usage(R).free>=4*1024**3
    dump(R/'EXECUTION.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(R/'PLAN-FREEZE.json'),before_any_audio_processing=True,endpoint_phase_before_click_phase=True))
    endpoints,cleanups = [],[]
    (R/'endpoint-cases').mkdir()
    for case in plan['cases']:
        assert shutil.disk_usage(R).free>=4*1024**3
        with tempfile.TemporaryDirectory(prefix='w023-endpoint-') as scratch:
            scratch_path = Path(scratch)
            audio,info = generate(case,scratch)
            values = {str(output):render(plan['models'][BASE],case,audio,output) for output in [-30.,24.]}
            del audio
        cleaned = not scratch_path.exists()
        cleanups.append(dict(phase='endpoint',case=case['id'],temporary_directory_removed=cleaned))
        brackets = []
        for j in range(3):
            low,high = [values[str(output)]['future_windows'][j]['output_minus_input_db'] for output in [-30.,24.]]
            brackets.append(bool(low is not None and high is not None and low<=0<=high))
        row = dict(id=case['id'],controls=case['controls'],input=info,endpoints=values,
            window_bracketed=brackets,first_and_third_bracketed=bool(brackets[0] and brackets[2]),
            temporary_audio_cleaned=cleaned)
        endpoints.append(row)
        dump(R/'endpoint-cases'/(case['id']+'.json'),row)
        print('ENDPOINT',case['id'],row['first_and_third_bracketed'],flush=True)
    dump(R/'FEASIBILITY.json',dict(complete=True,before_any_click_replay=True,endpoint_authority=BASE,
        cases=endpoints,bracketed_cases=sum(row['first_and_third_bracketed'] for row in endpoints),
        caveat='Unbracketed cases remainreported; endpointfailure is not proof no interiorOutputcanmatch. No fit or endpointcaseexclusion was applied.'))
    feasibility_pin = sha(R/'FEASIBILITY.json')
    print('FEASIBILITY_SEALED',feasibility_pin,flush=True)
    rows=[]
    (R/'functional-cases').mkdir()
    for case,endpoint in zip(plan['cases'],endpoints):
        assert shutil.disk_usage(R).free>=4*1024**3
        with tempfile.TemporaryDirectory(prefix='w023-click-') as scratch:
            scratch_path=Path(scratch)
            audio,info=generate(case,scratch)
            assert info==endpoint['input']
            models={model:render(plan['models'][model],case,audio) for model in [BASE,CAND]}
            del audio
        cleaned=not scratch_path.exists()
        cleanups.append(dict(phase='click',case=case['id'],temporary_directory_removed=cleaned))
        row=dict(id=case['id'],controls=case['controls'],input=info,
            endpoint_bracketed=endpoint['first_and_third_bracketed'],models=models,
            paired_preclick_bitexact=models[BASE]['preclick_raw_sha256']==models[CAND]['preclick_raw_sha256'],
            temporary_audio_cleaned=cleaned)
        rows.append(row)
        dump(R/'functional-cases'/(case['id']+'.json'),row)
        print('FUNCTIONAL',case['id'],[w['output_minus_input_db'] for w in models[CAND]['future_windows']],flush=True)
    dump(R/'TEMPORARY-CLEANUP.json',dict(complete=True,checks=cleanups,all_removed=all(row['temporary_directory_removed'] for row in cleanups)))
    bracketed=[row for row in rows if row['endpoint_bracketed']]
    failures=[]
    lost=[]
    clipping_increases=[]
    for row in rows:
        for j in range(3):
            old,new=[row['models'][model]['future_windows'][j] for model in [BASE,CAND]]
            detail=dict(case=row['id'],click=j+1,endpoint_bracketed=row['endpoint_bracketed'],
                baseline_db=old['output_minus_input_db'],candidate_db=new['output_minus_input_db'],
                baseline_clips=old['clipped_ge_0p989999'],candidate_clips=new['clipped_ge_0p989999'])
            if row['endpoint_bracketed'] and j in [0,2] and not new['within_0p1_db']:
                failures.append(detail)
            if j in [0,2] and old['within_0p1_db'] and not new['within_0p1_db']:
                lost.append(detail)
            if new['clipped_ge_0p989999']>old['clipped_ge_0p989999']:
                clipping_increases.append(detail)
    streams=[value for row in rows for value in row['models'].values()]
    actions=[action for value in streams for action in value['clicks']]
    gates=dict(exact_coverage8=len(rows)==8,
        input_level_and_crest=all(row['input']['valid_fixed_level_and_crest'] for row in rows),
        all8_preclick_strong_clipping=all(value['warm_window']['clipped_fraction']>=.01 for value in streams),
        endpoint_sealed_before_any_click=sha(R/'FEASIBILITY.json')==feasibility_pin,
        at_least_one_bracketed_case=bool(bracketed),
        all_bracketed_candidate_first_third_within_0p1_db=not failures,
        no_E056_first_third_0p1_pass_lost=not lost,
        only_Output_mutates=all(action['only_output_changed'] for action in actions),
        controls_finite_legal=all(action['output_finite_and_legal'] and action['return_matches_stored'] for action in actions),
        paired_preclick_bitexact=all(row['paired_preclick_bitexact'] for row in rows),
        all_audio_finite=all(value['all_audio_finite'] for value in streams),
        api_latency_zero=all(value['api_latencies']==[0] for value in streams),
        fp_scope_restored=all(value['all_fp_scopes_restored'] for value in streams),
        deterministic_casewise_input_hashes=True,
        all_temporary_audio_cleaned=all(row['temporary_directory_removed'] for row in cleanups))
    verify(plan['pins'])
    outcome=all(gates.values())
    result=dict(complete=True,worker='W023',verdict='NECESSARY_FUNCTIONAL_WITNESS_PASSES_NOT_TRUE_ACCEPTANCE' if outcome else 'REJECT_STRONG_CLIPPING_FUNCTIONAL_HYPOTHESIS',
        scientific_failure=not outcome,setup_failure=False,partial_coverage=False,development_eligible=outcome,
        source_candidate=False,true_acceptance=False,no_candidate_repair_or_fallback=True,
        cases=len(rows),clicks_per_model=sum(len(row['models'][BASE]['clicks']) for row in rows),
        endpoint_streams=2*len(endpoints),click_streams=len(streams),
        bracketed_cases=len(bracketed),unbracketed_cases=[row['id'] for row in rows if not row['endpoint_bracketed']],
        gates=gates,summaries_all8=summaries(rows,rows),summaries_bracketed=summaries(rows,bracketed),
        bracketed_first_third_failures=failures,lost_E056_first_third_passes=lost,
        all_future_clipping_count_increases_diagnostic=clipping_increases,
        full_case_results=[str((R/'functional-cases'/(row['id']+'.json')).resolve()) for row in rows],
        endpoint_authority_path=str((R/'FEASIBILITY.json').resolve()),endpoint_authority_sha256=feasibility_pin,
        all_frozen_pins_unchanged=True,audio_arrays_retained=0,
        transient_case_input_arrays=16,transient_input_files_cleaned=16,
        all_clipped_audio_included=True,new_reference_calls=0,production_git_device_changes=0,
        added_audio_FIFO=False,api_latency_samples=0,
        installed_IDX_button_algorithm_measured=False,audible_identity_claim=False)
    dump(R/'RESULT.json',result)
    print(result['verdict'],flush=True)


if __name__=='__main__':
    try:
        if sys.argv[1:]==['--freeze']:
            freeze()
        else:
            assert not sys.argv[1:]
            main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json',dict(error=repr(error),traceback=traceback.format_exc()))
        raise
