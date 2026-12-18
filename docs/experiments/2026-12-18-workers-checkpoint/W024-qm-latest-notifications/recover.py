from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json,os
import run as m
R=Path(__file__).resolve().parent
sha=m.sha
source=json.loads((R/'SOURCE-FREEZE.json').read_text())
plan=json.loads((R/'PLAN-FREEZE.json').read_text())
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in source['sourcepins'].items():assert sha(R/p)==h,p
for p,h in source['sdk_pins'].items():assert sha(p)==h,p
m.dump('SETUP-INTERRUPTION.json',dict(complete=True,phase='first compile before scientific outputs',cause='Outer exec_command timeout1000ms interrupted runner/compile. No EXECUTION scientific result or focused output existed. Retain empty initial compile logs. Candidate, frozen plan and tests unchanged.',frozen_plan_sha256=sha(R/'PLAN-FREEZE.json'),recovery_source_sha256=sha(__file__)))
flags=['clang++','-std=c++17','-O1','-g','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(m.SDK/'framework'),'-I'+str(R/'source/include')]
rows=[]
def cmd(name,args,env=None,timeout=1200):
 row=m.command('recovery-'+name,args,env,timeout);rows.append(row)
 if row['returncode']:
  m.dump('EXECUTION.json',dict(complete=False,phase=name,rows=rows));sys.exit(2)
for variant,extra in [('normal',[]),('asan-ubsan',['-fsanitize=address,undefined','-fno-omit-frame-pointer']),('tsan',['-fsanitize=thread','-fno-omit-frame-pointer'])]:
 exe=R/('focused-'+variant)
 cmd('compile-'+variant,flags+extra+[str(R/'focused_latest.cpp'),'-o',str(exe)],timeout=240)
 env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1',TSAN_OPTIONS='halt_on_error=1')
 cmd('focused-'+variant,[str(exe)],env)
 assert json.loads((R/('recovery-focused-'+variant+'.stdout')).read_text())['all_pass']
 assert not (R/('recovery-focused-'+variant+'.stderr')).read_text()
env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
for name,tree,target in [('sdk-candidate-all','source','all'),('sdk-baseline-native','baseline','native')]:cmd(name,[sys.executable,str(m.SDK/'tools/build.py'),str(R/tree/'mpc/plugins/FOCUS Dynamics'),'--target',target,'--no-ui'],env,600)
cmd('compile-native-helper',flags+[str(R/'native_quickmatch.cpp'),'-o',str(R/'native_quickmatch')],timeout=240)
libs={t:R/t/'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib' for t in ['source','baseline']}
m.dump('BUILD.json',dict(complete=True,libraries={k:dict(path=str(p),sha256=sha(p)) for k,p in libs.items()},native_helper_sha256=sha(R/'native_quickmatch')))
for name,tree in [('native-baseline','baseline'),('native-candidate','source')]:cmd(name,[str(R/'native_quickmatch'),str(libs[tree])])
m.dump('EXECUTION.json',dict(complete=True,all_commands_zero=all(r['returncode']==0 for r in rows),rows=rows,plan_sha256=sha(R/'PLAN-FREEZE.json')))
