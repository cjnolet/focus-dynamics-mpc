"""Independent numerical reducer validation; no FOCUS or audio rendering."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ctypes as ct,datetime,hashlib,json,math,subprocess
from decimal import Decimal,localcontext
import numpy as np

R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
D=Decimal.from_float
u=Decimal(2)**-53
guard=Decimal('1e-70')
def gamma(k):return Decimal(k)*u/(1-Decimal(k)*u)

def bound_constants(a,P,maxblock):
    ad=D(a);q=1-ad
    d=u+(1+u)*gamma(2)*ad;c=d/ad
    assert c<1
    S=P/(1-c)
    raw_steady=c*S
    coeff={n:gamma(2*n+16) for n in range(1,maxblock+1)}
    qn={n:q**n for n in range(1,maxblock+1)}
    closed_S=Decimal(0)
    for n in coeff:
        k=coeff[n];beta=qn[n]
        assert (1+k)*beta<1
        closed_S=max(closed_S,(1+k)*(1-beta)*P/(1-(1+k)*beta))
    return dict(raw_steady=raw_steady,S=S,closed_S=closed_S,coeff=coeff,qn=qn,
                closed_steady=max(coeff[n]*closed_S/(1-qn[n]) for n in coeff))

def power88():return float(np.float32(.88))**2
def pieces(family,rate,frames):
    p=power88()
    if family=='dc88':return [(0,frames,p)]
    if family=='dc99':return [(0,frames,float(np.float32(.99))**2)]
    if family=='step88':
        return [(0,rate//2,0.),(rate//2,2*rate,p),(2*rate,frames,p/4)]
    if family=='impulse':return [(0,1,1.),(1,frames,0.)]
    raise ValueError(family)

def ideal(segments,N,a):
    state=Decimal(0);q=1-D(a)
    for lo,hi,p in segments:
        n=min(hi,N)-lo
        if n>0:state=D(p)+(state-D(p))*q**n
        if hi>=N:break
    return state

def certificates(rate):
    a=1.-math.exp(-1./(rate*.300));q=1.-a;ad=D(a);qd=1-ad
    assert D(q)==qd,'q exactness certificate'
    exponents=np.arange(513,dtype=np.float64)
    powers=np.power(q,exponents)
    weights=a*powers
    maxima=dict(numpy_power=Decimal(0),python_power=Decimal(0),weighted_numpy_power=Decimal(0))
    for k in range(513):
        exact=qd**k
        maxima['numpy_power']=max(maxima['numpy_power'],abs(D(float(powers[k]))/exact-1))
        maxima['python_power']=max(maxima['python_power'],abs(D(q**k)/exact-1))
        maxima['weighted_numpy_power']=max(maxima['weighted_numpy_power'],abs(D(float(weights[k]))/(ad*exact)-1))
    physical=1-(-1/(Decimal(rate)*Decimal('.300'))).exp()
    delta=abs(ad-physical)
    assert max(maxima.values())<=8*u
    assert delta<=4*u
    return a,dict(rate=rate,alpha=a,q_exact_subtraction=True,power_relative_error_limit=float(8*u),
        maxima={k:float(v) for k,v in maxima.items()},physical_alpha_absolute_error=float(delta),
        physical_alpha_limit=float(4*u),all_pass=True)

def one_stream(ema,rate,block,family,a):
    stop=11*rate
    checkpoints=sorted(set([1,2,37,127,128,129,int(.3*rate),rate,5*rate,7*rate,9*rate,stop]))
    segments=pieces(family,rate,stop)
    P=max(D(z[2]) for z in segments)
    bc=bound_constants(a,P,block)
    bounds=sorted(set([0,stop]+checkpoints+[z[0] for z in segments]+[z[1] for z in segments]))
    raw=closed=0.;bound_closed=Decimal(0);rows=[];idx=0;at=0
    q=1.-a;cache={}
    for end in bounds[1:]:
        while at<end:
            while at>=segments[idx][1]:idx+=1
            power=segments[idx][2]
            n=min(block,end-at)
            raw=ema(raw,power,a,n)
            key=n,power
            if key not in cache:
                weights=a*np.power(q,np.arange(n-1,-1,-1,dtype=np.float64))
                cache[key]=(q**n,float(np.dot(weights,np.full(n,power,np.float64))))
            beta,weighted=cache[key]
            closed=beta*closed+weighted
            bound_closed=bc['qn'][n]*bound_closed+bc['coeff'][n]*max(bc['closed_S'],P)
            at+=n
        if end in checkpoints:
            target=ideal(segments,end,a)
            raw_error=abs(D(raw)-target);closed_error=abs(D(closed)-target)
            raw_bound=bc['raw_steady']*(1-(1-D(a))**end)+guard
            cb=bound_closed+guard
            ok=raw_error<=raw_bound and closed_error<=cb and abs(D(raw)-D(closed))<=raw_bound+cb
            rows.append(dict(frame=end,raw=raw,closed=closed,exact_decimal=str(target),
                raw_error=float(raw_error),closed_error=float(closed_error),raw_vs_closed=float(abs(D(raw)-D(closed))),
                raw_bound=float(raw_bound),closed_bound=float(cb),triangle_bound=float(raw_bound+cb),all_pass=bool(ok)))
    return dict(rate=rate,block=block,family=family,checkpoints=rows,all_pass=all(z['all_pass'] for z in rows))

def negatives(ema,rate,a):
    n=int(.3*rate);p=power88();bc=bound_constants(a,D(p),128)
    target=D(p)*(1-(1-D(a))**n)
    # Same bound as an ordinary stream; deliberately wrong code has no allowance.
    budget=bc['raw_steady']*(1-(1-D(a))**n)+guard
    rows=[]
    for name,aa,nn in [('alpha_times_1p0000001',a*(1+1e-7),n),('missing_one_update',a,n-1),('extra_one_update',a,n+1)]:
        actual=ema(0.,p,aa,nn);error=abs(D(actual)-target)
        rows.append(dict(rate=rate,defect=name,frame=n,error=float(error),bound=float(budget),detected=error>budget))
    return rows

def main():
    with localcontext() as context:
        context.prec=90
        plan=read(R/'PLAN-FREEZE.json')
        for p,h in plan['pins'].items():assert sha(p)==h,p
        cmd=['clang++','-O2','-std=c++17','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-ffp-contract=off','-shared','-fPIC',str(R/'reducer.cpp'),'-o',str(R/'reducer.dylib')]
        built=subprocess.run(cmd,capture_output=True,text=True)
        dump(R/'BUILD-v2.json',dict(command=cmd,exit_code=built.returncode,stdout=built.stdout,stderr=built.stderr))
        built.check_returncode()
        lib=ct.CDLL(str(R/'reducer.dylib'));ema=lib.w049_ema
        ema.argtypes=[ct.c_double,ct.c_double,ct.c_double,ct.c_size_t];ema.restype=ct.c_double
        certs=[];streams=[];negative=[]
        for rate in plan['rates']:
            a,cert=certificates(rate);certs.append(cert)
            for block in plan['block_sizes']:
                for family in plan['families']:streams.append(one_stream(ema,rate,block,family,a))
            negative+=negatives(ema,rate,a)
            print('rate complete',rate,flush=True)
        prior=read(R.parent/'W046-qm-always-bank-history/NUMERICAL-DIAGNOSTIC.json')
        prior_rows=[]
        for row in prior['rows']:
            rate=row['rate'];a=1.-math.exp(-1./(rate*.300));bc=bound_constants(a,Decimal(1),128)
            budget=bc['raw_steady']+bc['closed_steady']+guard
            prior_rows.append(dict(case=row['case'],stream=row['stream'],rate=rate,
                original_failed_flag=row['original_gate_failed'],raw_error=row['raw_recurrence_absolute_error'],
                observed_closed_difference=row['raw_vs_closedform_max_power_difference'],
                conservative_bound=float(budget),consistent=row['raw_vs_closedform_max_power_difference']<=budget))
        checkpoints=[z for stream in streams for z in stream['checkpoints']]
        all_pass=all(s['all_pass'] for s in streams) and all(z['detected'] for z in negative) and all(z['consistent'] for z in prior_rows)
        result=dict(complete=True,worker='W049',verdict='VALIDATOR_FALSE_POSITIVE_EXPLAINED' if all_pass else 'NUMERICAL_STUDY_FAILED',
            development_eligible=False,true_acceptance=False,model_edits=0,old_gate_changes=0,
            plan_sha256=sha(R/'PLAN-FREEZE.json'),arithmetic_precision=90,
            coverage=dict(rates=len(certs),procedural_streams=len(streams),checkpoints=len(checkpoints),negative_controls=len(negative),prior_scalar_rows=len(prior_rows)),
            coefficients=certs,streams=streams,negative_controls=negative,W046_scalar_consistency=prior_rows,
            summary=dict(all_pass=all_pass,all_correct_streams_within_bounds=all(s['all_pass'] for s in streams),
                all_negative_controls_detected=all(z['detected'] for z in negative),
                all_prior_mismatches_consistent=all(z['consistent'] for z in prior_rows),
                original_failed_flags_retained=sum(z['original_failed_flag'] for z in prior_rows),
                max_raw_error=max(z['raw_error'] for z in checkpoints),max_closed_error=max(z['closed_error'] for z in checkpoints),
                max_raw_vs_closed=max(z['raw_vs_closed'] for z in checkpoints),
                max_raw_fraction_of_bound=max(z['raw_error']/z['raw_bound'] for z in checkpoints),
                max_closed_fraction_of_bound=max(z['closed_error']/z['closed_bound'] for z in checkpoints)),
            recommendation='Keep W046 original failed validator and developmentfalse. A new root qualification epoch may replace fixed1e-12 with proved rate/power/N-dependent reducer bounds after independent review; then run all originally conditional waveform/native/engineering checks. This evidence does not accept the DSP.',
            new_reference_calls=0,audio_arrays_saved=0,production_or_device_changes=0)
        for p,h in plan['pins'].items():assert sha(p)==h,p
        dump(R/'RESULT.json',result)
        print(json.dumps(dict(verdict=result['verdict'],summary=result['summary'])),flush=True)

if __name__=='__main__':main()
