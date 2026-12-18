from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes as ct, datetime, hashlib, importlib.util, json, math, traceback
import numpy as np

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(name, value):
    with (R / name).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class Sum:
    def __init__(self):
        self.total = 0.
        self.correction = 0.
    def add(self, value):
        new = self.total + value
        if abs(self.total) >= abs(value):
            self.correction += (self.total - new) + value
        else:
            self.correction += (value - new) + self.total
        self.total = new
    def value(self):
        return self.total + self.correction

class Metric:
    def __init__(self):
        self.e2, self.r2 = Sum(), Sum()
        self.n = 0
        self.peak = 0.
    def add(self, y, ref):
        y, ref = np.asarray(y, np.float64), np.asarray(ref, np.float64)
        err = y - ref
        self.e2.add(float(np.sum(err * err)))
        self.r2.add(float(np.sum(ref * ref)))
        self.n += err.size
        self.peak = max(self.peak, float(np.max(np.abs(err))))
    def result(self):
        en, rn = math.sqrt(self.e2.value()), math.sqrt(self.r2.value())
        rr = en / max(rn, 1e-20)
        return dict(channel_samples=self.n, absolute_rms=en / math.sqrt(self.n),
                    relative_rms=rr, reference_rms=rn / math.sqrt(self.n), peak_error=self.peak,
                    strict=rr <= 1e-4 and self.peak <= 1e-4,
                    reference_zero_energy=rn == 0., relative_rms_defined=rn > 0.)

def project(y, window):
    y = np.asarray(y, np.float64)
    if window.get('quantity') == 'mid':
        return (y[:, 0] + y[:, 1]) * .5
    if window.get('quantity') == 'normalized_side':
        return (y[:, 0] - y[:, 1]) / (2. * window['original_side_amplitude'])
    return y

