from pathlib import Path
import ast,datetime,hashlib,json,math,subprocess
R=Path(__file__).resolve().parent;C=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
 plan=read(R/'PLAN-FREEZE.json');science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json');base=read(C/'BASELINE.json');by={c['name']:c for c in base['cases']}
 for p,h in plan['pins'].items():assert sha(p)==h,p
 for p,h in base['source_pins'].items():assert sha(p)==h,p
 rows={};strict=[];material=[];clips=[];positive=zero=total=0
 for name,pin in science['cases'].items():
  p=Path(pin['path']);assert sha(p)==pin['sha256'];row=read(p);rows[name]=row
  assert row['baseline']==by[name]['baseline']
  for i,(a,z) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
   for k in ['kind','label','bounds','quantity']:assert a.get(k)==z.get(k)
   assert z['strict']==(z['relative_rms']<=1e-4 and z['peak_error']<=1e-4)
   assert all(math.isfinite(z[k]) for k in ['absolute_rms','relative_rms','peak_error'])
   if a['strict'] and not z['strict']:strict.append((name,i))
   if any(z[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append((name,i))
   positive+=any(z[k]>a[k] for k in ['absolute_rms','relative_rms','peak_error']);zero+=z['reference_zero_energy'];total+=1
  for conv,n in row['baseline']['unexpected_clipped_channel_samples'].items():
   if row['candidate']['unexpected_clipped_channel_samples'][conv]>n:clips.append((name,conv))
 assert strict==[(v['case'],v['record']) for v in science['strict_losses']]
 assert material==[(v['case'],v['record']) for v in science['material_regressions']]
 assert clips==[(v['case'],v['convention']) for v in science['clipping_count_increases']]
 maxdiff=0.
 for label,names in [('panel',plan['panel']),('target',plan['target_cases'])]:
  for version in ['baseline','candidate']:
   for key in ['absolute_rms','relative_rms','peak_error']:
    m=math.fsum(rows[n][version]['records'][0][key] for n in names)/len(names);d=abs(m-panel[label+'_means'][version][key]);maxdiff=max(maxdiff,d);assert d<1e-14
 nm=subprocess.check_output(['nm','-gU',str(R/'libcandidate.dylib')],text=True)
 symbols=[s.split()[-1] for s in nm.splitlines() if s.strip()]
 assert sorted(symbols)==sorted('_focus_core_'+x for x in ['new','free','latency','process','reset'])
 source=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc');diff=[]
 for p in (R/'candidate/include/focus').glob('*.hpp'):
  if sha(p)!=sha(source/'include/focus'/p.name):diff.append(p.name)
 assert diff==['dynamics.hpp'];assert sha(R/'candidate/tools/core_stream.cpp')==sha(source/'tools/core_stream.cpp')
 audit=dict(complete=True,all_pass=True,full_streams=len(rows),overlapping_records=total,strict_loss_count=len(strict),material_count=len(material),clipping_entries=len(clips),positive_delta_records=positive,zero_reference_records=zero,fsum_mean_max_difference=maxdiff,source_changed_headers=diff,CABI_only_symbols=symbols,source_pins_unchanged=True,limits='Same worker standard-library saved-scalar/source audit; not another reference render or independent reviewer.')
 dump(R/'SCALAR-SOURCE-AUDIT.json',audit)
 diag=read(R/'PROBE-DIAGNOSTIC.json');drows=diag['cases'];assert len(drows)==16
 dr=[]
 for d in drows:
  o,n=d['baseline']['records'][0],d['candidate']['records'][0]
  dr.append(dict(case=d['case'],mode=d['mode'],rate=d['rate'],mix=d['mix'],baseline_RR=o['relative_rms'],candidate_RR=n['relative_rms'],baseline_peak=o['peak_error'],candidate_peak=n['peak_error'],bitexact=d['candidate_baseline_bitexact']))
 assert all(d['bitexact'] for d in dr if d['mix']==100)
 result=dict(complete=True,worker='W095',experiment_count=1,verdict='REJECT_PROSPECTIVE_TEST',development_eligible=False,production_acceptance=False,scientific_result='science/RESULT.json',scientific_result_sha256=sha(R/'science/RESULT.json'),coverage=science['coverage'],overlapping_records=total,strict_losses=len(strict),material_records=len(material),clipping_case_count=len(set(n for n,c in clips)),clipping_convention_entries=len(clips),invalid_cases=len(science['invalid_cases']),target_means=panel['target_means'],panel_means=panel['panel_means'],primary_target_pass=False,full248_evaluated=False,
 engineering=read(R/'MINIMAL-ENGINEERING.json'),fullwet_identity=dict(cached_streams=len(read(R/'FULLWET-IDENTITY.json')['cases']),channel_samples=sum(d['channel_samples'] for d in read(R/'FULLWET-IDENTITY.json')['cases']),all_bitexact=True),diagnostic=dict(cached_streams=16,original_records=sum(len(d['candidate']['records']) for d in drows),Mix100_all8_bitexact=True,summary=dr),audit=audit,setup_correction='Original post-science optional diagnostic lookup KeyError retained in DIAGNOSTIC-SETUP-CORRECTION-FREEZE.json; new diagnostic_v2 joins exact immutable root acquisition paths. Source/equations/scientific panel/gates unchanged. No fallback.',candidate_audio_saved=0,new_reference_calls=0,source_or_Git_or_device_changes=0,conclusion='This one Mix-scaled detector-input law fails; no general exclusion or identification of Mix-dependent detector behavior follows.',limits='Seen-development nominal core only; no fresh/native387/ARM/state/UI/hardwareCPU/listening acceptance. Main5315 QuickMatch bank and387wrapper untouched; API/onset0 is distinct from causal phase or hardware roundtrip.')
 dump(R/'RESULT.json',result)
 t=panel['target_means'];p=panel['panel_means'];eng=result['engineering']
 table='\n'.join('| '+str(d['mode'])+' '+str(d['rate'])+' | '+format(d['baseline_RR'],'.9g')+' | '+format(d['candidate_RR'],'.9g')+' |' for d in dr if d['mix']==63)
 report=f"""# W095 — Mix-scaled detector excitation

**Rejected.** One fixed upstream detector-input law worsens the34-target ABS mean by{100*(t['candidate']['absolute_rms']/t['baseline']['absolute_rms']-1):.6f}% and RR by{100*(t['candidate']['relative_rms']/t['baseline']['relative_rms']-1):.6f}%. It has0 strict losses,526 material records and increased unexpected clipping in12 streams. No model retune or fallback occurred; full248 and further native/ARM qualification are skipped.

The new independent Mix state resets to1 and follows the existing20ms event-sample recurrence toward sanitized Mix/100. Each analysis filter receives `m*MID`; rectification, envelopes, Threshold/Knee/curve, band gains, E056 shelves, master, original outer dry/wet blend and limiter stay unchanged. Bypass does not enter the new Mix state. This differs from previous effective-gain/pole/section-output Mix studies, which preserved detector independence. Five exact source replacements affect isolated dynamics.hpp only; all7 other headers and the CABI transport match scientific E056. There are no fitted constants, added audio/control staging queues, alignment, gain/time/phase fits, resampling or extra resets. The scoped prior-report/patch review is retained in NOVELTY.json.

| Full-stream mean | E056 | W095 |
| --- | ---: | ---: |
| Target ABS | {t['baseline']['absolute_rms']:.12g} | {t['candidate']['absolute_rms']:.12g} |
| Target RR | {t['baseline']['relative_rms']:.12g} | {t['candidate']['relative_rms']:.12g} |
| Target peak | {t['baseline']['peak_error']:.12g} | {t['candidate']['peak_error']:.12g} |
| Panel ABS | {p['baseline']['absolute_rms']:.12g} | {p['candidate']['absolute_rms']:.12g} |
| Panel RR | {p['baseline']['relative_rms']:.12g} | {p['candidate']['relative_rms']:.12g} |
| Panel peak | {p['baseline']['peak_error']:.12g} | {p['candidate']['peak_error']:.12g} |

The pre-frozen51-stream panel preserves2072 original named records plus2 supplemental aliases and51 full records:2125 overlapping records. All44 zero-reference flags and{positive} positive-delta records remain. Both.989999 and legacy.99 clip conventions are retained;24 entries describe12 streams. Full waveforms and all original windows remain, including clipped samples. Macro means never waive regression failures.

The16 cached diagnostic streams cover Manual/Auto × Hard/Soft ×48/96kHz at Mix63 and100. All8 Mix100 controls are bit-exact. Mix63 results:

| Probe | E056 RR | W095 RR |
| --- | ---: | ---: |
{table}

This rejects the one fixed detector-excitation law; it does not establish that all Mix-dependent detector behavior is absent, identify vendor architecture or supply a production correction.

Engineering passes24576 independent Mix recurrence checks (max error{eng['max_mix_error']:.6g}, budget8epsilon*(sampleIndex+1)),393216 separate analysis/envelope replays,417792 finite/domain checks,12 block comparisons,12 reset/reproducibility checks,6 empty calls,6 event-sample response checks and6 active impulse onset17/API0 checks across8/44.1/48/88.2/96/192kHz. Actual fullwet identity passes14 cached streams/{result['fullwet_identity']['channel_samples']} channel samples including Bypass. `nm -gU` exports exactly five CABI functions, preventing accidental C++ cross-library symbol sharing. The same-worker standard-library saved-scalar/source audit reproduces all gates and means (max fsum difference{maxdiff:.6g}); it is not a separate reference renderer or independent reviewer.

The original frozen run completed engineering/fullwet/51-stream science, then stopped in its optional diagnostic lookup because W066's precapture metadata lacks the later reference100 path. DIAGNOSTIC-SETUP-CORRECTION-FREEZE.json retains that KeyError and the completed scientific rejection. Additive diagnostic_v2.py joins the exact unchanged root oracle10 acquisition by case name. The corrected diagnostic completes all16 streams; no scientific source, controls, gates, windows, reference or candidate was changed.

Only this lane was written. No Waves load, new reference, source/main/Git/device change, subagent, saved candidate audio or full output corpus. Main's5315 QuickMatch and387-parameter wrapper remain untouched. API/onset0 does not measure hardware roundtrip or eliminate causal analysis/envelope phase. Fresh/native387/ARM/state/UI/hardwareCPU/listening and audible identity remain untested; no promotion is requested.
"""
 (R/'REPORT.md').write_text(report)
 for p,h in plan['pins'].items():assert sha(p)==h,p
 files=[p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json']
 dump(R/'FINAL-PINS.json',dict(complete=True,worker='W095',all_writers_closed=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),file_count=len(files),pins={str(p):sha(p) for p in sorted(files)},initial_pins_unchanged=True,source_pins_unchanged=True,candidate_audio_saved=0,new_reference_calls=0))
 print('SEALED',sha(R/'FINAL-PINS.json'),'records',total,'material',len(material),'clips',len(clips))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
