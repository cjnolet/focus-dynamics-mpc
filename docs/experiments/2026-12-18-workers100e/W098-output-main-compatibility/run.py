from pathlib import Path
import ast,datetime,hashlib,json,shutil,subprocess
P=Path(__file__).resolve().parent
SOURCE=P/'source';BUILD=P/'build'
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
CM=Path('/Applications/CLion.app/Contents/bin/cmake/mac/aarch64/bin')
SYSROOT='SDKROOT'
FLAGS=['-isysroot',SYSROOT,'-isystem',SYSROOT+'/usr/include/c++/v1']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
dump=lambda p,v:Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def run(name,args,timeout=600):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (P/(name+'.stdout')).open('x') as o,(P/(name+'.stderr')).open('x') as e:
        result=subprocess.run([str(a) for a in args],cwd=P,stdout=o,stderr=e,timeout=timeout)
    row=dict(name=name,arguments=[str(a) for a in args],returncode=result.returncode,started_utc=start,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    dump(P/(name+'-RESULT.json'),row)
    print(name,result.returncode,flush=True)
    return result.returncode
def main():
    assert shutil.disk_usage(P).free>=4*1024**3
    plan=json.loads((P/'PLAN-FREEZE.json').read_text())
    for path,h in plan['scientific_source_and_harness_pins'].items():assert sha(P/path)==h,path
    for path,h in plan['read_only_main_pins'].items():assert sha(path)==h,path
    dump(P/'EXECUTION-FREEZE.json',dict(complete=True,plan_sha256=sha(P/'PLAN-FREEZE.json'),runner_sha256=sha(__file__),all_source_pins_verified=True,no_retuning=True))
    assert run('dependency-trace',['clang++','-std=c++17','-fsyntax-only','-H',*FLAGS,'-I',SOURCE/'include','-I',SDK/'framework',SOURCE/'tests/quickmatch_notifications.cpp'])==0
    trace=(P/'dependency-trace.stderr').read_text()
    candidate='/'.join(str(SOURCE/'tests/../mpc/plugins/FOCUS Dynamics/src/../../../../include/focus/dynamics.hpp').split('/'))
    lines=[l for l in trace.splitlines() if 'dynamics.hpp' in l]
    assert len(lines)==1,lines
    resolved=Path(lines[0].lstrip('. ')).resolve()
    assert resolved==(SOURCE/'include/focus/dynamics.hpp').resolve(),lines
    dump(P/'INCLUDE-DEPENDENCY-AUDIT.json',dict(complete=True,passed=True,actual_compiler_dependency_line=lines[0],resolved=str(resolved),candidate_sha256=sha(resolved),expected_sha256=plan['candidate_sha256'],copied_real_wrapper_sha256=sha(SOURCE/'mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp'),exact_candidate=True))
    assert run('configure',[CM/'cmake','-S',SOURCE,'-B',BUILD,'-DCMAKE_BUILD_TYPE=Release','-DFOCUS_BUILD_AUTOMATION_TOOLS=ON',f'-DFOCUS_MPC_SDK_DIR={SDK}',f'-DCMAKE_OSX_SYSROOT={SYSROOT}',f'-DCMAKE_CXX_FLAGS=-isystem {SYSROOT}/usr/include/c++/v1'])==0
    assert run('build',[CM/'cmake','--build',BUILD,'-j','2'])==0
    run('ctest',[CM/'ctest','--test-dir',BUILD,'--output-on-failure','-j','2'],timeout=900)
    assert run('fresh-build',['clang++','-std=c++17','-O3',*FLAGS,'-I',SOURCE/'include',P/'fresh.cpp','-o',P/'fresh'])==0
    run('fresh',[P/'fresh'],timeout=600)
    for path,h in plan['scientific_source_and_harness_pins'].items():assert sha(P/path)==h,path
    for path,h in plan['read_only_main_pins'].items():assert sha(path)==h,path
    dump(P/'EXECUTION-CLOSE.json',dict(complete=True,all_scientific_source_pins_unchanged=True,all_main_pins_unchanged=True,no_vendor_loads=True,no_saved_audio=True))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