class Cone:
    def __init__(self):
        self.n = self.frames = 0
        self.ref2, self.out_error2 = Sum(), Sum()
        self.sign2, self.topology2 = Sum(), Sum()
        self.sign_peak = self.topology_peak = 0.
        self.counts = {k: 0 for k in ['same_sign_dry_wet', 'robust_sign_forbidden', 'topology_forbidden',
                        'unexpected_clipped', 'legacy_unexpected_clipped', 'robust_sign_forbidden_at_unexpected_clip',
                        'topology_forbidden_at_unexpected_clip', 'inverse_valid', 'inverse_wet_opposite_sign']}
        self.inverse_e2, self.inverse_r2 = Sum(), Sum()
        self.input2, self.wet2, self.dot = Sum(), Sum(), Sum()
        self.input_peak = self.wet_peak = self.raw_peak = 0.
        self.gain_min = self.blend_min = math.inf
        self.gain_max = self.blend_max = -math.inf
    def add(self, trace, output, ref):
        x = trace[:, :2]
        w = trace[:, 2:4]
        g, b = trace[:, 4:5], trace[:, 5:6]
        y, ref = np.asarray(output, float), np.asarray(ref, float)
        assert np.isfinite(trace).all() and np.isfinite(ref).all() and np.isfinite(y).all()
        assert np.all(g > 0.) and np.all((b >= 0.) & (b <= 1.))
        self.n += ref.size
        self.frames += len(ref)
        self.ref2.add(float(np.sum(ref * ref)))
        self.out_error2.add(float(np.sum((y-ref)**2)))
        same_positive = (x > 0.) & (w > 0.)
        same_negative = (x < 0.) & (w < 0.)
        forbidden = (same_positive & (ref < 0.)) | (same_negative & (ref > 0.))
        robust = ((x > 1e-4) & (w > 1e-4) & (ref < -1e-4)) | ((x < -1e-4) & (w < -1e-4) & (ref > 1e-4))
        sign_distance = np.where(forbidden, np.abs(ref), 0.)
        self.sign2.add(float(np.sum(sign_distance**2)))
        self.sign_peak = max(self.sign_peak, float(np.max(sign_distance)))
        self.counts['same_sign_dry_wet'] += int(np.count_nonzero(same_positive | same_negative))
        self.counts['robust_sign_forbidden'] += int(np.count_nonzero(robust))
        # Necessary feasible interval for y=clip((1-b)*x+b*g*w), g>=0, b in[0,1].
        low = np.where(w < 0., -math.inf, np.minimum(x, 0.))
        high = np.where(w > 0., math.inf, np.maximum(x, 0.))
        low = np.clip(low, -.99, .99).astype(np.float32).astype(float)
        high = np.clip(high, -.99, .99).astype(np.float32).astype(float)
        topology_distance = np.maximum(np.maximum(low-ref, ref-high), 0.)
        topology_bad = topology_distance > 1e-4
        self.topology2.add(float(np.sum(topology_distance**2)))
        self.topology_peak = max(self.topology_peak, float(np.max(topology_distance)))
        self.counts['topology_forbidden'] += int(np.count_nonzero(topology_bad))
        unexpected = (np.abs(y) >= .989999) & (np.abs(ref) < .9)
        self.counts['unexpected_clipped'] += int(np.count_nonzero(unexpected))
        self.counts['legacy_unexpected_clipped'] += int(np.count_nonzero((np.abs(y) >= .99) & (np.abs(ref) < .9)))
        self.counts['robust_sign_forbidden_at_unexpected_clip'] += int(np.count_nonzero(unexpected & robust))
        self.counts['topology_forbidden_at_unexpected_clip'] += int(np.count_nonzero(unexpected & topology_bad))
        valid = (np.abs(ref) < .9) & np.broadcast_to(b*g > 1e-6, ref.shape)
        inferred = np.zeros_like(ref)
        np.divide(ref-(1.-b)*x, b*g, out=inferred, where=valid)
        de = (w-inferred)[valid]
        target = inferred[valid]
        self.inverse_e2.add(float(np.sum(de*de)))
        self.inverse_r2.add(float(np.sum(target*target)))
        self.counts['inverse_valid'] += int(np.count_nonzero(valid))
        self.counts['inverse_wet_opposite_sign'] += int(np.count_nonzero(valid & (((w > 1e-4) & (inferred < -1e-4)) | ((w < -1e-4) & (inferred > 1e-4)))))
        self.input2.add(float(np.sum(x*x)))
        self.wet2.add(float(np.sum(w*w)))
        self.dot.add(float(np.sum(x*w)))
        self.input_peak = max(self.input_peak, float(np.max(np.abs(x))))
        self.wet_peak = max(self.wet_peak, float(np.max(np.abs(w))))
        self.raw_peak = max(self.raw_peak, float(np.max(np.abs(x+b*(g*w-x)))))
        self.gain_min, self.gain_max = min(self.gain_min, float(g.min())), max(self.gain_max, float(g.max()))
        self.blend_min, self.blend_max = min(self.blend_min, float(b.min())), max(self.blend_max, float(b.max()))
    def result(self):
        refnorm = math.sqrt(self.ref2.value())
        def bound(square, peak):
            rr = math.sqrt(square) / max(refnorm, 1e-20)
            return dict(absolute_rms_lower_bound=math.sqrt(square/self.n),
                        relative_rms_lower_bound=rr, peak_error_lower_bound=peak,
                        exceeds_strict_gate=rr > 1e-4 or peak > 1e-4)
        return dict(frames=self.frames, channel_samples=self.n, counts=self.counts,
                    primary_nonnegative_cone=bound(self.sign2.value(), self.sign_peak),
                    secondary_wet_only_gain_topology=bound(self.topology2.value(), self.topology_peak),
                    current_waveform_error_rms=math.sqrt(self.out_error2.value()/self.n),
                    conditional_inverse_wet_relative_rms=math.sqrt(self.inverse_e2.value())/max(math.sqrt(self.inverse_r2.value()),1e-20),
                    conditional_inverse_valid_samples=self.counts['inverse_valid'],
                    input_rms=math.sqrt(self.input2.value()/self.n), wet_rms=math.sqrt(self.wet2.value()/self.n),
                    input_peak=self.input_peak, wet_peak=self.wet_peak, preclip_peak=self.raw_peak,
                    gain_range=[self.gain_min,self.gain_max], blend_range=[self.blend_min,self.blend_max],
                    input_wet_cosine=self.dot.value()/max(math.sqrt(self.input2.value()*self.wet2.value()),1e-20))

