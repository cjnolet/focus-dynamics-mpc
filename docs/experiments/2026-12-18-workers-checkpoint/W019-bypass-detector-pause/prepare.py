from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import ast,difflib,shutil,subprocess
R=Path(__file__).resolve().parent
W10=R.parent/'W010-bypass-gain-clock'
assert shutil.disk_usage(R).free>=4*1024**3
baseline=read(R.parent/'BASELINE.json')
for p,h in baseline['source_pins'].items():assert sha(p)==h,p
for p,h in read(W10/'CANDIDATE-FREEZE.json')['source_pins'].items():assert sha(p)==h,p
pins={}
for p in [R.parent/'CHARTER.md',R.parent/'BASELINE.json',R.parent/'common.py',R.parent/'SCORER.py',Path(__file__).resolve(),R/'run_science.py',R/'run_engineering.py',R/'run_compatibility.py',R/'finalize.py',R/'detector_pause_engineering.cpp']:
    pins[str(p)]=sha(p)
for lane in ['W010-bypass-gain-clock','W013-bypass-wet-target-latch','W014-bypass-nested-ceiling','W016-bypass-output-only-latch']:
    for n in ['REPORT.md','RESULT.json','CANDIDATE-FREEZE.json']:
        p=R.parent/lane/n;pins[str(p)]=sha(p)
for oracle,count in [('oracle01-bypass',10),('oracle04-bypass-makeup',8)]:
    O=R.parent/oracle
    for n in ['reference/capture-plan.json','RESULTS.json']:
        p=O/n;pins[str(p)]=sha(p)
    payload=read(O/'reference/capture-plan.json');assert len(payload['cases'])==count
    old={c['name']:c for c in read(O/'RESULTS.json')['cases']}
    for c in payload['cases']:
        raw=Path(old[c['name']].get('reference_raw_file',O/'reference'/(c['name']+'-reference.f32')))
        for p in [Path(c['input']),raw]:pins[str(p)]=sha(p)
for p in R.glob('*.py'):ast.parse(p.read_text())
json.dumps(dict(valid=True,finite=0.),allow_nan=False)
dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W019',before_first_candidate_output=True,baseline_commit=baseline['main_commit'],hypothesis='Requested Bypass pauses sidechain analysis/envelope/bandGain clocks while audio shelves and W010 target-latched mastergain continue.',exact_model=dict(base='EXACT W010 combined gain target latch, continuous 20ms gain smoother, requestedBypass m-squared blend; no W013/W014/W016 changes.',paused='While p.bypass skip ONLY the entire 16-band analysis.process(mid), energy envelope and bandGain loop. Hold all analysis filter states, energy and bandGain.',continuing='ThresholdDrive/ThresholdAmplitude/Knee 20ms states continue; Speed and curve setters continue. Audio shelves process current input with held bandGain; mastergain moves toward latched combinedtarget. Meter/reduction readout clock continues.',initial='Initially bypassed analysis/energy remain reset, bandGain remains unity. W010 gain target unity and blend0 initialization retained.',excluded='No all-wet target latch, nested ceiling, pause audiofilters, reset, fitted/added constant, FIFO, staging or added delay.'),no_sweep_or_fallback=True,data_status='Oracle01 10 and rootOracle04 8 plus canonical248 are SEEN development. W018 new MID-history references have NOT been read; root independently compares later.',execution_order=dict(oracle01=10,oracle04=8,canonical=baseline['default_panel'],conditional248='Only after both oracle regression gates, oracle01 >=1percent ABS/RR useful improvement vsE056, engineering+active identity, default19 unchanged sharedSCORER regression+zero-fraction bypass target gates.'),gates=dict(strict='Retain every baseline RR AND peak<=1e-4 record.',material='Perrecord RR/peak increase<=max(.001,.05baseline)+1e-10RR/1e-8peak.',clipping='No percase increased unexpected absY>=.989999 or legacy.99 with absRef<.9.',means='Primary and nested ABS/RR/peak nonincreasing within1e-10/1e-10/1e-8.',useful='Oracle01 fullmean ABS AND RR >=1percent lower versusE056.',canonical_target='live-bypass fractions0; fullABS/RR/peak nonincreasing.'),chronology='fresh-knee09 Bypass128352..184992; control-3-post20ms184992..186912 is LEAVE Bypass with simultaneous Output/Auto/Mix/other edits; retain guard and all records.',engineering='Pause-state invariant incl initial Bypass, continuous controls/gain/audiofilters, resume first sample, blocks1/37/128/511, reset/fresh/zero block, no allocations, CAPI0, core/controls/stability normal+ASanUBSan, active-baseline identity.',protocol='Freshcore per original raw128 stream shortened only original bounds; full waves/windows no gain/time/phasefit/alignment/masks/resampling/reset/priming/clipped omission; scalar only candidate audio discarded casewise.',limits='No Waves/ref calls, Git/device/production changes, native387/ARM/UI/state/hardware/listening acceptance.',pins=pins))
(R/'source/include/focus').mkdir(parents=True)
for q in (SOURCE/'include/focus').glob('*.hpp'):shutil.copyfile(q,R/'source/include/focus'/q.name)
p=R/'source/include/focus/dynamics.hpp';old=p.read_text();w10=(W10/'source/include/focus/dynamics.hpp').read_text()
start='            for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);'
assert w10.count(start)==1
new=w10.replace(start,'            if(!p.bypass)for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);')
p.write_text(new)
for q in (R/'source/include/focus').glob('*.hpp'):
    if q.name!='dynamics.hpp':assert sha(q)==sha(SOURCE/'include/focus'/q.name)
