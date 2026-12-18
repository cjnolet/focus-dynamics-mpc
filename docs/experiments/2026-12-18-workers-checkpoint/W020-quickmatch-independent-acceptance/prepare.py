from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,subprocess,os,shutil
R=Path(__file__).resolve().parent
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
 with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def create_cases():
 rows=[]
 for rate in [44100,48000,88200,96000]:
  for mix in [12.5,68.75]:
   for ag in [False,True]:
    for signal in [0,1]:
     i=len(rows)
     rows.append(dict(name=f'w020-{i:02d}-r{rate}-m{mix}-a{int(ag)}-s{signal}',rate=rate,signal=signal,seed=0x47d18f23+i*7919,mix=mix,ag=ag,knee=(i//2+i)%2,speed=[3.7,17.3,83.7,211.3][i%4],priority=[-6.,4.,7.,-5.][(i//2)%4],tilt=[-3.,2.5,3.5,-2.][(i//4)%4],freq=[147.,637.,2371.,7183.][(i//2)%4],shape=i%3,priorityOn=(i%4!=0),threshold=[-19.3,-27.7,-23.1,-31.3][(i//2)%4],output=[-6.,4.][i%2]))
 return rows
def main():
 assert shutil.disk_usage(R).free>4*1024**3
 rows=create_cases();assert len(rows)==32
 header='static const std::array<Case,32> cases={{\n'
 for c in rows:
  vals=[json.dumps(c['name']),str(c['rate']),str(c['signal']),str(c['seed'])+'u',str(c['mix'])+'f','true' if c['ag'] else 'false',str(c['knee']),str(c['speed'])+'f',str(c['priority'])+'f',str(c['tilt'])+'f',str(c['freq'])+'f',str(c['shape']),'true' if c['priorityOn'] else 'false',str(c['threshold'])+'f',str(c['output'])+'f']
  header+=' {'+','.join(vals)+'},\n'
 header+='}};\n';(R/'cases.hpp').write_text(header)
 for p in R.glob('*.py'):ast.parse(p.read_text(),str(p))
 json.dumps({'zero':0,'undefined':None,'pass':True},allow_nan=False)
 sourcepins={str(p.relative_to(R)):sha(p) for root in ['source','baseline'] for p in (R/root).rglob('*') if p.is_file()}
 sdkpins={str(SDK/p):sha(SDK/p) for p in ['framework/mpc_plugin.h','framework/mpc_vst2_abi.h','tools/build.py']}
 dump('SOURCE-FREEZE.json',dict(base_commit='24b2344c79671a05df915f083f3846def5ed91bc',sourcepins=sourcepins,sdkpins=sdkpins,changed_paths=['include/focus/dynamics.hpp','mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp'],exact_W008_DSP=True,exact_W017_wrapper=True,no_copied_sdk_audio_ui=True))
 # Compile before scientific freeze/output; all commands and setup failures retained.
 env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
 base=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework')]
 commands=[]
 for variant in ['source','baseline']:
  commands.append((variant+'-native-build',[sys.executable,str(SDK/'tools/build.py'),str(R/variant/'mpc/plugins/FOCUS Dynamics'),'--target','native','--no-ui']))
  commands.append((variant+'-helper-build',base+['-I'+str(R/variant/'include'),str(R/'fresh_acceptance.cpp'),'-o',str(R/(variant+'-fresh'))]))
 commands.append(('focused-build',base+['-I'+str(R/'source/include'),str(R/'focused_snapshot.cpp'),'-o',str(R/'focused')]))
 executed=[]
 for name,argv in commands:
  with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:p=subprocess.run(argv,cwd=R,env=env,stdout=out,stderr=err,timeout=300)
  executed.append(dict(name=name,argv=argv,returncode=p.returncode));dump(name+'-EXIT.json',executed[-1]);assert p.returncode==0,name
 dump('BUILD.json',dict(complete=True,commands=executed,pins={str(p.relative_to(R)):sha(p) for p in [R/'source-fresh',R/'baseline-fresh',R/'focused',*[R/v/'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib' for v in ['source','baseline']]]}))
 dump('PLAN-FREEZE.json',dict(complete=True,worker='W020',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hypothesis='Exact W008 covariance/signbit QuickMatch + exact W017 deferred event snapshot wrapper supports user A/B level matching on fresh independently procedural stationary partial-Mix cases.',cases=rows,count=32,protocol=dict(duration_seconds=11,raw_block_frames=128,events_seconds=[5,7,9],measurement_seconds=[[6,7],[8,9],[10,11]],fresh_core_and_native_per_stream=True,endpoint_bracket_before_clicks='Independent -30/+24 dB runs, first and third future windows bracket zero error inclusive. All32 intended stationary cases required bracketed; any unbracketed case blocks acceptance and remains reported.',signals='Six seeded-phase tones (distinct stereo frequencies) or seeded2039/2017-period pseudo-noise. Levels, seeds and controls frozen; no output-informed adjustment.',output_storage='One128-frame stereo scratch case at a time; scalar/hash JSON only.'),gates=dict(new_functional='Every bracketed first+third future window absolute RMS error<=0.1dB.',baseline='No lost baseline0.1dB passes; no per-window absolute-error increase>0.02dB; no increased clipped channel count(absY>=.989999) on any first/second/third future window.',engineering='Native/core bit exact all endpoints/click streams, pre-click hash equal current main, only Output changes/button resets; candidate changed Output callbacks exact saved normalized value, reset callbacks exact0, no audio-thread wrapper calls/allocations, API0 and neutral onset0; UID387/state8944 preserved.',independent_prior='All102 W017 final pins and original SDK/plan/source/prior pins; independently reduce saved scalar logs and native75 to same W017 result. Review acquire/release publication, one-producer/one-consumer coalescing, host lifetime and later getter semantics.'),order=['freeze','baseline+candidate endpoint streams','seal bracket report before clicks','baseline+candidate32click streams','exact focused snapshot test rerun','independent scalar reduction and source audit','seal report and pins'],limits=['No new reference/Waves/IDX button algorithm or listening/sonic identity acceptance','No change to exact sealed candidate after failure','No Git/device/production mutation','No new ARM/hardware/UI runtime evidence (reuse sealed W017 build evidence honestly)','Snapshot event is historical; later getters may differ; pending events may be dropped at close; no host self-close inside callback guarantee','Lockfree CAS may retry; not wait-free'],pins={str(p.relative_to(R)):sha(p) for p in R.iterdir() if p.is_file() and p.name!='PLAN-FREEZE.json'}))
if __name__=='__main__':main()