def execute(c, plan, ScopedCore):
    x = np.load(c['input'], mmap_mode='r')
    ref = np.load(c['reference'], mmap_mode='r')
    assert x.shape == ref.shape == (c['frames'],2) and x.dtype == ref.dtype == np.float32
    windows = [dict(kind='full', label='full', bounds=[0,len(x)], quantity='stereo')]+c['windows']
    metrics = [Metric() for _ in windows]
    total = Cone()
    segments = [Cone() for _ in c['controls']]
    first5 = Cone()
    bin_frames = round(.020*c['rate'])
    bins = [Cone() for _ in range((len(x)+bin_frames-1)//bin_frames)]
    hashes = {k:hashlib.sha256() for k in ['plain','observer']}
    mismatch = 0
    max_audio_delta = max_reconstruction_error = 0.
    reconstruction_bad = 0
    callback_frames = 0
    fz_states = set()
    with ScopedCore(R/'lib-plain.dylib',c['rate']) as plain, ScopedCore(R/'lib-observer.dylib',c['rate']) as obs:
        assert plain.latency == obs.latency == 0
        lib = obs.lib
        lib.w001_begin.argtypes=[];lib.w001_begin.restype=None
        lib.w001_copy.argtypes=[ct.POINTER(ct.c_double)];lib.w001_copy.restype=ct.c_size_t
        lib.w001_overflow.argtypes=[];lib.w001_overflow.restype=ct.c_int
        for si,(a,z,p) in enumerate(zip(c['bounds'],c['bounds'][1:],c['controls'])):
            for at in range(a,z,128):
                end=min(at+128,z)
                block=np.asarray(x[at:end])
                yp=plain.process(block,p)
                lib.w001_begin()
                yo=obs.process(block,p)
                trace=np.empty((128,6),np.float64)
                n=int(lib.w001_copy(trace.ctypes.data_as(ct.POINTER(ct.c_double))))
                assert n == len(block) and not lib.w001_overflow()
                trace=trace[:n]
                callback_frames += n
                assert np.array_equal(trace[:,:2],block.astype(float))
                mismatch += int(np.count_nonzero(yp.view(np.uint32)!=yo.view(np.uint32)))
                max_audio_delta=max(max_audio_delta,float(np.max(abs(yp.astype(float)-yo.astype(float)))))
                for key,y in [('plain',yp),('observer',yo)]:hashes[key].update(y.astype('<f4',copy=False).tobytes())
                reconstructed=np.clip(trace[:,:2]+trace[:,5:6]*(trace[:,4:5]*trace[:,2:4]-trace[:,:2]),-.99,.99).astype(np.float32)
                rd=np.abs(reconstructed.astype(float)-yo.astype(float))
                max_reconstruction_error=max(max_reconstruction_error,float(rd.max()))
                reconstruction_bad+=int(np.count_nonzero(rd>2*np.finfo(np.float32).eps))
                r=np.asarray(ref[at:end])
                total.add(trace,yo,r);segments[si].add(trace,yo,r)
                if at<round(.005*c['rate']):
                    stop=min(end,round(.005*c['rate']))-at
                    first5.add(trace[:stop],yo[:stop],r[:stop])
                for bi in range(at//bin_frames,(end-1)//bin_frames+1):
                    lo=max(at,bi*bin_frames)-at;hi=min(end,(bi+1)*bin_frames)-at
                    bins[bi].add(trace[lo:hi],yo[lo:hi],r[lo:hi])
                for w,m in zip(windows,metrics):
                    lo=max(at,w['bounds'][0]);hi=min(end,w['bounds'][1])
                    if lo<hi:m.add(project(yo[lo-at:hi-at],w),project(r[lo-at:hi-at],w))
                assert lib.focus_core_latency(obs.handle)==plain.lib.focus_core_latency(plain.handle)==0
        fz_states.update(plain.scope_fpcr_states);fz_states.update(obs.scope_fpcr_states)
        scope_calls=plain.scope_calls+obs.scope_calls
    assert callback_frames == len(x)
    out_hash={k:h.hexdigest() for k,h in hashes.items()}
    engineering=dict(observer_plain_uint32_exact=mismatch==0,differing_channel_samples=mismatch,
                     max_audio_delta=max_audio_delta,output_raw_sha256=out_hash,
                     native_output_hash_reproduced=all(v==c['expected_raw_sha256'] for v in out_hash.values()),
                     callback_frames=callback_frames,maximum_buffer_frames=128,
                     max_algebra_reconstruction_error=max_reconstruction_error,reconstruction_bad_samples=reconstruction_bad,
                     API_latency_samples=0,scope_calls=scope_calls,scope_fpcr_states=[list(t) for t in sorted(fz_states)])
    assert engineering['observer_plain_uint32_exact'] and engineering['native_output_hash_reproduced'] and reconstruction_bad==0,engineering
    mm=[{k:v for k,v in w.items() if k!='status'}|m.result() for w,m in zip(windows,metrics)]
    for key in ['absolute_rms','relative_rms','peak_error']:
        assert abs(mm[0][key]-c['expected_full_metrics'][key]) <= max(1e-12,abs(c['expected_full_metrics'][key])*1e-10),(c['name'],key)
    rr=total.result()
    assert rr['counts']['unexpected_clipped']==c['expected_clipping']['0.989999']
    assert rr['counts']['legacy_unexpected_clipped']==c['expected_clipping']['0.99']
    return dict(name=c['name'],rate=c['rate'],engineering=engineering,full=rr,
                waveform_metrics=mm,first5ms=first5.result(),
                segments=[dict(index=i,bounds=[a,z],control=p,diagnostic=v.result()) for i,(a,z,p,v) in enumerate(zip(c['bounds'],c['bounds'][1:],c['controls'],segments))],
                bins20ms=[dict(bounds=[i*bin_frames,min(len(x),(i+1)*bin_frames)],diagnostic=v.result()) for i,v in enumerate(bins)])

def main():
    ast.parse(Path(__file__).read_text())
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    H=load(plan['host'],'_w001_host')
    scope=load(plan['scoped_core_helper'],'_w001_scope')
    ScopedCore=scope.make_scoped_core(H.Core,plan['fpcr_shim'])
    rows=[]
    for c in plan['cases']:
        row=execute(c,plan,ScopedCore)
        dump(c['name']+'-RESULT.json',row)
        rows.append(row)
        print(c['name'],'PRIMARY',row['full']['primary_nonnegative_cone'],'SECONDARY',row['full']['secondary_wet_only_gain_topology'],flush=True)
    for p,h in plan['pins'].items():assert sha(p)==h,p
    dump('RESULT.json',dict(complete=True,worker='W001',experiment_count=1,
         created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         hypothesis_rejected_on_nonnegative_output_cone=any(r['full']['primary_nonnegative_cone']['exceeds_strict_gate'] for r in rows),
         secondary_documented_topology_rejected=any(r['full']['secondary_wet_only_gain_topology']['exceeds_strict_gate'] for r in rows),
         all_observers_plain_and_prior_native_hashes_exact=True,
         full_cases=len(rows),original_named_records=sum(len(r['waveform_metrics'])-1 for r in rows),
         bin_ms=20,raw_frames=sum(c['frames'] for c in plan['cases']),
         cases=[{k:r[k] for k in ['name','rate','engineering','full','first5ms','segments']} for r in rows],
         waveform_acceptance_masks_applied=False,reference_calls=0,new_audio_files=0,
         source_candidate_proposed=False,production_edits=0,device_actions=0,
         interpretation='Cone bounds only reject changes confined to nonnegative scalar recombination of the current wet/dry signals and sign-preserving guard. They do not identify a unique faulty upstream component or all vendor final-stage architectures.'))

if __name__=='__main__':
    try:main()
    except BaseException as e:
        dump('EXECUTION-ERROR.json',dict(error=repr(e),traceback=traceback.format_exc()))
        raise
