from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime, hashlib, json, os, shutil, subprocess, time
R=Path(__file__).resolve().parent
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def command(name,argv,env=None,timeout=1200):
    name='corrected-'+name
    assert shutil.disk_usage(R).free>4*1024**3
    start=time.monotonic()
    with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:
        p=subprocess.run(argv,cwd=R,env=env,stdout=out,stderr=err,timeout=timeout)
    row=dict(name=name,argv=argv,returncode=p.returncode,seconds=time.monotonic()-start)
    dump(name+'-EXIT.json',row);print(name,p.returncode,flush=True)
    return row

def main():
    plan=json.loads((R/'PLAN-FREEZE.json').read_text())
    for p,h in plan['pins'].items():assert sha(p)==h,p
    source=json.loads((R/'SOURCE-FREEZE.json').read_text())
    for rel,h in source['sourcepins'].items():assert sha(R/'source'/rel)==h,rel
    flags=['clang++','-std=c++17','-O1','-g','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
    rows=[]
    for variant,extra in [('normal',[]),('asan-ubsan',['-fsanitize=address,undefined','-fno-omit-frame-pointer']),('tsan',['-fsanitize=thread','-fno-omit-frame-pointer'])]:
        exe=R/('focused-'+variant+'-frozen')
        row=command('compile-'+variant,flags+extra+[str(R/'focused_snapshot_corrected.cpp'),'-o',str(exe)],timeout=240);rows.append(row)
        if row['returncode']:
            dump('EXECUTION-CORRECTED.json',dict(complete=False,phase='compile-'+variant,rows=rows));return
        env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1',TSAN_OPTIONS='halt_on_error=1')
        row=command('focused-'+variant,[str(exe)],env=env);rows.append(row)
        if row['returncode']:
            dump('EXECUTION-CORRECTED.json',dict(complete=False,phase='focused-'+variant,rows=rows));return
        assert json.loads((R/('corrected-focused-'+variant+'.stdout')).read_text())['all_pass']
        assert not (R/('corrected-focused-'+variant+'.stderr')).read_text()
    env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
    row=command('sdk-build-all',[sys.executable,str(SDK/'tools/build.py'),str(R/'source/mpc/plugins/FOCUS Dynamics'),'--target','all','--no-ui'],env=env,timeout=600);rows.append(row)
    if row['returncode']:
        dump('EXECUTION-CORRECTED.json',dict(complete=False,phase='sdk-build-all',rows=rows));return
    row=command('compile-native-helper',flags+[str(R/'native_quickmatch.cpp'),'-o',str(R/'native_quickmatch')],timeout=240);rows.append(row)
    if row['returncode']:
        dump('EXECUTION-CORRECTED.json',dict(complete=False,phase='compile-native-helper',rows=rows));return
    lib=R/'source/mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib'
    dump('BUILD.json',dict(complete=True,library=str(lib),library_sha256=sha(lib),helper_sha256=sha(R/'native_quickmatch'),frozen_plan_sha256=sha(R/'PLAN-FREEZE.json')))
    row=command('native',[str(R/'native_quickmatch'),str(lib)]);rows.append(row)
    dump('EXECUTION-CORRECTED.json',dict(complete=True,phase='native',rows=rows,all_commands_zero=all(x['returncode']==0 for x in rows),plan_sha256=sha(R/'PLAN-FREEZE.json')))
if __name__=='__main__':main()
