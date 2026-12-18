"""W083 casewise positive/negative controls; no reference host/plugin execution."""
from pathlib import Path
import ast, copy, importlib.util, shutil, sys
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('_w083_protocol',Path(__file__).with_name('protocol.py'));P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
np=P.np

def main():
 P.verify();assert shutil.disk_usage(P.R).free>=4*1024**3
 host=P.module(P.HOST,'_w083_engineering_core');scope=P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py','_w083_engineering_scope')
 Core=scope.make_scoped_core(host.Core,P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
 prop=P.read(P.R/'CAPTURE-PROPOSAL.json');rows=[];calls=0;samples=0
 for original in prop['originals']:
  x=np.load(original['input'],allow_pickle=False);r=P.render(Core,original,x);variants=[]
  for c in [c for c in prop['cases'] if c['original_name']==original['name']]:
   y=P.render(Core,c,x);d=P.delta(y,r);assert d['uint32_exact'],(c['name'],d)
   variants.append(dict(name=c['name'],difference=d,onset=P.onset_record(x,y,r),schedule=P.schedule(c)))
   calls+=P.schedule(c)['process_calls'];samples+=y.size;del y
  rows.append(dict(original=original['name'],rate=original['rate'],frames=len(x),partitions=variants))
  calls+=P.schedule(original)['process_calls'];samples+=r.size;del x,r
 # Explicit onset checker negative: a block of128 intentional causal delay.
 x=np.zeros((1024,2),np.float32);x[17]=[.25,-.125];delayed=np.zeros_like(x);delayed[128:]=x[:-128]
 neg=P.onset_record(x,delayed,x)
 assert all(v['output_minus_cached128']==v['output_minus_input']==128 for v in neg.values())
 assert not P.delta(delayed,x)['strict']
 # A phase/shape variation that still starts at original sample is not signal delay.
 phase=x.copy();phase[18]=[.125,-.0625]
 pos=P.onset_record(x,phase,x);assert all(v['output_minus_cached128']==0 for v in pos.values())
 c=prop['cases'][0];old=P.read(c['original_host_report'])
 h=copy.deepcopy(old);h['cases']=[next(q for q in h['cases'] if q['name']==c['original_name'])]
 h['preflight']=[next(q for q in h['preflight'] if q['name']==c['original_name'])]
 h['cases'][0]['name']=h['preflight'][0]['name']=c['name'];h['cases'][0].update({k:v for k,v in P.schedule(c).items() if k!='event_process_calls'})
 h['cases'][0].update(process_partition=c['process_partition'],prepare_maximum=128)
 P.check_host_case(c,h)
 h['cases'][0]['events'][0]['readbacks']['mix']['normalized_readback']=.5
 rejected=False
 try:P.check_host_case(c,h)
 except AssertionError:rejected=True
 assert rejected
 known=P.read(P.OLD/'reference/capture-plan.json');schema=[]
 for bad in ([],[0],[129],[1.0],[True],None):
  payload=dict(reference_component=known['reference_component'],reference_bundle=known['reference_bundle'],reviewer_plan_sha256='test',cases=[c|dict(process_partition=bad)])
  test=P.validate(payload,known,load_inputs=False);assert not test['all_cases_valid'];schema.append(dict(pattern=bad,rejected=True))
 P.verify();P.dump(P.R/'ENGINEERING.json',dict(complete=True,worker='W083',all_pass=True,currentcore_partition_tests=rows,
  core_streams=8,core_channel_samples=samples,core_process_calls=calls,all_core_API_zero=True,
  all6_partition_outputs_uint32exact=True,block128_delay_negative=neg,causal_shape_zero_delay_positive=pos,
  invalid_partition_schema=schema,wrong_control_readback_rejected=rejected,worker_vendor_loads=0,saved_audio=0))
 print('W083_ENGINEERING_PASS',calls,flush=True)
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
