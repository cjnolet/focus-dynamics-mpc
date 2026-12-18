"""W042: exact W031 history-limit diagnostic; scalar-only, no audio files."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,ctypes as ct,datetime,hashlib,json,math,shutil,traceback
import numpy as np

R=Path(__file__).resolve().parent
F=ct.POINTER(ct.c_float);D=ct.POINTER(ct.c_double);U=ct.POINTER(ct.c_uint64)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as h:h.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def verify(pins):
    for p,h in pins.items():assert sha(p)==h,p
def db(po,pi):return 10.*math.log10(po/pi)

def generate(at,n,rate,seed):
    # Integer-counter noise: random access, no state/priming or block dependence.
    idx=np.arange(at,at+n,dtype=np.uint64)
    t=idx.astype(np.float64)/float(rate)
    out=np.empty((n,2),np.float32)
    for c in range(2):
        with np.errstate(over='ignore'):
            z=idx*np.uint64(6364136223846793005)+np.uint64(seed)+np.uint64(c)*np.uint64(1442695040888963407)
            z=(z^(z>>np.uint64(30)))*np.uint64(13787848793156543929)
            z=(z^(z>>np.uint64(27)))*np.uint64(10723151780598845931)
            z=z^(z>>np.uint64(31))
        noise=2.*(((z>>np.uint64(40)).astype(np.float64)+.5)/16777216.)-1.
        if c==0:v=.22*np.sin(2.*np.pi*67.13*t+.13)+.13*np.sin(2.*np.pi*743.27*t+.41)+.055*np.sin(2.*np.pi*5831.19*t+.73)+.025*noise
        else:v=.18*np.sin(2.*np.pi*89.71*t+.31)+.11*np.sin(2.*np.pi*1291.63*t+.61)+.07*np.sin(2.*np.pi*9193.41*t+.97)+.025*noise
        out[:,c]=v
    return out

class Host:
    def __init__(self,model,rate,controls,scope,observer):
        self.lib=q=ct.CDLL(model['library']);self.model=model;self.scope=scope;self.observer=observer
        for name,args,res in [('review_create',[ct.c_float,F],ct.c_void_p),('review_free',[ct.c_void_p],None),('review_set',[ct.c_void_p,F],None),('review_process',[ct.c_void_p,F,F,ct.c_size_t],None),('review_click',[ct.c_void_p],ct.c_float),('review_controls',[ct.c_void_p,F],None),('review_statistics',[ct.c_void_p,D],None),('review_latency',[ct.c_void_p],ct.c_int),('focus_core_new',[ct.c_float],ct.c_void_p),('focus_core_free',[ct.c_void_p],None),('focus_core_process',[ct.c_void_p,F,F,ct.c_size_t,F],None),('focus_core_latency',[ct.c_void_p],ct.c_int)]:
            fn=getattr(q,name);fn.argtypes=args;fn.restype=res
        if model['name']=='W031_65':
            q.review_bank.argtypes=[ct.c_void_p,D];q.review_bank.restype=None
            q.review_authority.argtypes=[ct.c_void_p];q.review_authority.restype=ct.c_int
        values=np.asarray(controls,np.float32);self.h=q.review_create(rate,values.ctypes.data_as(F));assert self.h
        self.fp_calls=0
    def note(self,s):
        assert s[0]==s[2] and s[1]==(s[0]|(1<<24));self.fp_calls+=1
    def process(self,l,r,n):
        s=(ct.c_uint64*3)();self.scope.w023_fz_process(ct.cast(self.lib.review_process,ct.c_void_p),self.h,l.ctypes.data_as(F),r.ctypes.data_as(F),n,s);self.note(s)
    def capi(self,h,l,r,n,v):
        s=(ct.c_uint64*3)();self.observer.w028_process(ct.cast(self.lib.focus_core_process,ct.c_void_p),h,l.ctypes.data_as(F),r.ctypes.data_as(F),n,v.ctypes.data_as(F),s);self.note(s)
    def controls(self):
        v=np.empty(12,np.float32);self.lib.review_controls(self.h,v.ctypes.data_as(F));return v
    def set(self,v):self.lib.review_set(self.h,np.asarray(v,np.float32).ctypes.data_as(F))
    def stats(self):
        v=np.empty(6,np.float64);self.lib.review_statistics(self.h,v.ctypes.data_as(D));return dict(zip(['Pdry','Poutput','Pwet','Cross','blend','gain'],v.tolist()))
    def click(self):
        s=(ct.c_uint64*3)();v=self.scope.w023_fz_click(ct.cast(self.lib.review_click,ct.c_void_p),self.h,s);self.note(s);return v
    def bank(self):
        if self.model['name']!='W031_65':return None
        v=np.empty(260,np.float64);self.lib.review_bank(self.h,v.ctypes.data_as(D));return dict(authority=int(self.lib.review_authority(self.h)),virtual_gain=v[:65].tolist(),clipped_power=v[65:130].tolist(),clip_loss=v[130:195].tolist(),gain_target=v[195:].tolist())
    def close(self):self.lib.review_free(self.h)

class Meter:
    def __init__(self,library,rate):
        self.lib=library;self.alpha=1.-math.exp(-1./(rate*.300));self.s=np.zeros(4,np.float64);self.c=np.zeros(3,np.uint64)
        self.closed=np.zeros(2,np.float64);self.max_difference=0.;self.peak=0.;self.input_peak=0.
    def add(self,x,y):
        n=len(x);self.lib.w042_meter(x.ctypes.data_as(F),y.ctypes.data_as(F),n,self.alpha,self.s.ctypes.data_as(D),self.c.ctypes.data_as(U))
        # Separate closed-form block EMA, no core/reducer import.
        weights=self.alpha*np.power(1.-self.alpha,np.arange(n-1,-1,-1,dtype=np.float64))
        for k,a in enumerate([x,y]):
            a=a.astype(np.float64);power=.5*(a[:,0]*a[:,0]+a[:,1]*a[:,1])
            self.closed[k]=((1.-self.alpha)**n)*self.closed[k]+float(np.dot(weights,power))
        self.max_difference=max(self.max_difference,float(np.max(np.abs(self.closed-self.s[:2]))))
        self.peak=max(self.peak,float(np.max(np.abs(y))));self.input_peak=max(self.input_peak,float(np.max(np.abs(x))))
    def result(self):
        return dict(input_ema=float(self.s[0]),output_ema=float(self.s[1]),input_sum_squares=float(self.s[2]),output_sum_squares=float(self.s[3]),channel_samples=int(self.c[0]),clipped_ge_0p989999=int(self.c[1]),clipped_ge_0p99=int(self.c[2]),output_peak=self.peak,input_peak=self.input_peak,output_minus_input_db=db(self.s[1],self.s[0]),within_0p1_db=abs(db(self.s[1],self.s[0]))<=.1,closed_form_max_power_difference=self.max_difference)

def window(rate,a,z):return dict(bounds_frames=[int(a*rate),int(z*rate)],input_sum_squares=0.,output_sum_squares=0.,channel_samples=0,clipped_ge_0p989999=0,clipped_ge_0p99=0,output_peak=0.)
def add_window(w,x,y,at):
    lo,hi=max(at,w['bounds_frames'][0]),min(at+len(x),w['bounds_frames'][1])
    if lo>=hi:return
    xx=x[lo-at:hi-at].astype(np.float64);yy=y[lo-at:hi-at].astype(np.float64)
    w['input_sum_squares']+=float(np.sum(xx*xx));w['output_sum_squares']+=float(np.sum(yy*yy));w['channel_samples']+=int(yy.size)
    w['clipped_ge_0p989999']+=int(np.count_nonzero(np.abs(yy)>=.989999));w['clipped_ge_0p99']+=int(np.count_nonzero(np.abs(yy)>=.99));w['output_peak']=max(w['output_peak'],float(np.max(np.abs(yy))))
def finish_window(w):
    out=dict(w);out['output_minus_input_db']=db(w['output_sum_squares'],w['input_sum_squares']);out['within_0p1_db']=abs(out['output_minus_input_db'])<=.1;return out

def stream(model,case,scope,observer,meterlib,constant_output=None,stop=None,click=False,parity=False):
    rate=case['rate'];stop=case['frames'] if stop is None else stop
    controls=np.asarray(case['controls'],np.float32)
    if constant_output is not None:controls[3]=constant_output
    h=Host(model,rate,controls,scope,observer);capih=h.lib.focus_core_new(rate) if parity else None
    assert not parity or capih
    meter=Meter(meterlib,rate);actions=[];checkpoints=[];allhash=hashlib.sha256();prefixhash=hashlib.sha256();inhash=hashlib.sha256();lat=set();parity_samples=0
    events={e['frame']:e['changes'] for e in case['parameter_events']}
    clicks=[5*rate,7*rate,9*rate];bounds=sorted(set([0,stop]+[n for n in clicks+list(events) if 0<n<stop]))
    windows=[window(rate,a,z) for a,z in [[4,5],[6,7],[8,9],[10,11]] if z*rate<=stop]
    l=np.empty(128,np.float32);r=np.empty(128,np.float32);y=np.empty((128,2),np.float32);pl=np.empty(128,np.float32);pr=np.empty(128,np.float32)
    try:
        for start,end in zip(bounds,bounds[1:]):
            if start in events:
                controls=h.controls()
                for k,v in events[start].items():controls[int(k)]=v
                if constant_output is not None:assert controls[3]==np.float32(constant_output)
                h.set(controls)
            if start in clicks and click:
                before=h.controls();stats=h.stats();bank=h.bank();returned=h.click();after=h.controls();controls=after.copy();other=np.arange(12)!=3
                actions.append(dict(click=len(actions)+1,frame=start,controls_before=before.tolist(),controls_after=after.tolist(),statistics_before=stats,bank_before=bank,returned=float(returned),only_Output_changed=bool(np.array_equal(before[other].view(np.uint32),after[other].view(np.uint32))),selected_output_finite_legal=bool(np.isfinite(after[3]) and -30<=after[3]<=24),return_matches_stored=bool(np.float32(returned).view(np.uint32)==after[3].view(np.uint32))))
            lat.add(int(h.lib.review_latency(h.h)))
            if parity:lat.add(int(h.lib.focus_core_latency(capih)))
            for at in range(start,end,128):
                n=min(128,end-at);x=generate(at,n,rate,case['seed']);inhash.update(x.tobytes());l[:n]=x[:,0];r[:n]=x[:,1]
                h.process(l,r,n);y[:n,0]=l[:n];y[:n,1]=r[:n];yy=y[:n];assert np.isfinite(yy).all()
                if parity:
                    pl[:n]=x[:,0];pr[:n]=x[:,1];h.capi(capih,pl,pr,n,controls)
                    assert np.array_equal(l[:n].view(np.uint32),pl[:n].view(np.uint32)) and np.array_equal(r[:n].view(np.uint32),pr[:n].view(np.uint32)),(case['id'],model['name'],at)
                    parity_samples+=2*n
                allhash.update(yy.tobytes())
                if at<5*rate:prefixhash.update(yy[:min(n,5*rate-at)].tobytes())
                meter.add(x,yy)
                for w in windows:add_window(w,x,yy,at)
            if end in clicks:checkpoints.append(dict(frame=end,meter=meter.result(),statistics=h.stats()))
        stats=h.stats();mr=meter.result()
        return dict(controls_initial=case['controls'],constant_output_db=constant_output,stop_frame=stop,clicks=actions,checkpoints=checkpoints,future_windows=[finish_window(w) for w in windows if w['bounds_frames'][0]>=6*rate],warm_window=next((finish_window(w) for w in windows if w['bounds_frames'][0]==4*rate),None),meter=mr,core_final_statistics=stats,raw_vs_core_input_power_difference=abs(mr['input_ema']-stats['Pdry']),raw_vs_core_output_power_difference=abs(mr['output_ema']-stats['Poutput']),input_raw_sha256=inhash.hexdigest(),output_raw_sha256=allhash.hexdigest(),preclick_output_raw_sha256=prefixhash.hexdigest(),parity_channel_samples=parity_samples,all_CAPI_review_bitexact=True,API_latencies=sorted(lat),all_FP_scopes_restored=True,FP_scope_calls=h.fp_calls,all_audio_finite=True,audio_files_written=0,audio_arrays_retained=0)
    finally:
        if capih:h.lib.focus_core_free(capih)
        h.close()

def connect(plan):
    scope=ct.CDLL(plan['scope']);scope.w023_fz_process.argtypes=[ct.c_void_p,ct.c_void_p,F,F,ct.c_size_t,U];scope.w023_fz_process.restype=None;scope.w023_fz_click.argtypes=[ct.c_void_p,ct.c_void_p,U];scope.w023_fz_click.restype=ct.c_float
    obs=ct.CDLL(plan['observer']);obs.w028_process.argtypes=[ct.c_void_p,ct.c_void_p,F,F,ct.c_size_t,F,U];obs.w028_process.restype=None
    meter=ct.CDLL(str(R/'meter.dylib'));meter.w042_meter.argtypes=[F,F,ct.c_size_t,ct.c_double,D,U];meter.w042_meter.restype=None
    return scope,obs,meter

def synthetic(meterlib):
    x=np.asarray([[2.,-2.]]*5+[[.5,-.5]]*7,np.float32);y=np.clip(x,-.99,.99).astype(np.float32);m=Meter(meterlib,48000);m.add(x,y);a=m.alpha;n=len(x)
    want=[math.fsum(a*((1.-a)**(n-1-i))*.5*math.fsum(float(v)**2 for v in samples[i]) for i in range(n)) for samples in [x,y]]
    return dict(meter=m.result(),closed_form_input=want[0],closed_form_output=want[1],max_difference=max(abs(want[k]-m.s[k]) for k in range(2)),expected_clip_count10=int(m.c[1])==10,all_pass=max(abs(want[k]-m.s[k]) for k in range(2))<1e-15 and int(m.c[1])==10)

def summarize(rows):
    summaries={};failures={};future_failures={};losses=[]
    for name in ['E056_ratio','W031_65']:
        allchecks=[r['models'][name]['past'][j] for r in rows for j in range(3)]
        summaries[name]=[dict(click=j+1,cases=len(rows),recent_passes=sum(r['models'][name]['past'][j]['meter']['within_0p1_db'] for r in rows),recent_reachable=sum(r['past_bracketed'][j] for r in rows),recent_max_abs_db=max(abs(r['models'][name]['past'][j]['meter']['output_minus_input_db']) for r in rows),recent_mean_abs_db=math.fsum(abs(r['models'][name]['past'][j]['meter']['output_minus_input_db']) for r in rows)/len(rows),future_passes=sum(r['models'][name]['stream']['future_windows'][j]['within_0p1_db'] for r in rows),future_bracketed=sum(r['future_bracketed'][j] for r in rows),future_mean_abs_db=math.fsum(abs(r['models'][name]['stream']['future_windows'][j]['output_minus_input_db']) for r in rows)/len(rows),future_clipped_ge_0p989999=sum(r['models'][name]['stream']['future_windows'][j]['clipped_ge_0p989999'] for r in rows)) for j in range(3)]
        failures[name]=[dict(case=r['id'],click=j+1,past_db=r['models'][name]['past'][j]['meter']['output_minus_input_db'],reachable=r['past_bracketed'][j],future_db=r['models'][name]['stream']['future_windows'][j]['output_minus_input_db']) for r in rows for j in range(3) if not r['models'][name]['past'][j]['meter']['within_0p1_db']]
        future_failures[name]=[dict(case=r['id'],click=j+1,future_db=r['models'][name]['stream']['future_windows'][j]['output_minus_input_db'],reachable=r['future_bracketed'][j]) for r in rows for j in range(3) if not r['models'][name]['stream']['future_windows'][j]['within_0p1_db']]
    for r in rows:
        for j in range(3):
            for domain in ['past','future']:
                old=r['models']['E056_ratio']['past'][j]['meter'] if domain=='past' else r['models']['E056_ratio']['stream']['future_windows'][j]
                new=r['models']['W031_65']['past'][j]['meter'] if domain=='past' else r['models']['W031_65']['stream']['future_windows'][j]
                if old['within_0p1_db'] and not new['within_0p1_db']:losses.append(dict(case=r['id'],click=j+1,domain=domain,baseline_db=old['output_minus_input_db'],candidate_db=new['output_minus_input_db']))
    gates=dict(complete8=len(rows)==8,all24_reachable_past_candidate_within_0p1_db=all(not r['past_bracketed'][j] or r['models']['W031_65']['past'][j]['meter']['within_0p1_db'] for r in rows for j in range(3)),all16_reachable_first_third_candidate_within_0p1_db=all(not r['past_bracketed'][j] or r['models']['W031_65']['past'][j]['meter']['within_0p1_db'] for r in rows for j in [0,2]),no_reachable_E056_past_pass_lost=not any(x['domain']=='past' for x in losses))
    return dict(gates=gates,summaries=summaries,recent_failures=failures,future_failures=future_failures,all_E056_pass_losses=losses)

def main():
    ast.parse(Path(__file__).read_text());plan=read(R/'PLAN-FREEZE.json');verify(plan['pins']);assert shutil.disk_usage(R).free>4*1024**3
    dump(R/'EXECUTION.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan_sha256=sha(R/'PLAN-FREEZE.json'),before_any_output=True))
    scope,obs,meter=connect(plan);syn=synthetic(meter);dump(R/'SYNTHETIC-RESULT.json',syn);assert syn['all_pass']
    endpoints=[]
    for case in plan['cases']:
        path=R/'endpoints'/(case['id']+'.json')
        if path.exists():row=read(path)
        else:
            models={name:{str(int(output)):stream(model,case,scope,obs,meter,constant_output=output) for output in [-30.,24.]} for name,model in plan['models'].items()}
            row=dict(id=case['id'],models=models,all_nonbutton_hashes_paired=all(models['E056_ratio'][str(output)]['output_raw_sha256']==models['W031_65'][str(output)]['output_raw_sha256'] for output in [-30,24]))
            dump(path,row)
        endpoints.append(row);print('ENDPOINTS',case['id'],flush=True)
    feasibility=[]
    for row in endpoints:
        values=row['models']['W031_65'];past=[];future=[]
        for j in range(3):
            pp=[values[str(o)]['checkpoints'][j]['meter']['output_minus_input_db'] for o in [-30,24]];ff=[values[str(o)]['future_windows'][j]['output_minus_input_db'] for o in [-30,24]]
            past.append(dict(click=j+1,endpoint_errors_db=pp,bracketed=pp[0]<=0<=pp[1]));future.append(dict(click=j+1,endpoint_errors_db=ff,bracketed=ff[0]<=0<=ff[1]))
        feasibility.append(dict(id=row['id'],past=past,future=future))
    dump(R/'ENDPOINT-FEASIBILITY.json',dict(before_any_click=True,programs=feasibility,all_endpoints_paired=all(e['all_nonbutton_hashes_paired'] for e in endpoints),endpoint_pins={str(p):sha(p) for p in sorted((R/'endpoints').glob('*.json'))}))
    rows=[]
    for case,endpoint,authority in zip(plan['cases'],endpoints,feasibility):
        assert shutil.disk_usage(R).free>4*1024**3;path=R/'cases'/(case['id']+'.json')
        if path.exists():row=read(path)
        else:
            models={}
            for name,model in plan['models'].items():
                actual=stream(model,case,scope,obs,meter,click=True)
                past=[stream(model,case,scope,obs,meter,constant_output=a['controls_after'][3],stop=a['frame'],parity=True) for a in actual['clicks']]
                models[name]=dict(stream=actual,past=past)
            row=dict(id=case['id'],case=case,models=models,past_bracketed=[a['bracketed'] for a in authority['past']],future_bracketed=[a['bracketed'] for a in authority['future']],paired_preclick_hashes=models['E056_ratio']['stream']['preclick_output_raw_sha256']==models['W031_65']['stream']['preclick_output_raw_sha256'],casewise_scratch_only=True)
            dump(path,row)
        rows.append(row);print('CASE',case['id'],{name:[p['meter']['output_minus_input_db'] for p in data['past']] for name,data in row['models'].items()},flush=True)
    result=summarize(rows);verify(plan['pins'])
    streams=[s for row in rows for d in row['models'].values() for s in [d['stream']]+d['past']]+[s for row in endpoints for d in row['models'].values() for s in d.values()]
    engineering=dict(all_only_Output=all(a['only_Output_changed'] and a['selected_output_finite_legal'] and a['return_matches_stored'] for row in rows for d in row['models'].values() for a in d['stream']['clicks']),all_raw_closed_form_EMAs_agree=all(s['meter']['closed_form_max_power_difference']<1e-12 for s in streams),all_raw_core_powers_agree=all(s['raw_vs_core_input_power_difference']<1e-12 and s['raw_vs_core_output_power_difference']<1e-7 for s in streams),all_past_CAPI_review_bitexact=all(s['all_CAPI_review_bitexact'] for s in streams),compared_channel_samples=sum(s['parity_channel_samples'] for s in streams),all_API_latency0=all(s['API_latencies']==[0] for s in streams),all_FP_restored=all(s['all_FP_scopes_restored'] for s in streams),all_endpoint_nonbutton_hashes_paired=all(e['all_nonbutton_hashes_paired'] for e in endpoints),all_preclick_paired=all(r['paired_preclick_hashes'] for r in rows),all_inputs_bounded_unclipped=all(s['meter']['input_peak']<.75 for s in streams),all_audio_finite=True,all_scratch_audio_discarded=True,audio_files_written=0,audio_arrays_retained=0)
    failure=not result['gates']['all24_reachable_past_candidate_within_0p1_db']
    dump(R/'RESULT.json',dict(complete=True,worker='W042',verdict='CONTROL_HISTORY_SCOPE_LIMIT_FOUND' if failure else 'FROZEN_CONTROL_HISTORY_PANEL_PASSES',scientific_hypothesis_failed=failure,setup_failure=False,partial_coverage=False,development_eligible=False,true_acceptance=False,model_changed=False,engineering=engineering,**result,coverage=dict(cases=8,models=2,endpoint_streams=32,button_streams=16,selected_command_past_streams=48,CAPI_independent_past_streams=48,selected_commands=48),limits=['No automatic implementation-bug/repair conclusion: user semantic proof required.','Future objective separate; prior two changing-Threshold first-future misses retained.','No vendor/IDX/reference loads, source edits, Git/device/UI deployment, full sonic or audible identity claim.'],frozen_pins_unchanged=True,new_reference_calls=0))
    print('DONE',result['gates'],engineering,flush=True)
if __name__=='__main__':
    try:main()
    except BaseException as e:
        p=R/'EXECUTION-ERROR.json'
        if not p.exists():dump(p,dict(error=repr(e),traceback=traceback.format_exc()))
        raise
