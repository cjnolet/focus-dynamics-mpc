from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,shutil,subprocess,time
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def cases():
    rows=[]
    for rate in [44100,48000,96000]:
        for mix in [35,100]:
            for automatic in [False,True]:
                for knee in [0,1]:
                    for pattern in [0,1]:rows.append(dict(name=f'stationary-r{rate}-m{mix}-a{int(automatic)}-k{knee}-p{pattern}',kind='stationary',rate=rate,mix=mix,auto_gain=automatic,knee=knee,pattern=pattern))
    for rate in [44100,48000,96000]:
        for mix in [35,100]:
            for automatic in [False,True]:rows.append(dict(name=f'limiting-r{rate}-m{mix}-a{int(automatic)}',kind='strong_limiting',rate=rate,mix=mix,auto_gain=automatic,knee=1,pattern=1))
    for rate in [44100,48000,96000]:
        for guard in [1,2,3,4]:rows.append(dict(name=f'guard-r{rate}-g{guard}',kind='requested_guard',rate=rate,mix=35,auto_gain=True,knee=1,pattern=1,guard=guard))
    for rate in [44100,48000,96000]:rows.append(dict(name=f'silence-r{rate}',kind='silence',rate=rate,mix=100,auto_gain=False,knee=1,pattern=1))
    return rows
def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>4*1024**3
    for name in ['prepare.py','freeze_and_run.py','analyze_and_seal.py']:ast.parse((R/name).read_text())
    json.dumps({'bool':True,'zero_db':None,'sample_count':1,'value':1e-10},allow_nan=False)
    build=json.loads((R/'BUILD.json').read_text());source=json.loads((R/'SOURCE-FREEZE.json').read_text())
    for rel,h in source['sourcepins'].items():assert sha(R/'source'/rel)==h
    paths=[R/'native_quickmatch.cpp',R/'native_quickmatch',R/'prepare.py',R/'freeze_and_run.py',R/'analyze_and_seal.py',R/'BUILD.json',R/'SOURCE-FREEZE.json',Path(build['native_library'])]
    rows=cases();assert len(rows)==75 and len({v['name'] for v in rows})==75
    dump('PLAN-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W012',hypothesis='Exact W008 covariance/signbit candidate remains actual387-native audio/control equivalent to candidate core; actual QuickMatch should reset button, persist Output and notify Output host workflow.',no_model_change=True,no_solver_fallback=True,scientific_scope='Actual owned FOCUS VST2 ABI only; no IDX/Waves/reference/plugin/device loads.',candidate='Exact W008 eight headers; currentmain24b2344 wrapper unchanged.',cases=rows,case_count=len(rows),primary_stationary_cases=48,diagnostic_strong_limiting_cases=12,requested_guard_cases=12,silence_cases=3,signals={'stationary':'Six-tone stereo bus: L .10*sin113+.065*sin731+.035*sin2791; R .085*sin173+.055*sin1093+.03*sin3907, phases .21,.47,-.3. Absolute sample index/rate; full C++ pinned.', 'strong_limiting':'.30*sin997 left; .255*sin997+.37rad right. Threshold0 Output24; auto_gain both states.', 'silence':'Exact stereo zero.'},protocol={'seconds':11,'click_seconds':[5,7,9],'trigger_block_frames':128,'measure_windows_seconds':[[6,7],[8,9],[10,11]],'blocks':['128','1,37,63,129,511,19,256'],'bounds':'Shorten before clicks/end only; force128-frame trigger at every click. Same click/apply sample in both partitions.','inplace':'Pattern0 out-of-place; pattern1 in-place.','core_environment':'SDK ScopedDenormalsOff around independent exact-header candidate core process and same-block quickMatch.','core_controls':'Actual exposed native plain controls; expected click Output independently maps candidate target through SDK output Param normalized/plain roundtrip. Any mismatch retained; subsequent actual controls used.', 'notification_window_ms':45,'notification_event':'audioMasterAutomate index0; meter and display events separately counted. No effIdle.','state':'Each case after third window: save full8944 in memory, mutate Output/Mix/SpectrumMode/Input, load, verify all15 persistent controls, compare511 reset samples; mains resume reset and compare511 more. Raw chunks never retained.','no_alignment_gain_fit_resample_priming':True,'audio_storage':'512-frame scratch only, scalar windows+hashes; no audio files or dense corpus.'},gates={'metadata':'All387 IDs/order,15persistent,4programs+names,FQsg,FreqHeads,version505,statev2/8944. Three rates reported/API and neutral impulse onset0.','native_core':'All75 stream and load/resume reset sample outputs bit-exact; all225 clicked Output normalized/plain targets exact after SDK roundtrip.','parameter_safety':'All225 only Output persistent changes excluding momentary reset; button clears0; finite legal state;75 state recalls exact persistent.','primary_functional':'All48 stationary first+third settled abs(output-input stereo RMS dB)<=0.1. Second clicks retained.','partition':'All24 stationary fixed/out-of-place vs variable/in-place full-output scalar hashes and all3 clicked Outputs equal.','guards':'All12 requested guards (settledMix0/immediateMix0/settledBypass/immediateBypass) and3silence keep Output exactly over3 clicks.','output_notifications':'Every changed Output click must receive>=1 audioMasterAutomate index0 within45ms with normalized value equal actual new Output. No-op clicks vacuous; button notifications and display count diagnostic.','overall':'Conjunction of all gates. Missing Output notifications is workflow failure even if core/audio gates pass.'},limits=['No fresh IDX-button equality acceptance','No ARM/hardwareCPU/listening/device UI acceptance','Strong limiting is diagnostic; no standalone loudness gate without proven attainable endpoint','No all224/248 replay repeated; W008 retained its own sealed unused-button evidence'],pins={str(p):sha(p) for p in paths}))
    argv=[str(R/'native_quickmatch'),build['native_library']]
    start=time.monotonic()
    with (R/'native.stdout.json').open('x') as out,(R/'native.stderr').open('x') as err:p=subprocess.run(argv,cwd=R,stdout=out,stderr=err,timeout=1200)
    dump('EXECUTION.json',dict(complete=True,argv=argv,returncode=p.returncode,seconds=time.monotonic()-start,plan_sha256=sha(R/'PLAN-FREEZE.json')))
    assert p.returncode==0,('host_setup_or_execution_failure',p.returncode)
if __name__=='__main__':main()
