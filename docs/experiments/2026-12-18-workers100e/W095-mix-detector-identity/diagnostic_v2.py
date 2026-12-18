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
 fix=read(R/'DIAGNOSTIC-SETUP-CORRECTION-FREEZE.json')
 for p,h in fix['pins'].items():assert sha(p)==h,p
 base=read(C/'BASELINE.json');H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w095_diagnostic_host')
 rows=[]
 for mode,metapath in [('Auto','W060-mix-linearity/METADATA-PREFLIGHT.json'),('Manual','W066-manual-mix-linearity/METADATA-PREFLIGHT.json')]:
  meta=read(C/metapath)
  if mode=='Manual':
   acquire=read(C/'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json'); amap={v['name']:v for v in acquire['cases']}
   for pair in meta['pairs']:
    v=amap[pair['mix100_case']['name']];pair['reference100']=v['reference_raw'];pair['reference100_sha256']=v['reference_raw_sha256']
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
 print('DIAGNOSTIC_V2_COMPLETE',flush=True)
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
