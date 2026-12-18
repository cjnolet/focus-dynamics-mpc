from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,ctypes,decimal,hashlib,json,math,subprocess
R=Path(__file__).resolve().parent;C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    # Additive qualification only: no changed model, waveform rules or original tests.
    assert not (R/'ADDITIONAL-AUDIT-FREEZE.json').exists()
    for p,h in read(R/'PLAN-FREEZE.json')['pins'].items():assert sha(p)==h,p
    flags=['/usr/bin/clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-fvisibility=hidden','-fvisibility-inlines-hidden','-I'+str(R/'candidate/include'),'-dynamiclib',str(R/'numeric_probe.cpp'),'-o',str(R/'numeric-probe.dylib')]
    p=subprocess.run(flags,text=True,capture_output=True)
    (R/'compile-numeric.stdout').write_text(p.stdout);(R/'compile-numeric.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
    dump(R/'ADDITIONAL-AUDIT-FREEZE.json',dict(complete=True,purpose='Add independent Decimal80 physical rate and binary64 operation-count closed-form bounds, plus independent saved-scalar strict/material/clip/means audit. Original frozen engineering tolerance and sonic failures remain untouched. Not a new model/evaluation.',
      numerical='ExactDecimal STEP=1800/rate. Binary64 step must be within half adjacent upper ULP. For n additions, |state-ideal| <= n*2^-52*max(1,abs(start),abs(target)) + n*abs(binaryStep-exactStep); exact endpoint when state equals target. Existing original2e-10 scaled gate separately unchanged.',
      sample_counts=[1,2,7,37,127,512,1024,4096,8192],rates=[8000,44100,48000,88200,96000,192000],phases=[-13.,-12.7,18.],build=flags,pins={str(p):sha(p) for p in [R/'audit.py',R/'numeric_probe.cpp',R/'numeric-probe.dylib',R/'PLAN-FREEZE.json',R/'candidate/include/focus/dynamics.hpp',R/'science/RESULT.json',R/'science/PANEL.json']}))
    D=decimal.Decimal;decimal.getcontext().prec=80
    h=ctypes.CDLL(str(R/'numeric-probe.dylib'));h.w084_probe.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.POINTER(ctypes.c_double)];h.w084_probe.restype=None
    checks=0;ratechecks=0;failures=[];max_ratio=D(0);max_error=D(0);max_rate_error=D(0)
    for rate in [8000,44100,48000,88200,96000,192000]:
      for phase in range(3):
       for n in [1,2,7,37,127,512,1024,4096,8192]:
        a=(ctypes.c_double*49)();h.w084_probe(rate,phase,n,a)
        step=D.from_float(a[0]);exact=D(1800)/D(rate);step_error=abs(step-exact)
        half_ulp=(D.from_float(math.nextafter(a[0],math.inf))-step)/2
        if step_error>half_ulp:failures.append(dict(rate=rate,phase=phase,n=n,kind='rate'))
        ratechecks+=1;max_rate_error=max(max_rate_error,step_error)
        for b in range(16):
          start,target,state=map(D.from_float,[a[1+b],a[17+b],a[33+b]])
          distance=target-start;travel=min(abs(distance),D(n)*exact)
          ideal=start+(travel if distance>=0 else -travel)
          error=abs(state-ideal);budget=D(n)*(D(2)**-52)*max(D(1),abs(start),abs(target))+D(n)*step_error
          if error>budget:failures.append(dict(rate=rate,phase=phase,n=n,band=b,kind='closed',error=str(error),budget=str(budget)))
          max_error=max(max_error,error);max_ratio=max(max_ratio,error/budget);checks+=1
    dump(R/'INDEPENDENT-NUMERIC-AUDIT.json',dict(complete=True,all_pass=not failures,decimal_precision=80,rate_checks=ratechecks,closed_checks=checks,max_rate_error=str(max_rate_error),max_closed_absolute_error=str(max_error),max_error_budget_ratio=str(max_ratio),failures=failures,source_model_changed=False,original_gates_unchanged=True))
    assert not failures,failures
    base=read(C/'BASELINE.json');plan=read(R/'PLAN-FREEZE.json');panel=plan['panel'];targets=plan['target_cases'];by={x['name']:x for x in base['cases']}
    rows={n:read(R/'science/cases'/(n+'.json')) for n in panel};strict=[];material=[];clips=[]
    for n,row in rows.items():
        old=by[n]['baseline'];new=row['candidate']
        assert row['baseline']==old
        for ix,(a,b) in enumerate(zip(old['records'],new['records'])):
            assert {k:v for k,v in a.items() if k not in ['relative_rms','absolute_rms','peak_error','strict']}=={k:v for k,v in b.items() if k not in ['relative_rms','absolute_rms','peak_error','strict']}
            if a['relative_rms']<=1e-4 and a['peak_error']<=1e-4 and not(b['relative_rms']<=1e-4 and b['peak_error']<=1e-4):strict.append((n,ix))
            if any(b[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((n,ix))
        for t,count in old['unexpected_clipped_channel_samples'].items():
            if new['unexpected_clipped_channel_samples'][t]>count:clips.append((n,t))
    def means(names):
        return {v:{k:sum(rows[n][v]['records'][0][k] for n in names)/len(names) for k in ['absolute_rms','relative_rms','peak_error']} for v in ['baseline','candidate']}
    def ok(m):return all(m['candidate'][k]<=m['baseline'][k]+t for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    nested={name:means([n for n in names if n in rows]) for name,names in base['groups'].items() if any(n in rows for n in names)}
    pm,tm=means(panel),means(targets)
    target=tm['candidate']['absolute_rms']<=tm['baseline']['absolute_rms']*.99 and tm['candidate']['relative_rms']<=tm['baseline']['relative_rms']*.99+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    science=read(R/'science/RESULT.json')
    assert strict==[(x['case'],x['record']) for x in science['strict_losses']]
    assert material==[(x['case'],x['record']) for x in science['material_regressions']]
    assert clips==[(x['case'],x['convention']) for x in science['clipping_count_increases']]
    assert target==science['primary_target_pass']
    dump(R/'INDEPENDENT-SCALAR-AUDIT.json',dict(complete=True,all_classifications_match=True,strict_count=len(strict),material_count=len(material),clip_count=len(clips),panel_means=pm,panel_means_pass=ok(pm),primary_target_pass=target,all_nonempty_group_intersection_means=nested,all_intersection_means_pass=all(ok(m) for m in nested.values()),development_eligible=False,no_waiver=True))
    print('Independent numeric/scalar audit PASS; strict',len(strict),'material',len(material),'clips',len(clips))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
