from pathlib import Path
import ast, datetime, hashlib, json, shutil
R=Path(__file__).resolve().parent;B=R.parent
W31=B/'W031-qm-dense-bank-boundary';W24=B/'W024-qm-latest-notifications';W29=B/'W029-qm-wrapper-independent-regression'
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
WR=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
assert not (R/'PLAN-FREEZE.json').exists()
assert shutil.disk_usage(R).free>=4*1024**3
for n in ['prepare.py','run.py']:ast.parse((R/n).read_text())
for source in [W31,W24,W29]:
 pins=json.loads((source/'FINAL-PINS.json').read_text())
 # Exact source-specific pins are checked explicitly below; prior manifests are themselves retained.
source=R/'source';(source/WR.parent).mkdir(parents=True)
shutil.copytree(W31/'candidate/include',source/'include')
shutil.copyfile(W29/'source'/WR,source/WR)
shutil.copyfile(W24/'source/mpc/plugins/FOCUS Dynamics/plugin.json',source/'mpc/plugins/FOCUS Dynamics/plugin.json')
assert (source/WR).read_text().replace('    friend struct FocusQuickMatchTestAccess;\n','')==(W24/'source'/WR).read_text()
assert sha(source/'include/focus/dynamics.hpp')==sha(W31/'candidate/include/focus/dynamics.hpp')
shutil.copyfile(W29/'quickmatch_notifications.cpp',R/'ownership.cpp')
# Only the path to the exact owned wrapper changes in the test harness.
p=R/'ownership.cpp';p.write_text(p.read_text().replace('#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"','#include "source/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"'))
cases=[]
for ri,rate in enumerate([44100,48000,88200,96000]):
 for mi,mix in enumerate([17,81]):
  for si,signal in enumerate(['new_colored_gaussian','new_bounded_multitone_bursts']):
   for ag in [0,1]:
    i=len(cases);parity=(ri+mi+si+ag)%2
    cases.append(dict(id=f'recent-{i:02d}-r{rate}-m{mix}-s{si}-a{ag}',rate=rate,mix=mix,signal=signal,signal_index=si,auto_gain=ag,knee=parity,speed=[2.7,13.,47.,125.][(ri+mi+si+ag)%4],threshold=[-18.,-27.,-34.,-12.][(ri+2*mi+si+ag)%4],priority=6.4 if parity else -6.4,tilt=-3.6 if parity else 3.6,priority_freq=293. if parity else 2731.,priority_type=(ri+mi+si+ag)%3,priority_on=(ri+mi+ag)%2,input_gain=2. if parity else -2.,initial_output=12. if parity else -9.,seed=0x0362026121700001+i*0x100000001b3))
assert len(cases)==32
lines=['// Frozen prospective W036 cases; no outputs used.','const std::array<Config,32> configs={{']
for c in cases:
 lines.append('{"%s",%d,%d,%d,%d,%d,%.9ff,%.9ff,%.9ff,%.9ff,%.9ff,%d,%d,%.9ff,%.9ff,%dull},'%(c['id'],c['rate'],c['mix'],c['signal_index'],c['auto_gain'],c['knee'],c['speed'],c['threshold'],c['priority'],c['tilt'],c['priority_freq'],c['priority_type'],c['priority_on'],c['input_gain'],c['initial_output'],c['seed']))
lines.append('}};');(R/'cases.hpp').write_text('\n'.join(lines)+'\n')
pins={str(p):sha(p) for p in sorted(source.rglob('*')) if p.is_file()}
for w,names in [(W31,['REPORT.md','RESULT.json','KINK16-RESULT.json','INDEPENDENT-SCALAR-AUDIT.json','ENGINEERING-RESULT.json','NONCLICK-RESULT.json','PLAN-FREEZE.json','FINAL-PINS.json']), (W24,['REPORT.md','RESULT.json','FINAL-PINS.json','native_quickmatch.cpp']), (W29,['REPORT.md','RESULT.json','INDEPENDENT-EVIDENCE-REVIEW.json','FINAL-PINS.json'])]:
 for n in names:pins[str(w/n)]=sha(w/n)
