"""W082 casewise core/mock engineering. Never calls the reference host."""
from pathlib import Path
import ast, importlib.util, math, shutil, sys
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('_w082_protocol',Path(__file__).with_name('protocol.py'))
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
np=P.np

def recovery(x,rate):
    # A fixed causal zero-latency gain-recovery limiter. Never fitted to IDX.
    g=1.; k=1-math.exp(-1/(rate*.050));y=np.empty_like(x)
    for n in range(len(x)):
        target=min(1.,.99/max(float(np.max(np.abs(x[n]))),1e-30))
        g=min(target,g+(1-g)*k)
        y[n]=np.clip(x[n].astype(float)*g,-.99,.99).astype(np.float32)
    return y

def main():
    P.verify();assert shutil.disk_usage(P.R).free>=4*1024**3
    host=P.module(P.HOST,'_w082_core_host')
    scope=P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py','_w082_scope')
    Core=scope.make_scoped_core(host.Core,P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    cs=P.read(P.R/'CAPTURE-PROPOSAL.json')['cases'];core_rows={};pos_rows={};neg_rows={}
    calls=samples=0;input_hashes={}
    for i in (0,2):
        xs=[];ys=[];positive=[];negative=[]
        for c in cs[i:i+2]:
            x=P.generate(c);digest=P.hashlib.sha256(x.tobytes()).hexdigest()
            assert digest==c['input_raw_sha256'];input_hashes[c['name']]=digest
            with Core(P.W/'libcurrent-main.dylib',c['rate']) as core:
                assert core.latency==0;y=np.empty_like(x)
                for n in range(0,len(x),128):
                    y[n:n+128]=core.process(x[n:n+128],c['actual_exposed_core_controls'][0]);assert core.latency==0
                calls+=core.scope_calls
            xs.append(x);ys.append(y);samples+=y.size
            positive.append(np.clip(x.astype(float),-.99,.99).astype(np.float32))
            negative.append(recovery(x,c['rate']))
        key=str(cs[i]['rate'])
        core_rows[key]=P.pair_score(cs[i],cs[i+1],*xs,*ys)
        pos_rows[key]=P.pair_score(cs[i],cs[i+1],*xs,*positive)
        neg_rows[key]=P.pair_score(cs[i],cs[i+1],*xs,*negative)
        del xs,ys,positive,negative,x,y
    assert P.verdict(core_rows)['status']=='NO_POSTCONTEXT_MEMORY_DETECTED_WITHIN_FIXED_BUDGET'
    assert P.verdict(core_rows)['exact_hardclip_full_waveform_supported']
    assert P.verdict(pos_rows)['status']=='NO_POSTCONTEXT_MEMORY_DETECTED_WITHIN_FIXED_BUDGET'
    assert P.verdict(pos_rows)['exact_hardclip_full_waveform_supported']
    assert P.verdict(neg_rows)['status']=='REJECT_MEMORYLESS_NEUTRAL_SIDE_BOTH_RATES'
    # Test the metadata reducer, including preflight and event records, without a plugin.
    c=cs[0];rb={k:dict(normalized_requested=v,normalized_readback=v) for k,v in c['expected_normalized_readbacks'][0].items()}
    h=dict(complete=True,component='IDX LIVE Intelligent Dynamics Stereo',
        preflight=[dict(name=c['name'],readbacks=[{k:dict(v) for k,v in rb.items()}])],
        cases=[dict(name=c['name'],rate=c['rate'],frames=c['frames'],reported_latency_samples=0,
            events=[dict(frame=0,reported_latency_before_segment=0,reported_latency_after_segment=0,readbacks=rb)])])
    P.check_host_case(c,h)
    h['cases'][0]['events'][0]['readbacks']['mix']['normalized_readback']=.5
    rejected=False
    try:P.check_host_case(c,h)
    except AssertionError:rejected=True
    assert rejected
    P.verify()
    P.dump(P.R/'ENGINEERING.json',dict(complete=True,worker='W082',all_pass=True,
        current_core=core_rows,memoryless_positive=pos_rows,recovery50ms_negative=neg_rows,
        core_verdict=P.verdict(core_rows),positive_verdict=P.verdict(pos_rows),negative_verdict=P.verdict(neg_rows),
        all_full_waveforms_scored=True,all_core_API_latencies_zero=True,all_first_signal_onsets_zero=True,
        core_streams=4,core_channel_samples=samples,scoped_calls=calls,wrong_control_readback_rejected=True,
        input_hashes=input_hashes,saved_audio=0,worker_vendor_loads=0))
    print('W082_ENGINEERING_PASS',samples,calls,flush=True)
if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
