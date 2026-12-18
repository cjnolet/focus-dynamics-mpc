"""Independent standard-library scalar reconstruction; no DSP/helper/audio imports."""
from pathlib import Path
import datetime,hashlib,json,math,struct
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
f32=lambda x:struct.unpack('f',struct.pack('f',x))[0]
checks=[]
def check(ok,label):
    checks.append(dict(label=label,pass_=bool(ok)))
    assert ok,label
def near(a,b,tol,label):check(abs(a-b)<=tol,label)
def db(po,pi):return 10.*math.log10(po/pi)
def dump(p,v):
    with Path(p).open('x') as h:h.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def analytic(action):
    s=action['statistics_before'];p=action['controls_before'];m=s['blend'];d=1.-m
    A=m*m*s['Pwet'];B=2.*m*d*s['Cross'];C=(d*d-1.)*s['Pdry']
    disc=B*B-4.*A*C;q=-.5*(B+math.copysign(math.sqrt(disc),B));a=C/q if B>=0 else q/A
    scaled=f32(abs(f32(10.*max(-48.,min(0.,p[1])))));lo=math.floor(scaled)
    nearest=lo+1 if abs(scaled-lo-.5)<=480.*2.**-23 else math.floor(scaled+.5)
    threshold=f32(-f32(.1)*nearest) if nearest else 0.
    makeup=0.
    if p[2]:
        x,y=(f32(14.4),f32(3.05)) if p[5]==0 else (f32(2.4),f32(4.14))
        makeup=max(0.,f32(f32(-threshold-x)/y))
    target=max(-30.,min(24.,20.*math.log10(a)-makeup))
    bank=action['bank_before'];at=(target+30.)*64./54.;lo=min(63,int(max(0.,math.floor(at))));eps=1e-6*max(s['Pdry'],1e-30)
    out=target;authority=1
    if not(bank['clip_loss'][lo]<=eps and bank['clip_loss'][lo+1]<=eps):
        authority=None
        for j in range(64):
            low,high=bank['clipped_power'][j:j+2]
            if low<=s['Pdry']<=high and high>low:
                fraction=(s['Pdry']-low)/(high-low);g0=10.**((-30.+54.*j/64.)/20.);g1=10.**((-30.+54.*(j+1)/64.)/20.)
                out=max(-30.,min(24.,20.*math.log10(g0+fraction*(g1-g0))));authority=2;break
        if authority is None:
            lower=abs(bank['clipped_power'][0]-s['Pdry'])<=abs(bank['clipped_power'][-1]-s['Pdry']);authority=3 if lower else 4;out=-30. if lower else 24.
    return dict(analytic_total_gain=a,current_makeup_db=makeup,analytic_manual_db=target,analytic_cell=[lo,lo+1],cell_clip_loss=bank['clip_loss'][lo:lo+2],cutoff=eps,authority=authority,reconstructed_stored_output=f32(out),quadratic_power=A*a*a+B*a+(d*d)*s['Pdry'])

