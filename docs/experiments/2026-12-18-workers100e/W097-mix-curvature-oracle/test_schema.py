"""Mock both transition segments, then deliberately corrupt every control field."""
from pathlib import Path
import copy, importlib.util, json
R=Path(__file__).resolve().parent
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);o=importlib.util.module_from_spec(s);s.loader.exec_module(o);return o
P=module(R/'protocol.py','_w097_schema_test_protocol')
S=module(R/'schema.py','_w097_schema_test')
def mock(c):
 rb=[{k:dict(normalized_requested=n,normalized_readback=n) for k,n in row.items()} for row in c['expected_normalized_readbacks']]
 return dict(complete=True,component='IDX LIVE Intelligent Dynamics Stereo',preflight=[dict(name=c['name'],readbacks=copy.deepcopy(rb))],cases=[dict(name=c['name'],rate=c['rate'],frames=c['frames'],reported_latency_samples=0,events=[dict(frame=c['bounds'][i],readbacks=copy.deepcopy(row),reported_latency_before_segment=0,reported_latency_after_segment=0) for i,row in enumerate(rb)])])
def run():
 cs=P.cases();positive=0;negative=0
 for c in cs:S.check_case(c,mock(c),P.G);positive+=1
 c=cs[-1];r=mock(c);assert len(c['controls'])==2
 for i in (0,1):
  for stage in ('preflight','event'):
   for key in P.G.CONTROL_KEYS:
    for field in ('normalized_requested','normalized_readback'):
     bad=copy.deepcopy(r);row=bad['preflight'][0]['readbacks'][i] if stage=='preflight' else bad['cases'][0]['events'][i]['readbacks'];row[key][field]+=.125
     try:S.check_case(c,bad,P.G)
     except AssertionError:negative+=1
     else:raise AssertionError(('acceptedwrongreadback',i,stage,key,field))
  for field in ('frame','reported_latency_before_segment','reported_latency_after_segment'):
   bad=copy.deepcopy(r);bad['cases'][0]['events'][i][field]+=1
   try:S.check_case(c,bad,P.G)
   except AssertionError:negative+=1
   else:raise AssertionError(('acceptedwrongsegment',i,field))
  bad=copy.deepcopy(r);bad['cases'][0]['events'][i]['readbacks'].pop('mix')
  try:S.check_case(c,bad,P.G)
  except AssertionError:negative+=1
  else:raise AssertionError('acceptedmissingkey')
 for field in ('rate','frames','reported_latency_samples'):
  bad=copy.deepcopy(r);bad['cases'][0][field]+=1
  try:S.check_case(c,bad,P.G)
  except AssertionError:negative+=1
  else:raise AssertionError(('acceptedwrongcase',field))
 for field in ('preflight','events'):
  bad=copy.deepcopy(r)
  if field=='preflight':bad['preflight'][0]['readbacks'].pop()
  else:bad['cases'][0]['events'].pop()
  try:S.check_case(c,bad,P.G)
  except AssertionError:negative+=1
  else:raise AssertionError(('acceptedmissingsegment',field))
 out=dict(complete=True,all_pass=True,positive_case_reports=positive,positive_segment_paths=7,rejected_corruption_fixtures=negative,reference_calls=0)
 P.dump(R/'SCHEMA-V2-ENGINEERING.json',out);print(json.dumps(out))
if __name__=='__main__':run()
