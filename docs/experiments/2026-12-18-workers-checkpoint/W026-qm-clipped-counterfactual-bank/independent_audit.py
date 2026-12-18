"""Additive post-run independent standard-library scalar/source audit; no model execution."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,math,struct,subprocess
R=Path(__file__).resolve().parent
B=R.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(n,v):
 with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def f32(v):return struct.unpack('f',struct.pack('f',v))[0]
def main():
 ast.parse(Path(__file__).read_text());plan=read(R/'PLAN-FREEZE.json');result=read(R/'RESULT.json');checks=[]
 def check(name,value):checks.append(dict(check=name,pass_value=bool(value)));assert value,name
 for p,h in plan['pins'].items():check('pin:'+p,sha(p)==h)
 rows=[read(p) for p in sorted((R/'functional-cases').glob('*.json'))]
 check('48exactrows',len(rows)==48)
 check('40knownfullhashesW008',all(r['models']['W026_bank']['full_output_raw_sha256']==r['models']['W008_analytic']['full_output_raw_sha256'] for r in rows if r['group']!='strong8'))
 check('all48preclickhashes',all(r['paired_preclick_bitexact'] for r in rows))
 errors=[];commands=[];authoritycounts={str(i):0 for i in range(5)};maxdiff=0.
 for row in rows:
  model=row['models']['W026_bank'];clipfull=model['fullstream_clipped_ge_0p989999'];nfull=model['fullstream_channel_samples']
  check(row['id']+':fullclipbounds',0<=model['fullstream_clipped_ge_0p99']<=clipfull<=nfull)
  for j,w in enumerate([model['warm_window']]+model['future_windows']):
   pi=w['input_sum_squares']/w['channel_samples'];po=w['output_sum_squares']/w['channel_samples'];e=10*math.log10(po/pi);difference=abs(e-w['output_minus_input_db']);maxdiff=max(maxdiff,difference)
   check(row['id']+f':RMS{j}',difference<=2e-14 and w['within_0p1_db']==(abs(e)<=.1))
   check(row['id']+f':clipbounds{j}',0<=w['clipped_ge_0p99']<=w['clipped_ge_0p989999']<=w['channel_samples'])
  for action in model['clicks']:
   s=action['statistics_before'];pd=s['Pdry'];pw=s['Pwet'];cross=s['Cross'];m=s['blend'];dry=1-m;A=m*m*pw;bb=2*m*dry*cross;C=(dry*dry-1)*pd;disc=bb*bb-4*A*C;q=-.5*(bb+math.copysign(math.sqrt(disc),bb));amp=(C/q if q!=0 else 0) if math.copysign(1.,bb)>0 else q/A
   before=action['controls_before'];th=before[1];makeup=max(0,f32(f32(-th-14.4)/f32(3.05))) if before[5]==0 else max(0,f32(f32(-th-2.4)/f32(4.14)))
   # Float arithmetic below exactly models the existing source's literals/roundings.
   if before[5]==0:makeup=max(0.,f32(f32(f32(-th)-f32(14.4))/f32(3.05)))
   else:makeup=max(0.,f32(f32(f32(-th)-f32(2.4))/f32(4.14)))
   if not before[2]:makeup=0.
   analytic=max(-30.,min(24.,20*math.log10(amp)-makeup));lo=min(31,max(0,math.floor((analytic+30)*32/54)));bank=action['bank_before'];P=bank['clipped_power'];loss=bank['clip_loss'];eps=1e-6*max(pd,1e-30);authority=1;selected=analytic;interval=None
   if not (loss[lo]<=eps and loss[lo+1]<=eps):
    for k in range(32):
     if P[k]<=pd<=P[k+1] and P[k+1]>P[k]:
      fraction=(pd-P[k])/(P[k+1]-P[k]);gain=10**((-30+54*k/32)/20)+fraction*(10**((-30+54*(k+1)/32)/20)-10**((-30+54*k/32)/20));selected=max(-30.,min(24.,20*math.log10(gain)));authority=2;interval=k;break
    else:
     lower=abs(P[0]-pd)<=abs(P[-1]-pd);selected=-30. if lower else 24.;authority=3 if lower else 4
   check(row['id']+f':authority{action["click"]}',authority==bank['authority']);authoritycounts[str(authority)]+=1
   actual=action['controls_after'][3];check(row['id']+f':command{action["click"]}',abs(actual-f32(selected))<=2e-6)
   commands.append(dict(case=row['id'],click=action['click'],authority=authority,first_upward_interval=interval,analytic_manual_db=analytic,independently_selected_manual_db=selected,stored_float_output_db=actual,adjacent_analytic_nodes=[lo,lo+1],adjacent_clip_loss=[loss[lo],loss[lo+1]],loss_cutoff=eps))
 check('authoritycounts',authoritycounts==result['functional']['authority_counts'])
 summaries={}
 for group in ['strong8','known_stationary32','known_diagnostic8']:
  panel=[r for r in rows if r['group']==group];summaries[group]={}
  for model in ['E056_ratio','W008_analytic','W026_bank']:
   values=[]
   for j in range(3):
    ws=[r['models'][model]['future_windows'][j] for r in panel];mean=math.fsum(abs(w['output_minus_input_db']) for w in ws)/len(ws);saved=result['functional']['summaries'][group][model][j]
    check(f'{group}:{model}:summary{j}',abs(mean-saved['mean_absolute_error_db'])<=1e-14 and sum(w['within_0p1_db'] for w in ws)==saved['within_0p1_db'] and sum(w['clipped_ge_0p989999'] for w in ws)==saved['clipped_ge_0p989999'])
    values.append(dict(click=j+1,mean_absolute_error_db=mean,passes=sum(w['within_0p1_db'] for w in ws),clipped=sum(w['clipped_ge_0p989999'] for w in ws)))
   summaries[group][model]=values
 base=Path(plan['models']['E056_ratio']['source']);w008=Path(plan['models']['W008_analytic']['source']);candidate=Path(plan['models']['W026_bank']['source']);headerchecks=[]
 for p in sorted((base/'include').rglob('*.hpp')):
  relative=p.relative_to(base);same=sha(p)==sha(candidate/relative);headerchecks.append(dict(path=str(relative),same_E056=same,same_W008=sha(w008/relative)==sha(candidate/relative)));check('non-dynamics:'+str(relative),same or p.name=='dynamics.hpp')
 check('onlydeclaredheaderdiff',sum(not r['same_E056'] for r in headerchecks)==1)
 check('conditionalnotrun',not result['conditional']['run'] and not (R/'nonclick248').exists() and not (R/'W02032-RESULT.json').exists())
 check('nownedmedia',not any(p.suffix.lower() in ['.npy','.f64','.f32','.wav','.aif','.aiff','.flac','.mp3'] for p in R.rglob('*') if p.is_file()))
 check('frozenreadonlyHEAD',subprocess.check_output(['git','rev-parse','HEAD'],cwd='PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc',text=True).strip()==plan['source_commit'])
 dump('INDEPENDENT-SCALAR-AUDIT.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_pass=True,checks=len(checks),details=checks,maximum_RMS_reduction_delta_db=maxdiff,all40_known_complete_outputs_W008_bitexact=True,all48_preclick_bitexact=True,authority_counts=authoritycounts,button_command_scalar_derivations=commands,summaries=summaries,source_headers=headerchecks,independent_standard_library_reducer=True,imports_frozen_reducer=False,audio_read_or_rendered=False))
 print('AUDIT_PASS',len(checks),authoritycounts)
if __name__=='__main__':main()
