from pathlib import Path
import sys
sys.dont_write_bytecode=True
import concurrent.futures,datetime,hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent;SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,x):
 with (R/n).open('x') as f:f.write(json.dumps(x,indent=2,allow_nan=False)+'\n')
base=['clang++','-std=c++17','-O1','-g','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
variants={'asan-ubsan':['-fsanitize=address,undefined','-fno-omit-frame-pointer'],'tsan':['-fsanitize=thread']}
dump('ADDITIONAL-SANITIZER-FREEZE.json',dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Repeat exact already-frozen focused W017 test and exact integrated source under sanitizers; no new functional/model selection.',runner_sha256=sha(__file__),helper_sha256=sha(R/'focused_snapshot.cpp'),source_freeze_sha256=sha(R/'SOURCE-FREEZE.json'),flags=variants,env={'ASAN_OPTIONS':'detect_leaks=0','UBSAN_OPTIONS':'halt_on_error=1','TSAN_OPTIONS':'halt_on_error=1'},rule='Zero exit, empty stderr and every original exact snapshot/coalescing/close/RT assertion passes. Original logical gates unchanged. ASan leak detection disabled due environment unsupported, matching W017.'))
def run(v):
 rows=[]
 for name,argv in [('compile',base+variants[v]+[str(R/'focused_snapshot.cpp'),'-o',str(R/('focused-'+v))]),('run',[str(R/('focused-'+v))])]:
  key=v+'-'+name;start=time.monotonic();env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0',UBSAN_OPTIONS='halt_on_error=1',TSAN_OPTIONS='halt_on_error=1')
  with (R/(key+'.stdout')).open('x') as out,(R/(key+'.stderr')).open('x') as err:p=subprocess.run(argv,stdout=out,stderr=err,env=env,timeout=180)
  row=dict(name=key,argv=argv,returncode=p.returncode,seconds=time.monotonic()-start);dump(key+'-EXIT.json',row);rows.append(row);assert p.returncode==0,key
 return rows
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(run,variants))
dump('SANITIZER-EXECUTION.json',dict(complete=True,commands=[r for group in rows for r in group],all_commands_zero=True))