for p in sorted((W31/'cases').glob('*.json')):pins[str(p)]=sha(p)
for n in ['mpc_plugin.h','mpc_vst2_abi.h','mpc_resources.h']:pins[str(SDK/'framework'/n)]=sha(SDK/'framework'/n)
for n in ['prepare.py','run.py','acceptance.cpp','ownership.cpp','cases.hpp']:pins[str(R/n)]=sha(R/n)
plan=dict(worker='W036',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),before_any_W036_outputs=True,exact_models=dict(DSP='Exact W031 65-node eight headers',wrapper='Exact W024 plus W029 one friend declaration; no algorithm changes'),cases=cases,
 primary='Prospective recent A/B ONLY: all independently endpoint-reachable first/third chosen-Output past300ms errors <=0.1dB; no quiet E056 first/third baseline pass lost. Future-window eligibility remains separate and false.',
 equations=dict(meter='binary64 P += (1-exp(-1/(rate*.300)))*(.5*(L^2+R^2)-P), rawfloat post-trim input and rawfloat output. Error10log10(Pout/Pin).',endpoints='Before any button-output stream, fresh core Output=-30/+24 constant fromframe0 to9sec with independent raw meter at5/7/9sec. Reachable iff lowP<=inputP<=highP. No search or fit.',past='For EACH actual native selected float Output: fresh exact core constant selected Output fromframe0 to matching5/7/9sec. Independent trim trajectory starts1, safeDb and20ms smoother exactly wrapper. No clicks, priming, alignment, resampling, omissions, new resets.',click='QuickMatch set1 on final128frame block ENDING at5/7/9sec; actual consume/control write at exact boundary. This removes W024 trigger-start128 offset, prospectively; future windows remain[6,7),[8,9),[10,11).',gaussian='xorshift64star uniform open(0,1),BoxMuller; independent stereo AR1 rho.63 gain sqrt(1-.63^2),scale.22;2sec burn before frame0.',multitone='bounded independent stereo 3incommensurate tones + periodic sine-squared90ms burst; formulas and phases in pinned harness; amplitude<=.39.',inputtrim='actual SDK normalized roundtrip +/-2dB, wrapper independent replicate20ms amplitude smoother startsunity, no trim reset at click.'),
 gates=dict(new32='all32 input RMS<.75; all64 first/third independently reachable must pass<=.1dB; report unreachable explicitly, no silent exclusion; native/core allaudio and all96controltargets exact; onlyOutput changes + reset0 + deferred callbacks; API0.',prior='independently reduce pinned16DC+8strong recent/future includingallclipping plus32quiet first/third currentE056-baseline passes; retain originalfuture5misses/firstthird4 and false future eligibility.',ownership='exact W029 deterministic32 native cases normal+ASanUBSan against combinedcandidate, latestB/newtrigger guard; reuse W024 concurrency evidence explicitly not rerun.',conditional='If scoped functional qualifies: SDK native/ARM32/ARM64 --no-ui builds and existing W024 actualnative75cases225clicks helper against exact combined native/core; no old13paramwrapper.'),
 order='compile/freeze then all32 endpoint streams precede all32 buttonstreams; percase3 chosenpast replays after native; prior scalar reduce; conditional engineering.',storage='one procedural input in memory percase only; no audio output files/densevectors/corpus; buffers discarded; scalar JSON and source/libs only.',
 limitations=['not full sonic/vendor button identity','original future gate FAIL remains false even if recent accepted','W031 existing MacCPU1.3914x is not MPC measurement','no Waves/reference/Git/device/production changes','wrapper actualworker concurrency reused W024/W029 evidence, new functional host joins worker and deterministicdrains'],pins=pins)
dump(R/'PLAN-FREEZE.json',plan);print(sha(R/'PLAN-FREEZE.json'))
