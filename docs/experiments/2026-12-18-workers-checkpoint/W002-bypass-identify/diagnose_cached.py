"""Fixed cached Bypass-only mechanism diagnosis. Never loads Waves or retains audio."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,importlib.util,json,math
import numpy as np

R=Path(__file__).resolve().parent;B=R.parent;M=B.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
OLD=M/'parallel20d';CORE=OLD/'root-clean-candidate/libclean.dylib'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def metric(a,r):
    a,r=a.astype(float),r.astype(float);d=a-r
    nr=float(np.linalg.norm(r));e=float(np.linalg.norm(d));rr=e/max(nr,1e-20);pk=float(np.max(abs(d)))
    return dict(relative_rms=rr,absolute_rms=float(np.sqrt(np.mean(d*d))),peak_error=pk,
                strict=rr<=1e-4 and pk<=1e-4,reference_zero_energy=nr==0.,relative_rms_defined=nr>0.)
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    spec=importlib.util.spec_from_file_location('_w002_core',plan['host'])
    H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
    results=[]
    for c in plan['cases']:
        x=np.load(c['input']);ref=np.load(c['reference']);current=np.load(c['current_prediction'])
        assert x.shape==ref.shape==current.shape and np.isfinite(x).all() and np.isfinite(ref).all() and np.isfinite(current).all()
        chunks=[];lat=[]
        with H.Core(CORE,c['rate']) as h:
            assert h.latency==0
            for j,(start,stop,p) in enumerate(zip(c['bounds'],c['bounds'][1:],c['controls'])):
                active=dict(p);active['bypass']=False
                for at in range(start,stop,128):chunks.append(h.process(x[at:min(at+128,stop)],active))
                lat.append(dict(frame=start,after=h.latency));assert h.latency==0
        active=np.concatenate(chunks);assert np.isfinite(active).all()
        blend=np.empty(len(x),float);state=1.
        for start,stop,p in zip(c['bounds'],c['bounds'][1:],c['controls']):
            target=0. if p['bypass'] else float(p['mix'])*.01
            alpha=1.-math.exp(-1./(c['rate']*(.010 if p['bypass'] else .020)))
            for at in range(start,stop):state+=(target-state)*alpha;blend[at]=state
        xd=x.astype(float);ad=active.astype(float);rd=ref.astype(float)
        unclipped=np.max(np.stack([abs(xd),abs(ad),abs(rd)]),axis=(0,2))<.98
        predicted=np.clip(xd+blend[:,None]*(ad-xd),-.99,.99)
        algebra=metric(predicted[unclipped],current[unclipped])
        A=ad-xd;Q=rd-xd
        na=np.linalg.norm(A,axis=1);nq=np.linalg.norm(Q,axis=1)
        valid=unclipped&(na>1e-5)&(nq>1e-5)
        determinant=Q[:,0]*A[:,1]-Q[:,1]*A[:,0]
        angle=np.zeros(len(x));angle[valid]=abs(determinant[valid])/(na[valid]*nq[valid])
        # Prospective float-rounding allowance; never alters full waveform gates.
        scale=np.max(np.stack([abs(xd),abs(ad),abs(rd)]),axis=(0,2))
        tolerance=np.full(len(x),1e-4)
        tolerance[valid]+=8.*np.finfo(np.float32).eps*scale[valid]*(na[valid]+nq[valid])/(na[valid]*nq[valid])
        violations=valid&(angle>tolerance)
        first=c['bounds'][1];a=first-round(.1*c['rate']);z=first
        pre=metric(current[a:z],ref[a:z])
        windows=[]
        for j,(start,stop,p) in enumerate(zip(c['bounds'],c['bounds'][1:],c['controls'])):
            w=dict(segment=j,bounds=[start,stop],bypass=p['bypass'],current_reference=metric(current[start:stop],ref[start:stop]),
                   collinearity_valid_frames=int(np.count_nonzero(valid[start:stop])),
                   collinearity_violating_frames=int(np.count_nonzero(violations[start:stop])))
            if p['bypass']:
                tail=max(start,stop-round(.1*c['rate']));dry=np.clip(x[tail:stop],-.99,.99)
                w['late_bypassed_bounds']=[tail,stop];w['reference_vs_dry']=metric(ref[tail:stop],dry);w['current_vs_dry']=metric(current[tail:stop],dry)
            windows.append(w)
        counts={label:{str(t):int(np.count_nonzero((abs(y.astype(float))>=t)&(abs(rd)<.9))) for t in [.989999,.99]} for label,y in [('current',current),('always_active_counterfactual',active)]}
        results.append(dict(name=c['name'],rate=c['rate'],frames=len(x),full_current_reference=metric(current,ref),
             pre_first_bypass_last100ms=dict(bounds=[a,z],metric=pre),
             current_crossfade_algebra=dict(metric=algebra,frames=int(np.count_nonzero(unclipped)),pass_abs_tolerance=algebra['peak_error']<=2e-7),
             collinearity=dict(total_frames=len(x),valid_frames=int(np.count_nonzero(valid)),excluded_frames=int(np.count_nonzero(~valid)),
               normalized_determinant_max=float(np.max(angle[valid])) if np.any(valid) else None,
               normalized_determinant_mean=float(np.mean(angle[valid])) if np.any(valid) else None,
               raw_above1e4_frames=int(np.count_nonzero(valid&(angle>1e-4))),rounding_guarded_violating_frames=int(np.count_nonzero(violations)),
               conditioning='finite and unclipped <.98; norms(A),norms(R)>1e-5',
               rounding_guard='1e-4+8*float32eps*peak*(normA+normR)/(normA*normR)'),
             bypass_only_explanation_rejected=(not pre['strict']) or bool(np.any(violations)),segments=windows,
             clipping_counts=counts,always_active_output_raw_sha256=hashlib.sha256(active.tobytes()).hexdigest(),
             counterfactual_api_latency=lat,counterfactual_audio_retained=False))
        del x,ref,current,active,chunks
    for p,h in plan['pins'].items():assert sha(p)==h,p
    dump('CACHED-RESULT.json',dict(complete=True,primary_hypothesis='Current active Bypass discrepancy can be explained solely by a different common scalar Bypass blend with correct wet processing.',
         hypothesis_supported=not any(x['bypass_only_explanation_rejected'] for x in results),cases=results,new_reference_calls=0,
         counterfactual_core_streams=2,added_audio_fifo=0,source_changes=0,
         interpretation='A rejection does not prove the current Bypass law exact. It shows active programs alone cannot isolate a Bypass correction. Pure-SIDE reference identification remains proposed.'))
    print(json.dumps({r['name']:dict(rejected=r['bypass_only_explanation_rejected'],pre100msRR=r['pre_first_bypass_last100ms']['metric']['relative_rms'],determinant_violations=r['collinearity']['rounding_guarded_violating_frames']) for r in results}))
if __name__=='__main__':main()
