from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, json, shutil, subprocess
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump
COMPILER=['clang++','-std=c++17','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1']
def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    for f in ['prepare.py','preflight.py','run.py','audit.py','finalize.py']:ast.parse((R/f).read_text())
    json.dumps(dict(scalar=1.,flag=True,nullable=None),allow_nan=False)
    baseline=read(ROOT/'BASELINE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    assert sha(baseline['library'])==baseline['library_sha256']
    original=(C.SOURCE/'include/focus/dynamics.hpp').read_text();needle='timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));';assert original.count(needle)==1
    runs=[]
    for pivot in [500.,125.,4000.]:
        out=R/'preflight'/str(int(pivot));out.mkdir(parents=True);shutil.copytree(C.SOURCE/'include',out/'include')
        literal=pivot.hex()+'f';header=out/'include/focus/dynamics.hpp'
        if pivot!=500.:header.write_text(original.replace(needle,'timeFactor[b]=std::max(1.f,std::sqrt('+literal+'/frequency[b]));'))
        (out/'selected_pivot.hpp').write_text('constexpr float selectedPivot='+literal+';\n')
        binary=out/'minimal';argv=COMPILER+['-O3','-I'+str(out/'include'),'-I'+str(out),str(R/'minimal.cpp'),'-o',str(binary)]
        p=subprocess.run(argv,capture_output=True,text=True);(out/'compile.stdout').write_text(p.stdout);(out/'compile.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
        p=subprocess.run([str(binary)],capture_output=True,text=True);(out/'minimal.stdout').write_text(p.stdout);(out/'minimal.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
        checks=json.loads(p.stdout);assert checks['all_pass']
        runs.append(dict(pivot_hz=pivot,cpp_literal=literal,compiler_argv=argv,header_sha256=sha(header),binary_sha256=sha(binary),checks=checks))
    out=R/'preflight'/'500';binary=out/'engineering';argv=COMPILER+['-O3','-I'+str(out/'include'),'-I'+str(out),str(R/'engineering.cpp'),'-o',str(binary)]
    p=subprocess.run(argv,capture_output=True,text=True);(out/'engineering.compile.stdout').write_text(p.stdout);(out/'engineering.compile.stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
    dump(R/'PREFLIGHT.json',dict(complete=True,python_AST_pass=True,strict_JSON_pass=True,baseline_source_and_library_hash_exact=True,baseline_library_sha256=baseline['library_sha256'],baseline_and_bound_minimal_runs=runs,conditional_engineering_compiles=True,engineering_binary_sha256=sha(binary),scientific_candidate_outputs=0))
if __name__=='__main__':main()
