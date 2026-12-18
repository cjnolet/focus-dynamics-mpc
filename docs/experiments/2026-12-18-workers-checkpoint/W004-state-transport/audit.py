from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,importlib.util,json,math
import numpy as np
R=Path(__file__).resolve().parent;C=R.parent
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
U=load(C/'common.py','_w004_audit_common')
def main():
    plan=U.read(R/'PLAN-FREEZE.json');result=U.read(R/'scoring/RESULT.json')
    assert result['coverage']['full']==len(plan['panel'])
    U.dump(R/'AUDIT-FREEZE.json',dict(complete=True,runner_sha256=U.sha(__file__),plan_sha256=U.sha(R/'PLAN-FREEZE.json'),scoring_sha256=U.sha(R/'scoring/RESULT.json'),
       scope='Fixed19 raw37 rerender versus closed raw128 outputhashes, separate squared-sum metric reduction and all original clipping conventions. No newreference or retainedaudio.'))
    baseline=U.read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    H=load(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w004_audit_host')
    rows=[];maxdelta=0.;records=0
    for name in plan['panel']:
        c=by[name];saved=U.read(R/'scoring/cases'/(name+'.json'));x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        y,_=U.render(H.Core,R/'libcandidate.dylib',c,x,37)
        digest=hashlib.sha256(y.tobytes()).hexdigest();assert digest==saved['output_raw_sha256'],name
        windows=[dict(bounds=[0,len(x)],quantity='stereo')]+c['windows']
        if name=='new-reset08-strong-limiting-mix-output-r96000':windows.append(dict(bounds=[0,480],quantity='stereo'))
        if name=='guard-cold-soft-r044100':windows.append(dict(bounds=[0,882],quantity='stereo'))
        assert len(windows)==len(saved['candidate']['records'])
        for w,expected in zip(windows,saved['candidate']['records']):
            a=U.project(y,w);b=U.project(ref,w);e=a-b
            error2=float(np.sum(e*e));ref2=float(np.sum(b*b));rr=math.sqrt(error2)/max(math.sqrt(ref2),1e-20)
            actual=dict(relative_rms=rr,absolute_rms=math.sqrt(error2/e.size),peak_error=float(np.max(abs(e))))
            for k,v in actual.items():
                d=abs(v-expected[k]);maxdelta=max(maxdelta,d);assert d<=max(1e-12,abs(expected[k])*1e-11),(name,k,d)
            assert (rr<=1e-4 and actual['peak_error']<=1e-4)==expected['strict']
            assert (ref2==0)==expected['reference_zero_energy']
            records+=1
        counts={str(t):int(np.count_nonzero((abs(y.astype(float))>=t)&(abs(ref.astype(float))<.9))) for t in [.989999,.99]}
        assert counts==saved['candidate']['unexpected_clipped_channel_samples']
        rows.append(dict(case=name,raw37_vs128_uint32_hash_exact=True,output_raw_sha256=digest,clipping_counts_reproduced=True,records=len(windows)))
        del x,ref,y
    for p,h in plan['pins'].items():assert U.sha(p)==h,p
    U.dump(R/'PARTITION-AND-AUDIT.json',dict(complete=True,all_pass=True,cases=len(rows),records=records,maximum_scalar_delta=maxdelta,cases_detail=rows,
        all_source_plan_data_helper_pins_unchanged=True,candidate_audio_arrays_saved=0,new_reference_queries=0,
        limitation='Different squared-sum reduction shares same NumPy arrays/measurement definition; no independent reference capture or audible test.'))
    print('W004_AUDIT_PASS',len(rows),records,maxdelta)
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