for name,a in [('candidate.patch',old),('from-W010.patch',w10)]:
    (R/name).write_text(''.join(difflib.unified_diff(a.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(R/'source/include')]
builds=[dict(name='libcandidate.dylib',argv=flags+['-dynamiclib',str(SOURCE/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')])]
for name,file in [('core','live_dynamics.cpp'),('controls','live_controls_observed.cpp'),('stability','live_stability.cpp'),('detector-engineering',None)]:
    for sanitized in [False,True]:
        n=name+('-sanitized' if sanitized else '')
        sources=[str(SOURCE/'tests'/file)] if file else [str(R/'detector_pause_engineering.cpp'),str(SOURCE/'tools/core_stream.cpp')]
        builds.append(dict(name=n,argv=flags+(['-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else [])+sources+['-o',str(R/n)]))
dump(R/'CANDIDATE-FREEZE.json',dict(complete=True,before_first_candidate_output=True,plan_sha256=sha(R/'PLAN-FREEZE.json'),source_pins={str(p):sha(p) for p in sorted((R/'source/include/focus').glob('*.hpp'))},patch_sha256=sha(R/'candidate.patch'),from_w010_patch_sha256=sha(R/'from-W010.patch'),builds=builds))
for b in builds:
    r=subprocess.run(b['argv'],capture_output=True,text=True)
    (R/(b['name']+'.compile.stdout')).write_text(r.stdout);(R/(b['name']+'.compile.stderr')).write_text(r.stderr)
    assert r.returncode==0,(b['name'],r.stderr)
dump(R/'CANDIDATE-BUILDS.json',dict(complete=True,before_science=True,artifacts={b['name']:sha(R/b['name']) for b in builds}))
dump(R/'SCORER-PLAN.json',dict(library=str(R/'libcandidate.dylib'),out=str(R/'currentmain-scoring'),panel=baseline['default_panel'],target_cases=['live-bypass-steps-r48000'],target=dict(min_absolute_rms_fraction=0.,min_relative_rms_fraction=0.),diagnostic_full248=False,pins={str(R/n):sha(R/n) for n in ['PLAN-FREEZE.json','CANDIDATE-FREEZE.json','CANDIDATE-BUILDS.json','libcandidate.dylib']}))
print('W019 candidate+library+gates frozen before science',flush=True)
