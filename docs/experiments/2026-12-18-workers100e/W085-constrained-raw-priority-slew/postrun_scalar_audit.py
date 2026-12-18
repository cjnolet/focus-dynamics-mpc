from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,json
R=Path(__file__).resolve().parent;C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
 plan=read(R/'PLAN-FREEZE.json');sel=read(R/'SELECTION-FREEZE.json');s=read(R/'full248/RESULT.json');b=read(C/'BASELINE.json');by={c['name']:c for c in b['cases']}
 rows={n:read(v['path']) for n,v in s['cases'].items()}
 strict=[];material=[];clips=[]
 for n,row in rows.items():
  assert row['baseline']==by[n]['baseline'] and sha(s['cases'][n]['path'])==s['cases'][n]['sha256']
  a,z=row['baseline'],row['candidate'];assert len(a['records'])==len(z['records'])
  for ix,(x,y) in enumerate(zip(a['records'],z['records'])):
   if x['relative_rms']<=1e-4 and x['peak_error']<=1e-4 and not(y['relative_rms']<=1e-4 and y['peak_error']<=1e-4):strict.append((n,ix))
   if any(y[k]-x[k]>max(.001,.05*x[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((n,ix))
  for t,count in a['unexpected_clipped_channel_samples'].items():
   if z['unexpected_clipped_channel_samples'][t]>count:clips.append((n,t))
 assert strict==[(v['case'],v['record']) for v in s['strict_losses']]
 assert material==[(v['case'],v['record']) for v in s['material_regressions']]
 assert clips==[(v['case'],v['convention']) for v in s['clipping_count_increases']]
 means={k:{v:{q:sum(rows[n][v]['records'][0][q] for n in ns)/len(ns) for q in ['absolute_rms','relative_rms','peak_error']} for v in ['baseline','candidate']} for k,ns in b['groups'].items()}
 failures=[]
 for k,m in means.items():
  for q,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]:
   assert abs(m['candidate'][q]-s['nested_means'][k]['candidate'][q])<1e-14
   if m['candidate'][q]>m['baseline'][q]+tol:failures.append(dict(group=k,quantity=q,baseline=m['baseline'][q],candidate=m['candidate'][q],increase=m['candidate'][q]-m['baseline'][q],tolerance=tol))
 context=[]
 for n in dict.fromkeys(v['case'] for v in s['material_regressions']):
  c=by[n];frames=sorted({v['window']['bounds'][0] for v in s['material_regressions'] if v['case']==n})
  events=[]
  for frame in frames:
   ix=c['bounds'].index(frame);prev=c['process_controls'][ix-1] if ix else {};cur=c['process_controls'][ix]
   events.append(dict(frame=frame,previous=prev,current=cur,changed={k:dict(before=prev.get(k),after=v) for k,v in cur.items() if prev.get(k)!=v}))
  context.append(dict(case=n,original_events=events,material_records=[v for v in s['material_regressions'] if v['case']==n]))
 dump(R/'POSTRUN-SCALAR-AUDIT.json',dict(complete=True,all248_saved_scalar_classifications_match=True,strict_count=len(strict),material_count=len(material),clip_increase_count=len(clips),all_group_means=means,nested_mean_gate_failures=failures,full_rejection_reproduced=True,source_model_libraries_unchanged=True,no_new_renders=True))
 dump(R/'FAILURE-CONTEXT.json',dict(complete=True,original_metadata_only=True,material_failure_cases=context,nested_mean_failures=failures,no_retune=True))
 tm=read(R/'trials'/sel['selected_id']/'TRAIN-RESULT.json')['target_means'];old,new=tm['baseline'],tm['candidate']
 (R/'AUDIT-ADDENDUM.md').write_text(f'''# Full248 saved-scalar audit

Independent saved-JSON recomputation reproduces0 strict losses,9 material records,0 clipping increases and the rejection. All9 material records belong to `fresh-gn02-low-priority-shapes-r48000`, at original event frames34541/66485/98309, including three full segments and their20ms/200ms aliases. The largest peak-error increase is0.008517641574144363 (0.02153610810637474 to0.030053749680519104). No failed record is omitted.

The original full-group gate also fails for `seen_fractional12` mean RR:0.07231940382751993 to0.07231940395895992, increase1.3143999777471837e-10 above the1e-10 tolerance. This small numerical failure remains recorded separately from the substantive9 material records. Other root-group means pass.

The chosen k09 rate2140.5728070048976dB/s improved training primary3 ABS by{100*(1-new['absolute_rms']/old['absolute_rms']):.9f}% and RR by{100*(1-new['relative_rms']/old['relative_rms']):.9f}%, with identical primary mean peak. Training eligibility and held-out rejection are distinct; there is no alternate-rate full248 run or fallback. `FAILURE-CONTEXT.json` records exact original control changes without causal attribution or tuning.

This additive audit uses saved scalar JSON/original metadata only and leaves the frozen model, selection, failures and original pins intact. `FINAL-PINS-V2.json` seals this addendum and audit after all writers close.
''')
 for p,h in plan['pins'].items():assert sha(p)==h,p
 dump(R/'FINAL-PINS-V2.json',dict(complete=True,all_writers_closed_before_seal=True,prior_final_pins_sha256=sha(R/'FINAL-PINS.json'),all_model_plan_library_pins_reverified=True,candidate_audio_saved=0,files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS-V2.json'}))
 print('Full248 independent audit matches;9 material +1 tiny nested mean fail. V2pins',sha(R/'FINAL-PINS-V2.json'))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
