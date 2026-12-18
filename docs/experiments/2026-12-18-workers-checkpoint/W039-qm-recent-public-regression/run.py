from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, time
LANE=Path(__file__).resolve().parent
CMAKE='/Applications/CLion.app/Contents/bin/cmake/mac/aarch64/bin/cmake'
CTEST='/Applications/CLion.app/Contents/bin/cmake/mac/aarch64/bin/ctest'
SDK='PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk'
SYSROOT='SDKROOT'
rows=[]
def run(name,args,sanitized=False):
    assert shutil.disk_usage(LANE).free>4*1024**3
    env=os.environ.copy()
    if sanitized:
        env['ASAN_OPTIONS']='detect_leaks=0:halt_on_error=1'
        env['UBSAN_OPTIONS']='halt_on_error=1:print_stacktrace=1'
    started=time.monotonic()
    with (LANE/(name+'.stdout')).open('w') as out,(LANE/(name+'.stderr')).open('w') as err:
        p=subprocess.run(args,stdout=out,stderr=err,env=env)
    rows.append(dict(name=name,argv=args,returncode=p.returncode,seconds=time.monotonic()-started))
    (LANE/'EXECUTION.json').write_text(json.dumps(dict(rows=rows),indent=2,allow_nan=False)+'\n')
    print(name,p.returncode,round(rows[-1]['seconds'],3),flush=True)
    if p.returncode: raise RuntimeError(name)
normal=LANE/'build-normal'
san=LANE/'build-asan-ubsan'
base=[CMAKE,'-S',str(LANE/'source'),'-DCMAKE_CXX_COMPILER=/usr/bin/clang++','-DCMAKE_OSX_SYSROOT='+SYSROOT,'-DCMAKE_BUILD_TYPE=Release']
run('normal-configure',base+['-B',str(normal),'-DFOCUS_MPC_SDK_DIR='+SDK,'-DCMAKE_CXX_FLAGS=-isystem '+SYSROOT+'/usr/include/c++/v1'])
run('normal-build',[CMAKE,'--build',str(normal),'-j2'])
run('normal-ctest',[CTEST,'--test-dir',str(normal),'--output-on-failure','-E','^focus_audio_hygiene$'])
run('sanitized-configure',base+['-B',str(san),'-DCMAKE_CXX_FLAGS=-isystem '+SYSROOT+'/usr/include/c++/v1 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer'])
run('sanitized-build',[CMAKE,'--build',str(san),'-j2','--target','focus_live_quickmatch_test'])
run('sanitized-test',[str(san/'focus_live_quickmatch_test')],True)
run('current-main-hygiene',['python3','PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc/tools/check_no_audio.py','--repo','PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc'])
