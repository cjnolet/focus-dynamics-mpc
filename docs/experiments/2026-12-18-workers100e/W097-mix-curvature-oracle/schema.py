"""All-segment readback validation, replacing the single-segment W060 helper."""
import numpy as np
def check_case(c,report,G):
 assert report['complete'] and report['component']=='IDX LIVE Intelligent Dynamics Stereo'
 hs=[v for v in report['cases'] if v['name']==c['name']]
 ps=[v for v in report['preflight'] if v['name']==c['name']]
 assert len(hs)==len(ps)==1
 h,pre=hs[0],ps[0]['readbacks']
 assert h['rate']==c['rate'] and h['frames']==c['frames'] and h['reported_latency_samples']==0
 assert len(h['events'])==len(pre)==len(c['controls'])==len(c['expected_normalized_readbacks'])==len(c['actual_exposed_core_controls'])
 actual=[]
 for i,(event,expected,p) in enumerate(zip(h['events'],c['expected_normalized_readbacks'],c['controls'])):
  assert event['frame']==c['bounds'][i]
  assert event['reported_latency_before_segment']==event['reported_latency_after_segment']==0
  assert set(event['readbacks'])==set(pre[i])==set(expected)==G.CONTROL_KEYS
  ns={}
  for key,n in expected.items():
   for rb in (pre[i][key],event['readbacks'][key]):
    assert np.float32(rb['normalized_requested'])==np.float32(n),key
    assert np.float32(rb['normalized_readback'])==np.float32(n),key
   ns[key]=float(np.float32(event['readbacks'][key]['normalized_readback']))
  inverse=G.inverse(ns,p);assert inverse==c['actual_exposed_core_controls'][i]
  actual.append(inverse)
 return h,actual
