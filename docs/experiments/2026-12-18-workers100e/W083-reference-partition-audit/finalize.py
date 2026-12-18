"""Cached-only W083 report seal after root acquisition. Never launches a host."""
from pathlib import Path
import argparse, importlib.util, sys
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('_w083_protocol',Path(__file__).with_name('protocol.py'));P=importlib.util.module_from_spec(s);s.loader.exec_module(P)

def main(path):
 P.verify();src=P.read(path);assert src['complete'] and src['worker']=='W083'
 assert src['worker_vendor_loads']==0 and src['new_reference_configurations']==6
 assert P.read(P.R/'ENGINEERING.json')['all_pass']
 # Independent cached uint32/onset check without regenerating any model output.
 prop=P.read(P.R/'CAPTURE-PROPOSAL.json');acq=P.read(src['acquisition_manifest']);checks=[]
 for c,q,row in zip(prop['cases'],acq['cases'],src['cases']):
  assert c['name']==q['name']==row['name']
  assert P.sha(q['reference_raw'])==q['reference_raw_sha256']
  y=P.np.fromfile(q['reference_raw'],P.np.float32).reshape(-1,2)
  r=P.np.fromfile(c['original_reference_raw'],P.np.float32).reshape(-1,2)
  x=P.np.load(c['input'],allow_pickle=False)
  raw=P.delta(y,r);assert raw==row['full']
  assert P.onset_record(x,y,r)==row['onset'];checks.append(dict(name=c['name'],full_metric_exact=True,onset_exact=True))
  del x,y,r
 P.dump(P.R/'CACHED-CROSSCHECK.json',dict(complete=True,cases=checks,root_reference_result_sha256=P.sha(path),vendor_loads=0,saved_audio=0))
 P.dump(P.R/'RESULT.json',src|dict(root_reference_result=str(Path(path).resolve()),root_reference_result_sha256=P.sha(path),
  cached_crosscheck=str(P.R/'CACHED-CROSSCHECK.json'),scientific_coverage='2cachedinputprograms x3newpartitions;1cached128validation',
  engineering_pass=True,source_or_device_changes=0))
 draft=P.R/'REPORT.md';(P.R/'REPORT-PRECAPTURE.md').write_text(draft.read_text())
 lines=['# W083 process-call partition audit','',src['verdict']+'.','',
  'The patched host128 replay matched the complete original96k automation uint32-exact before six once-only new configurations. No reference loads were performed by this worker. All original event frames and prepare maximum128 were retained.','',
  '| Original program | Rate | Partition | Different channel samples | RR vs128 | Peak error vs128 | API unchanged |',
  '|---|---:|---|---:|---:|---:|---|']
 for q in src['cases']:
  d=q['full'];lines.append(f"| {q['original']} | {q['rate']} | {q['pattern']} | {d['different_channel_samples']} | {d['relative_rms']:.12g} | {d['peak_error']:.12g} | {q['API_unchanged']} |")
 losses=sum(len(q['original_strict_core_window_losses']) for q in src['cases'])
 shifts=[dict(case=q['name'],threshold=t,shift=v['output_minus_cached128']) for q in src['cases'] for t,v in q['onset'].items() if v['output_minus_cached128'] not in (0,None)]
 lines+=['',f"All original windows strict vs128: {src['all_original_windows_strict']}. Original strict FOCUS/reference window losses caused by changing reference partition: {losses}. Nonzero onset shifts relative to128: {len(shifts)} (thresholds0,1e-9,1e-8 retained separately in RESULT.json). API before/after/final is reported separately from signal onset and causal filter/envelope phase.",'',
  'Engineering: eight FOCUS streams /627,321 process calls; all six varied-partition outputs bit-identical to their128 stream. A synthetic causal128-frame delay is detected; a causal shape change retaining onset is not classified as added signal delay. Invalid partition schemas and wrong normalized readbacks are rejected. The host source/preprocessed-own-main proof preserves create/config/prepare maximum128 and changes only process partition selection plus scalar schedule metadata.','',
  'All raw frames and every original named window were scored, retaining exact bit counts and ABS/RR/peak/strict1e-4 plus original FOCUS/reference errors. No sample alignment, resampling, gain/time/phase fitting, extra reset/priming, inserted delay or FIFO was used. ROOT-READY-REQUEST.json, PLAN-FREEZE.json and HOST-BUILD.json pin source, binary, configuration, originals and controls before outputs. CACHED-CROSSCHECK.json independently reproduces full metrics and onset from saved root references.','',
  'Coverage is two existing cached input/control programs and six new configurations, with no independent new inputs. The outcome identifies only the tested contract; it is not full input-domain invariance, hidden architecture, native387/ARM/state/UI/device/CPU/listening/hardware-roundtrip or sonic-identity acceptance. No DSP candidate or production/device source changes. No candidate audio retained.']
 draft.write_text('\n'.join(lines)+'\n')
 files=sorted(p for p in P.R.iterdir() if p.is_file() and p.name!='FINAL-PINS.json')
 P.dump(P.R/'FINAL-PINS.json',dict(complete=True,worker='W083',all_writers_closed=True,
  own_files={str(p):P.sha(p) for p in files},root_acquisition=str(Path(src['acquisition_manifest']).resolve()),
  root_acquisition_sha256=P.sha(src['acquisition_manifest']),root_reference_result=str(Path(path).resolve()),root_reference_result_sha256=P.sha(path)))
 print('W083_FINALIZED',src['verdict'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('result');main(a.parse_args().result)
