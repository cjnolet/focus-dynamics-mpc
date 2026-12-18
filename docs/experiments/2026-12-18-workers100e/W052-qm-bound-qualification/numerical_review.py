"""Independent review of W049; never renders a FOCUS candidate."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ctypes, hashlib, json, math, subprocess
from decimal import Decimal, localcontext

R=Path(__file__).resolve().parent
B=R.parent
W49=B/'W049-ema-numerical-bound'
W46=B/'W046-qm-always-bank-history'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def bound(a,power,maxblock=128):
    """A-priori steady comparison bound; no measured residual enters it."""
    with localcontext() as context:
        context.prec=100
        a=Decimal.from_float(a);P=Decimal.from_float(power)
        u=Decimal(2)**-53
        g=lambda n:Decimal(n)*u/(1-Decimal(n)*u)
        d=u+(1+u)*g(2)*a
        rho=d/a
        assert 0<rho<1 and a*(1+u)**2<1
        raw=rho*P/(1-rho)
        q=1-a
        invariants=[]
        for n in range(1,maxblock+1):
            beta=q**n;delta=g(2*n+16)
            assert (1+delta)*beta<1
            invariants.append((1+delta)*(1-beta)*P/(1-(1+delta)*beta))
        S=max(invariants)
        closed=max(g(2*n+16)*S/(1-q**n) for n in range(1,maxblock+1))
        return float(raw+closed+Decimal('1e-70'))

def main():
    original=read(W49/'RESULT.json')
    plan=read(W49/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    source=R/'independent_reducer.cpp'
    source.write_text('#include <cstddef>\nextern "C" double reduce(double p,double a,std::size_t n){double s=0.;for(std::size_t j=0;j<n;++j)s=s+a*(p-s);return s;}\n')
    command=['clang++','-std=c++17','-O2','-ffp-contract=off','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-dynamiclib',str(source),'-o',str(R/'independent_reducer.dylib')]
    run=subprocess.run(command,capture_output=True,text=True)
    dump(R/'NUMERICAL-REVIEW-BUILD.json',dict(command=command,returncode=run.returncode,stdout=run.stdout,stderr=run.stderr))
    run.check_returncode()
    lib=ctypes.CDLL(str(R/'independent_reducer.dylib'))
    reducer=lib.reduce;reducer.argtypes=[ctypes.c_double,ctypes.c_double,ctypes.c_size_t];reducer.restype=ctypes.c_double
    scalar_checks=0;negatives=[]
    with localcontext() as ctx:
        ctx.prec=100
        for stream in original['streams']:
            for row in stream['checkpoints']:
                exact=Decimal(row['exact_decimal'])
                raw=Decimal.from_float(row['raw']);closed=Decimal.from_float(row['closed'])
                assert abs(raw-exact)<=Decimal.from_float(row['raw_bound'])
                assert abs(closed-exact)<=Decimal.from_float(row['closed_bound'])
                assert abs(raw-closed)<=Decimal.from_float(row['triangle_bound'])
                scalar_checks+=3
        for rate in plan['rates']:
            a=1-math.exp(-1/(rate*.300));n=int(rate*.3)
            # Exact binary32 .88, written without importing the author's code.
            p=float.fromhex('0x1.c28f5c0000000p-1')**2
            target=Decimal.from_float(p)*(1-(1-Decimal.from_float(a))**n)
            limit=bound(a,p)
            for label,coefficient,count in [('wrong_alpha',a*(1+1e-7),n),('missing_update',a,n-1),('extra_update',a,n+1)]:
                got=reducer(p,coefficient,count)
                error=float(abs(Decimal.from_float(got)-target))
                negatives.append(dict(rate=rate,defect=label,error=error,bound=limit,detected=error>limit))
    assert len(negatives)==33 and all(r['detected'] for r in negatives)
    checked=[];retained_flags=0
    for path in sorted((W46/'cases').glob('*.json')):
        obj=read(path)
        for stream in [obj['candidate']['stream']]+obj['candidate']['past']:
            meter=stream['meter'];P=max(meter['input_peak']**2,meter['output_peak']**2)
            budget=bound(1-math.exp(-1/(obj['case']['rate']*.3)),P)
            observed=meter['closed_form_max_power_difference']
            retained_flags+=observed>1e-12
            checked.append(dict(case=obj['id'],frames=stream['stop_frame'],rate=obj['case']['rate'],power_ceiling=P,
                                observed=observed,derived_bound=budget,passes=observed<=budget,
                                original_fixed_gate_failed=observed>1e-12))
    assert all(v['passes'] for v in checked)
    assert retained_flags==16
    dump(R/'NUMERICAL-REVIEW.json',dict(complete=True,reviewer='W052 independent of W046 and W049',
        decision='APPROVE_DERIVED_REDUCER_BOUND_FOR_NEW_EPOCH_ONLY',
        mathematical_review=dict(raw='Three-operation subtract/multiply/add local bound d*S with d=u+(1+u)*gamma2*a; convex update plus d*S gives invariant S=P/(1-d/a). FMA uses no more rounding than this bound.',
            closed='Nonnegative coefficients and at most 2n+16 arithmetic/coefficient units yield gamma(2n+16). Contractive block factor produces finite state/error invariants for every n1..128.',
            coefficient_scope='W049 exact q certificate, scalar q**n certificate and independent exhaustive descending NumPy weight contexts cover actual rates and block lengths. Input/output powers from binary32 samples remain normal in binary64; multiply/add error is shared by the two reducers.',
            interpretation='This only replaces the numerical reducer-agreement validator in a new prospective epoch. No matching tolerance, waveform gate or original result is changed.'),
        saved_scalar_inequalities_checked=scalar_checks,negative_controls=negatives,
        W046_stream_bounds=checked,original16_fixed_flags_retained=retained_flags,
        all_pass=True,old_W046_development_eligible=read(W46/'RESULT.json')['development_eligible'],
        new_DSP_renders=0,new_reference_calls=0,production_changes=0,
        pins={str(p):sha(p) for p in [W49/'RESULT.json',W49/'PLAN-FREEZE.json',W49/'run-v2.py',W49/'audit.py',W49/'INDEPENDENT-AUDIT.json',W46/'RESULT.json',Path(__file__),source]}))
    print('Independent numerical review PASS',scalar_checks,'inequalities,',len(checked),'W046 stream bounds,',len(negatives),'negative controls')

if __name__=='__main__':main()
