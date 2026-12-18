from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,os,shutil,subprocess,time
R=Path(__file__).resolve().parent
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
 with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def command(name,argv,env=None,timeout=1200):
 assert shutil.disk_usage(R).free>4*1024**3
 start=time.monotonic()
 with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:
  p=subprocess.run(argv,cwd=R,env=env,stdout=out,stderr=err,timeout=timeout)
 row=dict(name=name,argv=argv,returncode=p.returncode,seconds=time.monotonic()-start)
 dump(name+'-EXIT.json',row);print(name,p.returncode,flush=True);return row
def main():
 for name in ['prepare.py','run.py']:ast.parse((R/name).read_text())
 source=json.loads((R/'SOURCE-FREEZE.json').read_text())
 for p,h in source['sourcepins'].items():assert sha(R/p)==h,p
 for p,h in source['sdk_pins'].items():assert sha(p)==h,p
 prior=json.loads((R/'PRIOR-PINS.json').read_text())
 for p,h in prior['pins'].items():assert sha(p)==h,p
 cases=json.loads((R.parent/'W012-quickmatch-native/PLAN-FREEZE.json').read_text())['cases']
 pins={str(R/p):sha(R/p) for p in ['prepare.py','run.py','focused_latest.cpp','native_quickmatch.cpp','candidate.patch','SOURCE-FREEZE.json','PRIOR-PINS.json']}
 dump('PLAN-FREEZE.json',dict(complete=True,worker='W024',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hypothesis='New current-E056 wrapper-only latest-at-notification semantics preserves newer host Output/state and new unconsumed QuickMatch click while delivering deferred notifications.',algorithm={'audio':'Keep original set(Output,p.output) mapping exactly. Compare normalized old vs stored new Output, clear QuickMatch via original set(0), release fetch_or uint32 pending MatchReset1 | MatchOutput2 iff changed. No stored notification values/FIFO/audio hostcalls/locks/allocations.','worker':'Existing joined33ms worker acquire exchange(0); if Output bit call unmodified SDK notifyHostParameterChanged(Output), whose actual getNormalised(Output) atomic read is payload linearization. Then if Reset bit and current getNormalised(QuickMatch)==0 and ABI available, explicitly send reset0; otherwise skip old reset.','coalescing':'OR bits sticky until exchange. At most one Output and one conditional reset per drain. Latest value at SDK readpoint, not value at audio publication. No one-callback-per-click guarantee.','reset_linearization':'QuickMatch==0 guard load is reset eligibility readpoint; newer host click already1 at that point prevents old reset. No atomic transaction over guard+host callback or parameter writes is promised. Concurrent new writes after load may differ at callback. Final settled real click must consume and reset exactly.','lifetime':'Existing destructor stop+join before SDK AEffect free, normal nonreentrant host lifetime. Pending notifications may be discarded atclose.','difference_from_rejected20c06':'Adds exact currentQuickMatch==0 guard and explicit0 instead of unguarded SDK momentary getter; original prior failure retained, original gates not relabeled.'},source='All8 current-main24b E056 headers byte-identical. No W008 DSP. Only actual387 wrapper diff.',latest_readpoint_source_proof='SDK helper invokes host_(...,getNormalised(i)); SDK unchanged and hashed. Concurrent callbacks require finite legal payload and source-backed latest-at-this-readpoint, not equality to subsequent getter.',gates={'ownership':'16 controlled publishA(-3dB)->hostWriteB/stateRestoreB(+9dB)->drain with passive/mirroring ABI hosts at44.1/48/88.2/96k: emitB and retainB, exact reset0.','new_click':'8 controlled oldReset0->hostQuickMatch1->drain cases retain pinned1 with no oldreset callback; actual audio then consumes and subsequent reset0 exact.','coalescing':'120 forced20publication batches, sticky Output across final unchanged event, latestB;3unchangedonly resets;emptydrain0.','concurrency':'3rates x2400 audio128blocks concurrent Priority/Output/QM setters and exact drain;36serializedstate loads; source latest-read semantics; all observed later-getter divergences retained;final settled Output/reset exact.','lifecycle':'60actual joinedworker burst clicks +15joinedclose cycles,0callbacks afterclose,0audio allocations/wrapperhostcalls. ExistingSDKGetTime counted separately.','sanitizers':'Focused normal, ASanUBSan(detect_leaks0 unsupported),TSan halt_on_error and empty stderr.','sdk':'Native/ARM32/ARM64 static uint32alwayslockfree and SDKvalidate,387orderedIDs/15persistent/4programs/FQsg/FreqHeads/505/statev2-8944/API+neutralonset0.','native':'75cases/225clicks exact currentE056core including Outputmapping. All75 full streamhashes +all225clickedOutputs exact currentE056native baseline. State/reset and partitions exact. CandidateOutputnotifications all changedclicks;225exact0resets. Existing levelmisses/guardbehavior diagnostics only, no new DSPfunctionalitygate.'},cases=cases,no_audio_arrays=True,no_oracle=True,no_sonic_identity_claim=True,limits=['No fresh IDXbutton/audio reference','No MPC/deviceCPU/UI/lifecycle host proof beyond ownedABIs','No transactional snapshot across concurrent later setters/callback','No all224 replay needed for wrapper-only unchangedDSP;75 actualnative/core andbaseline streams'],pins=pins))
 flags=['clang++','-std=c++17','-O1','-g','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(R/'source/include')]
 rows=[]
 for variant,extra in [('normal',[]),('asan-ubsan',['-fsanitize=address,undefined','-fno-omit-frame-pointer']),('tsan',['-fsanitize=thread','-fno-omit-frame-pointer'])]:
  exe=R/('focused-'+variant);rows.append(command('compile-'+variant,flags+extra+[str(R/'focused_latest.cpp'),'-o',str(exe)],timeout=240))
  if rows[-1]['returncode']:dump('EXECUTION.json',dict(complete=False,phase='compile-'+variant,rows=rows));return
  env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1',TSAN_OPTIONS='halt_on_error=1')
  rows.append(command('focused-'+variant,[str(exe)],env=env))
  if rows[-1]['returncode']:dump('EXECUTION.json',dict(complete=False,phase='focused-'+variant,rows=rows));return
  assert json.loads((R/('focused-'+variant+'.stdout')).read_text())['all_pass']
  assert not (R/('focused-'+variant+'.stderr')).read_text()
 env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
 for name,tree,target in [('sdk-candidate-all','source','all'),('sdk-baseline-native','baseline','native')]:
  rows.append(command(name,[sys.executable,str(SDK/'tools/build.py'),str(R/tree/'mpc/plugins/FOCUS Dynamics'),'--target',target,'--no-ui'],env=env,timeout=600))
  if rows[-1]['returncode']:dump('EXECUTION.json',dict(complete=False,phase=name,rows=rows));return
 rows.append(command('compile-native-helper',flags+[str(R/'native_quickmatch.cpp'),'-o',str(R/'native_quickmatch')],timeout=240))
 if rows[-1]['returncode']:dump('EXECUTION.json',dict(complete=False,phase='compile-native',rows=rows));return
 libs={t:R/t/'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib' for t in ['source','baseline']}
 dump('BUILD.json',dict(complete=True,libraries={k:dict(path=str(p),sha256=sha(p)) for k,p in libs.items()},native_helper_sha256=sha(R/'native_quickmatch')))
 for name,tree in [('native-baseline','baseline'),('native-candidate','source')]:
  rows.append(command(name,[str(R/'native_quickmatch'),str(libs[tree])]))
  if rows[-1]['returncode']:dump('EXECUTION.json',dict(complete=False,phase=name,rows=rows));return
 dump('EXECUTION.json',dict(complete=True,all_commands_zero=all(r['returncode']==0 for r in rows),rows=rows,plan_sha256=sha(R/'PLAN-FREEZE.json')))
if __name__=='__main__':main()
