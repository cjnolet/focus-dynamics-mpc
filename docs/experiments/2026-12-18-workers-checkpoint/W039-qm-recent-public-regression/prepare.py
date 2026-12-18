from pathlib import Path
import datetime, hashlib, io, json, shutil, subprocess, tarfile

LANE=Path(__file__).resolve().parent
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
W031=LANE.parent/'W031-qm-dense-bank-boundary'
SOURCE=LANE/'source'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,value): (LANE/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
assert shutil.disk_usage(LANE).free>4*1024**3
assert subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD^{tree}'],text=True).strip()=='50276acffc2cba8218c8894c5c5326e412cb7618'
assert not subprocess.check_output(['git','-C',str(MAIN),'status','--porcelain'],text=True)
SOURCE.mkdir()
paths=['include','tests','tools','CMakeLists.txt','mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp','mpc/plugins/FOCUS Dynamics/plugin.json']
archive=subprocess.check_output(['git','-C',str(MAIN),'archive','HEAD',*paths])
with tarfile.open(fileobj=io.BytesIO(archive)) as t: t.extractall(SOURCE,filter='data')
header=W031/'candidate/include/focus/dynamics.hpp'
assert sha(header)=='f75a66223a5c12a7da1dbbe5a185551c9f154402c4673aae554849febae9c603'
shutil.copyfile(header,SOURCE/'include/focus/dynamics.hpp')
for p in (MAIN/'include/focus').glob('*.hpp'):
    if p.name!='dynamics.hpp': assert sha(p)==sha(SOURCE/'include/focus'/p.name)
shutil.copyfile(LANE/'live_quickmatch.cpp',SOURCE/'tests/live_quickmatch.cpp')
cmake=SOURCE/'CMakeLists.txt'
cmake.write_text(cmake.read_text()+'''
# Quick Match recent-level regression uses only the header-only core.
add_executable(focus_live_quickmatch_test tests/live_quickmatch.cpp)
target_link_libraries(focus_live_quickmatch_test PRIVATE focus)
focus_add_test(focus_live_quickmatch_test focus_live_quickmatch_test)
''')
dump('SOURCE-FREEZE.json',dict(main_commit='8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0',main_equivalent_local_head='372eebd85defa3318e5635075fcb8fb9bb979ab4',tree='50276acffc2cba8218c8894c5c5326e412cb7618',source_pins={str(p.relative_to(SOURCE)):sha(p) for p in SOURCE.rglob('*') if p.is_file()},only_DSP_change='exact W031 dynamics.hpp',wrapper_and_seven_other_DSP_headers_unchanged=True))
dump('PLAN-FREEZE.json',dict(worker='W039',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hypothesis='A minimal public procedural regression independently verifies exact frozen W031 recent-A/B Output matching without changing its algorithm.',model='Exact W031 f75a6622; no fallback, tuning, gain search or alternative',test_pins={p:sha(LANE/p) for p in ['prepare.py','live_quickmatch.cpp','SOURCE-FREEZE.json']},fixtures=dict(rates=[48000,96000],cases=['MID DC .1 Hard -24 Manual Mix35 Output-6','MID DC .92 Hard -1.6 Manual Mix100 Output18','MID DC .94 Hard -1.6 Manual Mix100 Output18','fixed stereo multitone and periodic bursts Hard-18 Manual Mix100 Output18'],click_seconds=[5,7,9],future_seconds=[[6,7],[8,9],[10,11]],generator='Exact public source, absolute sample indices; scratch128 samples/channel, no stored audio/corpus'),equations=dict(recent='For each actually chosen float Output, a fresh core replays the identical past prefix with that Output constant from frame0. Binary64 P += (1-exp(-1/(rate*.300)))*(0.5*(L*L+R*R)-P), input/output from raw float samples. Error=10*log10(Pout/Pin).',future='One-second rectangular raw float input/output power sums over [6,7),[8,9),[10,11); report only, no future pass assertion.',partition='Compare whole-stream FNV uint32 hashes and all actual selected float Output values for raw128 versus fixed irregular1/37/113/128/19/64; same exact click boundaries.',reset='Used processor reset then repeat must equal fresh first run full hash and three float commands.',onset='neutral impulse at frame0 must be nonzero and respond immediately to changed Output; reported/API latency0'),gates=['All24 primary selected-command replays within .1dB recent error','Every selected Output finite/legal[-30,24] and onlyOutput mutates','All primary full hashes/commands equal fixed-vs-irregular','Reset equivalence and Mix0/Bypass/silence no-change guards','Unreachable DC1.2 reports highOutput endpoint24 without promising.1dB','API/onset0; finite audio; clipping present in initial boundary/heavy histories','Normal and ASanUBSan public tests pass; appropriate existing CTests + current32 native notifications once','Independently revalidate/reduce all248 W031 unused-button hashes and W036 combined engineering/pins, without rerender'],reused_evidence='W031 unused-button248 and W036 native/ARM/state/InputTrim sealed results, independently pin-checked/reduced',limits=['General future eligibility remainsfalse; original5/new3 misses retained','No vendor-button, audible identity, hardware UI or MPC CPU measurement','Mac cost1.39143519015x prior pinned measurement;65node four-array2080byte bank;zeroaudioFIFO'],prohibitions=['No production/Git/index/SDK/device changes','No Waves/reference loads','No generated audio files/dense corpus','No model alteration after outputs']))
print('W039 exact source, public test equations and gates frozen before outputs')
