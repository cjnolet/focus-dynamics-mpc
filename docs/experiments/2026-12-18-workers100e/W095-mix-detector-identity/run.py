from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent;C=R.parent
sys.path.insert(0,str(C))
from common import *
import SCORER

def main():
 plan=read(R/'PLAN-FREEZE.json')
 for p,h in plan['pins'].items():assert sha(p)==h,p
 q=subprocess.run([str(R/'minimal')],capture_output=True,text=True);(R/'minimal.stdout').write_text(q.stdout);(R/'minimal.stderr').write_text(q.stderr);assert q.returncode==0,q.stderr
 eng=json.loads(q.stdout);assert eng['all_pass'];dump(R/'MINIMAL-ENGINEERING.json',eng)
 base=read(C/'BASELINE.json');by={c['name']:c for c in base['cases']};H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w095_host')
 ids=[]
 for n in plan['panel']:
  c=by[n]
  if not all(p.get('mix',100.)==100. for p in c['process_controls']):continue
  x=np.load(c['input'],allow_pickle=False);a=np.load(c['baseline_output'],allow_pickle=False);b,lat=render(H.Core,R/'libcandidate.dylib',c,x)
  assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),n
  ids.append(dict(case=n,channel_samples=int(b.size),bitexact=True,bypass_present=any(p.get('bypass',False) for p in c['process_controls']),latency=lat));del x,a,b
 dump(R/'FULLWET-IDENTITY.json',dict(complete=True,all_pass=True,cases=ids))
 print('ENGINEERING_FULLWET_PASS',len(ids),flush=True)
 SCORER.execute(R/'PLAN-FREEZE.json')
 rows=[]
 for mode,metapath in [('Auto','W060-mix-linearity/METADATA-PREFLIGHT.json'),('Manual','W066-manual-mix-linearity/METADATA-PREFLIGHT.json')]:
  meta=read(C/metapath)
  for pair in meta['pairs']:
   source=Path(pair['mix63_case']['input_f32']);assert sha(source)==pair['input_raw_sha256']
   for mix in [63,100]:
    c=pair[f'mix{mix}_case'];reference=Path(pair[f'reference{mix}']);assert sha(reference)==pair[f'reference{mix}_sha256']
    x=np.fromfile(source,np.float32).reshape(-1,2);r=np.fromfile(reference,np.float32).reshape(-1,2)
    cc=dict(name=c['name'],rate=c['rate'],bounds=c['bounds'],process_controls=c['actual_exposed_core_controls'],windows=[dict(label=k,kind='original_named',bounds=v,quantity='stereo') for k,v in c['windows'].items()])
    a,la=render(H.Core,Path(base['library']),cc,x);b,lb=render(H.Core,R/'libcandidate.dylib',cc,x);old,new=score(a,r,cc),score(b,r,cc)
    exact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32)))
    if mix==100:assert exact
    rows.append(dict(case=c['name'],mode=mode,mix=mix,rate=c['rate'],baseline=old,candidate=new,changes=compare(old,new,c['name']),candidate_baseline_bitexact=exact,baseline_raw_sha256=hashlib.sha256(a.tobytes()).hexdigest(),candidate_raw_sha256=hashlib.sha256(b.tobytes()).hexdigest(),baseline_latency=la,candidate_latency=lb));del x,r,a,b
 dump(R/'PROBE-DIAGNOSTIC.json',dict(complete=True,diagnostic_only=True,cases=rows,new_reference_calls=0,candidate_audio_saved=0))
 for p,h in plan['pins'].items():assert sha(p)==h,p
 print('W095_COMPLETE',flush=True)
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
