"""Independent sealed-output scalar/proof audit and exhaustive coefficient contexts."""
from pathlib import Path
from decimal import Decimal,localcontext
import hashlib,json,math
import numpy as np
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    result=read(R/'RESULT.json');plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    setup=read(R/'SETUP-CORRECTION-FREEZE.json')
    assert sha(R/'run.py')==setup['original_run_sha256']
    assert sha(R/'run-v2.py')==setup['corrected_run_sha256']
    contexts=[];prior=[]
    with localcontext() as c:
        c.prec=110
        u=Decimal(2)**-53
        for rate in plan['rates']:
            a=1-math.exp(-1/(rate*.300));q=1-a
            ad=Decimal.from_float(a);qd=1-ad
            expected=[qd**k for k in range(513)]
            maximum=Decimal(0);count=0
            for n in range(1,513):
                # Both NumPy's vector lanes and scalar-tail locations exercised
                # in exactly the descending exponent order used by the reducer.
                weights=a*np.power(q,np.arange(n-1,-1,-1,dtype=np.float64))
                for k,weight in zip(range(n-1,-1,-1),weights):
                    err=abs(Decimal.from_float(float(weight))/(ad*expected[k])-1)
                    maximum=max(maximum,err);count+=1
                    assert err<=8*u,(rate,n,k)
            contexts.append(dict(rate=rate,certified_weight_evaluations=count,max_relative_error=float(maximum),bound=float(8*u),all_pass=True))
        old=read(R.parent/'W046-qm-always-bank-history/NUMERICAL-DIAGNOSTIC.json')
        P=Decimal.from_float(float(np.float32(.88)))**2
        for row in old['rows']:
            a=Decimal.from_float(1-math.exp(-1/(row['rate']*.300)))
            gamma2=2*u/(1-2*u);d=u+(1+u)*gamma2*a;c0=d/a
            bound=c0*P/(1-c0)*(1-(1-a)**row['frames'])
            error=Decimal.from_float(row['raw_recurrence_absolute_error'])
            assert error<=bound
            prior.append(dict(case=row['case'],stream=row['stream'],raw_error=float(error),bound=float(bound),all_pass=True))
    assert len(result['streams'])==132
    assert sum(len(v['checkpoints']) for v in result['streams'])==1584
    assert len(result['negative_controls'])==33
    assert all(v['detected'] for v in result['negative_controls'])
    assert len(old['rows'])==64 and sum(v['original_gate_failed'] for v in old['rows'])==16
    dump(R/'INDEPENDENT-AUDIT.json',dict(complete=True,all_pass=True,Decimal_precision=110,
        coefficient_contexts=contexts,all_context_weight_evaluations=sum(v['certified_weight_evaluations'] for v in contexts),
        saved_W046_raw_errors_individually_within_raw_bound=prior,
        all_original_pins_unchanged=True,old_flags_retained=16,no_audio_rerender=True,production_changes=0))
    print('audit pass',sum(v['certified_weight_evaluations'] for v in contexts),'coefficient contexts',len(prior),'prior raw errors')
if __name__=='__main__':main()
