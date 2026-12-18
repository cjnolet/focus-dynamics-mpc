from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import ast,subprocess,shutil
R=Path(__file__).resolve().parent
assert shutil.disk_usage(R).free>=4*1024**3
for p,h in read(R/'PLAN-FREEZE.json')['pins'].items():assert sha(p)==h,p
for p,h in read(R/'CANDIDATE-FREEZE.json')['source_pins'].items():assert sha(p)==h,p
for n,h in read(R/'CANDIDATE-BUILDS.json')['artifacts'].items():assert sha(R/n)==h,n
for p in R.glob('*.py'):ast.parse(p.read_text())
H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w021_host')
dump(R/'SCIENTIFIC-EXECUTION-FREEZE.json',dict(complete=True,before_first_scientific_output=True,runner_sha256=sha(__file__),library_sha256=sha(R/'libcandidate.dylib'),plan_sha256=sha(R/'PLAN-FREEZE.json'),scorer_plan_sha256=sha(R/'SCORER-PLAN.json'),no_W018_reference_read=True))
oracles=[]
for oracle,count in [('oracle01-bypass',10),('oracle04-bypass-makeup',8)]:
    O=R.parent/oracle;out=R/oracle;out.mkdir()
    payload=read(O/'reference/capture-plan.json');assert len(payload['cases'])==count
    old={c['name']:c for c in read(O/'RESULTS.json')['cases']}
    rows={};strict=[];material=[];clips=[]
    for c in payload['cases']:
        name=c['name'];x=np.load(c['input'],allow_pickle=False)
        raw=Path(old[name].get('reference_raw_file',O/'reference'/(name+'-reference.f32')))
        r=np.fromfile(raw,np.float32).reshape(-1,2);assert r.shape==x.shape==(c['frames'],2)
        cc=dict(c,process_controls=c['actual_exposed_core_controls'],windows=[dict(kind='original_named',label=k,bounds=v,quantity='stereo') for k,v in c['windows'].items()])
        y,lat=render(H.Core,R/'libcandidate.dylib',cc,x);assert np.isfinite(y).all()
        s=score(y,r,cc);checks=compare(old[name]['currentmain'],s,name)
        strict+=checks['strict_losses'];material+=checks['material_regressions'];clips+=checks['clipping_count_increases']
        blocks=[]
        for block in [1,37]:
            other,_=render(H.Core,R/'libcandidate.dylib',cc,x,block)
            blocks.append(dict(block=block,bitexact=bool(np.array_equal(y.view(np.uint32),other.view(np.uint32))),max_error=float(np.max(abs(y.astype(float)-other.astype(float))))));del other
        row=dict(name=name,baseline=old[name]['currentmain'],candidate=s,checks=checks,blocks=blocks,latency=lat,input_sha256=sha(c['input']),reference_raw_sha256=sha(raw),output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),candidate_audio_saved=False)
        rows[name]=row;dump(out/(name+'.json'),row)
        print('ORACLE',oracle,name,s['records'][0]['relative_rms'],flush=True);del x,r,y
    mm=means(rows,list(rows));useful=all(mm['candidate'][k]<=.99*mm['baseline'][k] for k in ['absolute_rms','relative_rms'])
    regression=not(strict or material or clips) and means_pass(mm)
    result=dict(complete=True,cases=len(rows),records=sum(len(v['candidate']['records']) for v in rows.values()),means=mm,target1percent=bool(useful),strict_losses=strict,material_regressions=material,clipping_count_increases=clips,all_records_strict=all(z['strict'] for v in rows.values() for z in v['candidate']['records']),regression_gates_pass=bool(regression),block_pass=all(z['bitexact'] for v in rows.values() for z in v['blocks']),candidate_audio_arrays_saved=0,new_reference_calls=0)
    result['pass_gate']=bool(regression and result['block_pass'] and (useful if oracle=='oracle01-bypass' else True))
    dump(out/'RESULT.json',result);oracles.append(result)
    print('ORACLE GATE',oracle,result['pass_gate'],mm,flush=True)
all_oracle=all(v['pass_gate'] for v in oracles)
dump(R/'ORACLE-RESULT.json',dict(complete=True,cases=sum(v['cases'] for v in oracles),records=sum(v['records'] for v in oracles),pass_gate=all_oracle,oracle01=oracles[0],oracle04=oracles[1]))
engineering=read(R/'ENGINEERING-RESULT.json')['pass_gate'] and read(R/'COMPATIBILITY-RESULT.json')['pass_gate']
dump(R/'SCORER-PREREQUISITES-FREEZE.json',dict(complete=True,all_oracle_pass=all_oracle,engineering_pass=engineering,before_first_canonical_output=True,pins={str(R/n):sha(R/n) for n in ['ORACLE-RESULT.json','ENGINEERING-RESULT.json','COMPATIBILITY-RESULT.json','SCORER-PLAN.json']}))
if all_oracle and engineering:
    result=subprocess.run([sys.executable,str(R.parent/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],capture_output=True,text=True,timeout=2400)
    (R/'scorer.stdout').write_text(result.stdout);(R/'scorer.stderr').write_text(result.stderr)
    assert result.returncode==0,result.stderr
else:
    baseline=read(R.parent/'BASELINE.json');out=R/'currentmain-panel-only';out.mkdir();rows={};strict=[];material=[];clips=[]
    cases={c['name']:c for c in baseline['cases']}
    for name in baseline['default_panel']:
        c=cases[name]
        for k in ['input','reference']:assert sha(c[k])==c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        y,lat=render(H.Core,R/'libcandidate.dylib',c,x);assert np.isfinite(y).all()
        s=score(y,r,c);checks=compare(c['baseline'],s,name)
        strict+=checks['strict_losses'];material+=checks['material_regressions'];clips+=checks['clipping_count_increases']
        row=dict(case=name,baseline=c['baseline'],candidate=s,checks=checks,latency_readbacks=lat,output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[name]=row;dump(out/(name+'.json'),row);del x,r,y
    mm=means(rows,baseline['default_panel'])
    dump(out/'RESULT.json',dict(complete=True,coverage=dict(full=len(rows)),full248_evaluated=False,development_eligible=False,panel_means=mm,strict_losses=strict,material_regressions=material,clipping_count_increases=clips,panel_regression_gates_pass=not(strict or material or clips) and means_pass(mm),conditional_full248_blocked_by_oracle_or_engineering=True))
