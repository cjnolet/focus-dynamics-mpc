from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent; C=R.parent; M=C.parent
sys.path.insert(0,str(C))
from common import *

def main():
 assert not (R/'PLAN-FREEZE.json').exists()
 assert shutil.disk_usage(R).free>=4*1024**3
 b=read(C/'BASELINE.json')
 for p,h in b['source_pins'].items(): assert sha(p)==h,p
 out=R/'candidate'; (out/'include/focus').mkdir(parents=True);(out/'tools').mkdir()
 for p in (SOURCE/'include/focus').glob('*.hpp'): shutil.copyfile(p,out/'include/focus'/p.name)
 shutil.copyfile(SOURCE/'tools/core_stream.cpp',out/'tools/core_stream.cpp')
 p=out/'include/focus/dynamics.hpp';old=p.read_text();new=old
 edits=[('inputPower=outputPower=0.;gain=blend=1.;','inputPower=outputPower=0.;gain=blend=detectorMix=1.;'),
 ('        const double blendTarget=p.bypass?0.:double(p.mix)*.01;','        const double blendTarget=p.bypass?0.:double(p.mix)*.01;\n        const double detectorMixTarget=double(p.mix)*.01;'),
 ('            const double mid=.5*(input[0]+input[1]);','            const double mid=.5*(input[0]+input[1]);\n            detectorMix+=(detectorMixTarget-detectorMix)*controlSmoothing;\n            const double detectorMid=detectorMix*mid;'),
 ('analysis[b].process(mid)','analysis[b].process(detectorMid)'),
 ('double gain=1.,blend=1.,inputPower=0.,outputPower=0.;','double gain=1.,blend=1.,detectorMix=1.,inputPower=0.,outputPower=0.;')]
 for a,z in edits: assert new.count(a)==1,a;new=new.replace(a,z)
 p.write_text(new)
 (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
 # Scoped prior review: no sample outputs are inspected here.
 reviewed=[]
 for prefix in ['W038','W060','W064','W065','W066','W067','W069','W070','W071','W072','W074','W075']:
  d=next(C.glob(prefix+'-*'));f=d/('REPORT-v2.md' if prefix=='W064' else 'REPORT.md');reviewed.append(f)
 paths=[Path(p) for p in subprocess.check_output(['rg','--files',str(M),'-g','REPORT*.md','-g','*.patch','-g','!**/source*/**','-g','!**/candidate*/**','-g','!**/build/**','-g','!**/docs/**','-g','!**/trials/**'],text=True).splitlines() if not Path(p).is_relative_to(R)]
 terms=['detector excitation','detector-excitation','analysis[b].process(detectorMix','analysis[b].process(mid*','analysis[b].process(mix']
 hits=[str(p) for p in paths if any(t.lower() in p.read_text(errors='replace').lower() for t in terms)]
 assert not hits,hits
 dump(R/'NOVELTY.json',dict(complete=True,scoped_prior_files=len(paths),search_terms=terms,hits=hits,reviewed={str(p):sha(p) for p in reviewed},distinction='Scale detector excitation before analysis by independent smoothed Mix; original output dry/wet summation untouched. Earlier studies interpolated attenuation values, roots or section outputs and preserved detector independence. Scoped semantic review only, not exhaustive proof.'))
 flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(out/'include'),'-I'+str(out/'include/focus')]
 builds=[('library',flags+['-dynamiclib',str(out/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
 for name,args in builds:
  q=subprocess.run(args,capture_output=True,text=True);(R/(name+'-compile.stdout')).write_text(q.stdout);(R/(name+'-compile.stderr')).write_text(q.stderr);assert q.returncode==0,q.stderr
 prior=read(C/'W064-filter-gain-mix/PLAN-FREEZE.json');panel=prior['panel'];targets=prior['target_cases']
 assert len(panel)==51 and len(targets)==34
 pins=list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp']+reviewed+[R/p for p in ['prepare.py','run.py','minimal.cpp','minimal','libcandidate.dylib','candidate.patch','NOVELTY.json']]+[C/p for p in ['BASELINE.json','SCORER.py','common.py','W064-filter-gain-mix/PLAN-FREEZE.json','W060-mix-linearity/METADATA-PREFLIGHT.json','W066-manual-mix-linearity/METADATA-PREFLIGHT.json']]
 by={c['name']:c for c in b['cases']}
 for name in panel:
  for k in ['input','reference','baseline_output']:
   p=Path(by[name][k]);assert sha(p)==by[name][k+'_sha256'];pins.append(p)
 for p in [R/'prepare.py',R/'run.py']: ast.parse(p.read_text())
 json.dumps(dict(check=True,v=0.),allow_nan=False)
 dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W095',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_outputs_before_freeze=False,
 hypothesis='Mix may scale detector excitation upstream of analysis while retaining the ordinary outer dry/wet sum; this can violate shared-wet interpolation without gain/pole Mix.',
 equations=dict(state='detectorMix resets1, target=double(sanitized p.mix)*.01. Before each analysis sample m+=(target-m)*original20ms controlSmoothing. Bypass does not enter m.',drive='analysis[b].process(m*MID), original rectification/detectorScale/envelope/Threshold/Knee/curve law afterward.',audio='All E056 band-gain/shelf/master/outer blend/clip arithmetic unchanged; original blend still includes Bypass.',scope='Exactly five source replacements; no fitted constants, FIFO, gain/time/phase fit, priming, extra reset, per-case law or fallback.',fullwet='If all Mix100, m stays exactly1 including Bypass, so original detector and complete output are bit-identical.',candidate_count=1,fitted_parameters=0),
 out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=targets,target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),diagnostic_full248=False,
 gates=prior['gates'],selection='Use exact pre-existing51 protected+partialMix panel and34targets, no output-driven changes.',
 engineering='Before science: six rates8/44.1/48/88.2/96/192k, actual Mix state versus independent20ms recurrence within8epsilon*(n+1), detector envelopes versus separately prepared analysis/envelope replay using actualm exact; bounded m, finite gains/output, empty calls, reset,1/37/128 block identity, event-sample control response and active input onset17/API0. Fullwet everyallMix100 fixed-panel stream exact to savedE056.',
 diagnostics='All8 cached Manual/Auto Hard/Soft48/96 Mix63 with8Mix100 controls; complete streams+original9windows. Both readbacks/inputs/provenance pinned; no new vendor calls, fit, alignment or sample omission.',
 conditional_extension='Full248 only if every51-panel/target/nestedgate passes; further rootfresh/native387/ARM/state/UI/CPU acceptance separate.',
 builds=[dict(name=n,argv=a) for n,a in builds],pins={str(p):sha(p) for p in pins}))
 print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':main()
