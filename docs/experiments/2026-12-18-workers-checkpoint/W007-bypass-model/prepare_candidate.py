from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import shutil, difflib, subprocess, ast
R=Path(__file__).resolve().parent
assert shutil.disk_usage(R).free>=4*1024**3
(R/'source/include/focus').mkdir(parents=True)
for p in sorted((SOURCE/'include/focus').glob('*.hpp')):shutil.copyfile(p,R/'source/include/focus'/p.name)
p=R/'source/include/focus/dynamics.hpp';old=p.read_text();new=old
new=new.replace('gain+=(gainTarget-gain)*controlSmoothing;','if(!p.bypass)gain+=(gainTarget-gain)*controlSmoothing;')
new=new.replace('blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);','blend+=(blendTarget-blend)*controlSmoothing;\n            const double outputBlend=p.bypass?blend*blend:blend;')
new=new.replace('input[c]+blend*(gain*wet[c]-input[c])','input[c]+outputBlend*(gain*wet[c]-input[c])')
assert old!=new and new.count('outputBlend')==2
p.write_text(new)
(R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(R/'source/include')]
builds=[dict(name='libcandidate.dylib',argv=flags+['-dynamiclib',str(SOURCE/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')])]
for name,file in [('core','live_dynamics.cpp'),('controls','live_controls_observed.cpp'),('stability','live_stability.cpp')]:
    for sanitized in [False,True]:
        nm=name+('-sanitized' if sanitized else '')
        builds.append(dict(name=nm,argv=flags+(['-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else [])+[str(SOURCE/'tests'/file),'-o',str(R/nm)]))
freeze=dict(complete=True,worker='W007',before_first_candidate_outputs=True,before_any96k_samples=True,calibrated_parameters=0,
    chosen_model='The ordinary Mix blend m is one20ms state targeting0duringBypass or requestedMix whileactive. Effective audio blend is m² whilebypassed and m whileactive. Final linear gain g retains its previous value whilebypassed, and resumes its existing20ms requestedOutput+AutoGain smoother whileactive. All other DSP unchanged.',
    explanation='On settled enteringBypass p→p² creates measured partialMix jump; m² has10ms exponential despite m20ms. On rapid reversal removing or applying the square uses current m with no reset. Gainfreeze explains oldgain sign on later leave after Output edits.',
    model_class_interpretation='A causal product of two identical Mix clock factors duringBypass; no added state, edge snapshot, timing fit or new target constant. This specializes the predeclared atmost3state clock/product class to oneMixstate and gainfreeze.',
    gate='All5train48k must improve meanABS/RR90percent with0strict/material/count failures before reserved96k. Run existing3tests normal/sanitized before default19 and conditional248.',
    source_pins={str(q):sha(q) for q in sorted((R/'source/include/focus').glob('*.hpp'))},
    pins={str(R/'PLAN-FREEZE.json'):sha(R/'PLAN-FREEZE.json'),str(R/'EXECUTION-FREEZE.json'):sha(R/'EXECUTION-FREEZE.json'),str(R/'TRAINING-TRAJECTORY.json'):sha(R/'TRAINING-TRAJECTORY.json'),str(R/'candidate.patch'):sha(R/'candidate.patch'),str(Path(__file__).resolve()):sha(__file__)},builds=builds)
dump(R/'CANDIDATE-FREEZE.json',freeze)
for b in builds:
    result=subprocess.run(b['argv'],capture_output=True,text=True)
    (R/(b['name']+'.compile.stdout')).write_text(result.stdout)
    (R/(b['name']+'.compile.stderr')).write_text(result.stderr)
    assert result.returncode==0,b['name']
dump(R/'CANDIDATE-BUILDS.json',dict(complete=True,artifacts={b['name']:sha(R/b['name']) for b in builds}))