def main():
    plan=read(R/'PLAN-FREEZE.json');result=read(R/'RESULT.json');feas=read(R/'ENDPOINT-FEASIBILITY.json');rows=[];allstreams=[];details=[]
    check(sha(R/'PLAN-FREEZE.json')==read(R/'EXECUTION.json')['plan_sha256'],'execution-plan pin')
    for p,h in plan['pins'].items():check(sha(p)==h,'pin '+p)
    check(len(plan['cases'])==8 and len(feas['programs'])==8,'8 programs')
    check(feas['before_any_click'] and feas['all_endpoints_paired'],'authority sealed and paired')
    for p,h in feas['endpoint_pins'].items():check(sha(p)==h,'endpoint pin '+p)
    input_hashes=set();past_failures={k:[] for k in plan['models']};future_failures={k:[] for k in plan['models']};endpoint_max=0.;parity=0
    for case in plan['cases']:
        row=read(R/'cases'/(case['id']+'.json'));endpoint=read(R/'endpoints'/(case['id']+'.json'));rows.append(row)
        check(case==row['case'],'unchanged case '+case['id']);check(row['paired_preclick_hashes'],'preclick pair '+case['id'])
        check(case['parameter_events'][0]['frame']==240000-case['lead_ms']*48,'lead exact '+case['id'])
        check(case['parameter_events'][0]['frame'] not in [240000,336000,432000],'event before click '+case['id'])
        check(endpoint['all_nonbutton_hashes_paired'],'nonbutton exact '+case['id'])
        for name,model in row['models'].items():
            s=model['stream'];check(len(s['clicks'])==3 and len(model['past'])==3,'three commands '+case['id']+name);input_hashes.add(s['input_raw_sha256'])
            allstreams += [s]+model['past']+list(endpoint['models'][name].values())
            for j,(action,past,future) in enumerate(zip(s['clicks'],model['past'],s['future_windows'])):
                tag=f'{case["id"]}/{name}/{j+1}';p=action['controls_after'];before=action['controls_before'];meter=past['meter'];frame=[240000,336000,432000][j]
                check(action['frame']==frame and past['stop_frame']==frame,'prefix boundary '+tag)
                check(past['constant_output_db']==p[3],'actual chosen constant '+tag)
                check(all(before[k]==p[k] for k in range(12) if k!=3),'only Output '+tag);check(-30<=p[3]<=24 and math.isfinite(p[3]),'legal target '+tag)
                check(action['returned']==p[3] and action['only_Output_changed'] and action['return_matches_stored'],'actual mutation flags '+tag)
                check(past['parity_channel_samples']==frame*2,'CAPI parity samples '+tag);parity+=frame*2
                check(meter['channel_samples']==frame*2,'raw prefix count '+tag)
                err=db(meter['output_ema'],meter['input_ema']);near(err,meter['output_minus_input_db'],1e-13,'raw past dB '+tag)
                check(meter['within_0p1_db']==(abs(err)<=.1),'past gate flag '+tag)
                if abs(err)>.1:past_failures[name].append((case['id'],j+1))
                ferr=db(future['output_sum_squares'],future['input_sum_squares']);near(ferr,future['output_minus_input_db'],1e-13,'future dB '+tag)
                check(future['channel_samples']==96000 and future['bounds_frames']==[[288000,336000],[384000,432000],[480000,528000]][j],'future original window '+tag)
                check(future['within_0p1_db']==(abs(ferr)<=.1),'future flag '+tag)
                if abs(ferr)>.1:future_failures[name].append((case['id'],j+1))
                identity=db(future['output_sum_squares']/96000,meter['output_ema'])-db(future['input_sum_squares']/96000,meter['input_ema'])
                near(ferr-err,identity,1e-12,'future-past exact power identity '+tag)
                powers=[];fpowers=[]
                for out in [-30,24]:
                    ep=endpoint['models'][name][str(out)];em=ep['checkpoints'][j]['meter'];ef=ep['future_windows'][j]
                    near(em['input_ema'],meter['input_ema'],1e-14,'endpoint input identity '+tag+str(out));powers.append(db(em['output_ema'],em['input_ema']));fpowers.append(db(ef['output_sum_squares'],ef['input_sum_squares']))
                check(row['past_bracketed'][j]==(powers[0]<=0<=powers[1]),'past endpoint authority '+tag);check(row['future_bracketed'][j]==(fpowers[0]<=0<=fpowers[1]),'future endpoint authority '+tag)
                if name=='W031_65':
                    a=analytic(action);bank=action['bank_before'];check(a['authority']==bank['authority'],'branch '+tag)
                    near(a['reconstructed_stored_output'],p[3],1e-6,'selected float command '+tag)
                    near(a['quadratic_power']/action['statistics_before']['Pdry'],1.,1e-12,'analytic quadratic root '+tag)
                    bank_endpoint=[]
                    for idx,out in [(0,-30),(64,24)]:
                        ep=endpoint['models'][name][str(out)]['checkpoints'][j]['meter']['output_ema'];difference=abs(ep-bank['clipped_power'][idx]);endpoint_max=max(endpoint_max,difference);bank_endpoint.append(difference);check(difference<1e-7,'history-aware bank endpoint '+tag+str(out))
                    manual=10.**(p[3]/20.);bracket=next((i for i in range(64) if -30.+54.*i/64.<=p[3]<=-30.+54.*(i+1)/64.),63)
                    g0=10.**((-30.+54.*bracket/64.)/20.);g1=10.**((-30.+54.*(bracket+1)/64.)/20.);f=(manual-g0)/(g1-g0)
                    predicted=bank['clipped_power'][bracket]+f*(bank['clipped_power'][bracket+1]-bank['clipped_power'][bracket])
                    details.append(dict(case=case['id'],family=case['family'],lead_ms=case['lead_ms'],click=j+1,selected_output_db=p[3],past_error_db=err,future_error_db=ferr,past_reachable=row['past_bracketed'][j],future_bracketed=row['future_bracketed'][j],**a,bank_endpoint_raw_power_differences=bank_endpoint,interpolated_bank_predicted_error_db=db(predicted,meter['input_ema']),raw_minus_interpolated_bank_db=err-db(predicted,meter['input_ema'])))
    check(len(input_hashes)==1,'same deterministic complete input across all8/models')
    for i,s in enumerate(allstreams):
        tag=str(i);check(s['API_latencies']==[0] and s['all_FP_scopes_restored'] and s['all_audio_finite'],'engineering '+tag)
        check(s['raw_vs_core_input_power_difference']<1e-12 and s['raw_vs_core_output_power_difference']<1e-7,'raw core agreement '+tag)
        check(s['meter']['closed_form_max_power_difference']<1e-12,'independent closed form '+tag)
        check(s['all_CAPI_review_bitexact'] and s['audio_files_written']==s['audio_arrays_retained']==0,'parity/storage '+tag)
        check(s['meter']['input_peak']<.75,'unclipped source bound '+tag)
        check(0<=s['meter']['clipped_ge_0p99']<=s['meter']['clipped_ge_0p989999']<=s['meter']['channel_samples'],'retained clipping counts '+tag)
    check(parity==result['engineering']['compared_channel_samples'],'parity aggregate')
    for name in plan['models']:
        check([(r['case'],r['click']) for r in result['recent_failures'][name]]==past_failures[name],'all past failures reported '+name)
        check([(r['case'],r['click']) for r in result['future_failures'][name]]==future_failures[name],'all future failures reported '+name)
        for j in range(3):
            panel=[r['models'][name]['past'][j]['meter'] for r in rows];reported=result['summaries'][name][j]
            check(reported['recent_passes']==sum(abs(m['output_minus_input_db'])<=.1 for m in panel),'past count '+name+str(j));near(reported['recent_mean_abs_db'],math.fsum(abs(m['output_minus_input_db']) for m in panel)/8,1e-13,'mean '+name+str(j))
    old=read(R/'PRIOR-THRESHOLD-FUTURE-MISSES.json');check(len(old['programs'])==2,'two original threshold diagnostics retained')
    for p in old['programs']:check(sha(p['source'])==p['source_sha256'] and abs(p['W031_future_windows'][0]['output_minus_input_db'])>.1,'old first future miss '+p['id'])
    dump(R/'ANALYTIC-HISTORY-DIAGNOSTIC.json',dict(complete=True,records=details,max_bank_endpoint_raw_power_difference=endpoint_max,interpretation='Bank node powers reproduce constant-manual-Output full-control histories. Analytic branch uses current blend/makeup with mixed historical covariance. Observed mismatches characterize its validity scope, not independent proof of intended user semantics or automatic authorization for a repair.'))
    dump(R/'INDEPENDENT-SCALAR-AUDIT.json',dict(complete=True,all_pass=True,checks=len(checks),standard_library_only=True,DSP_helpers_imported=False,audio_read_or_rendered=False,compared_channel_samples=parity,max_bank_endpoint_raw_power_difference=endpoint_max,past_failure_counts={k:len(v) for k,v in past_failures.items()},future_failure_counts={k:len(v) for k,v in future_failures.items()},pins={str(p):sha(p) for p in [R/'audit.py',R/'PLAN-FREEZE.json',R/'RESULT.json',R/'ANALYTIC-HISTORY-DIAGNOSTIC.json']}))
    print('AUDIT PASS',len(checks),'bank endpoint max',endpoint_max,'past', {k:len(v) for k,v in past_failures.items()})
if __name__=='__main__':main()
