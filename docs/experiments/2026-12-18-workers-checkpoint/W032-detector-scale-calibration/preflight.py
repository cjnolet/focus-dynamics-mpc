from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,importlib.util,json,shutil,subprocess
import numpy as np
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent))
import common as C
spec=importlib.util.spec_from_file_location('_w032_run',R/'run.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
baseline=C.read(R.parent/'BASELINE.json')
assert C.sha(baseline['library'])==baseline['library_sha256']
original=(C.SOURCE/'include/focus/dynamics.hpp').read_text();assert original.count(m.ORIGINAL)==1
for n in ['prepare.py','run.py','audit.py','finalize.py','preflight.py']:ast.parse((R/n).read_text())
json.dumps(dict(ok=True,actual=float(np.float32(.9)),bits=int(np.float32(.9).view(np.uint32))),allow_nan=False)
runs=[]
for label,value in [('baseline',1.00953175),('lower',.9),('upper',1.1)]:
    out=R/'preflight'/label;out.mkdir(parents=True)
    shutil.copytree(C.SOURCE/'include',out/'include')
    header=out/'include/focus/dynamics.hpp';actual=float(np.float32(value));literal=format(actual,'.9g')+'f'
    if label!='baseline':header.write_text(original.replace(m.ORIGINAL,'static constexpr float detectorScale='+literal+';'))
    else:assert C.sha(header)==C.sha(C.SOURCE/'include/focus/dynamics.hpp')
    (out/'selected_scale.hpp').write_text('constexpr float selectedScale='+literal+';\n')
    binary=out/'minimal'
    m.compile_program(m.COMPILER+['-O3','-I'+str(out/'include'),'-I'+str(out),str(R/'minimal.cpp'),'-o',str(binary)],out/'minimal')
    p=subprocess.run([str(binary)],capture_output=True,text=True,timeout=120)
    (out/'minimal.stdout').write_text(p.stdout);(out/'minimal.stderr').write_text(p.stderr)
    checks=json.loads(p.stdout);assert p.returncode==0 and checks['all_pass']
    runs.append(dict(label=label,requested=value,actual_float=actual,float_bits=int(np.float32(value).view(np.uint32)),header_sha256=C.sha(header),binary_sha256=C.sha(binary),checks=checks))
C.dump(R/'PREFLIGHT.json',dict(complete=True,passed=True,runs=runs,exact_baseline_library_sha256=baseline['library_sha256'],scientific_reference_outputs_so_far=0,script_parse_and_strict_JSON_pass=True))
print('PREFLIGHT_PASS',flush=True)
