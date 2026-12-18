from pathlib import Path
import ast,datetime,hashlib,json,shutil,subprocess

R=Path(__file__).resolve().parent;B=R.parent
W46=B/'W046-qm-always-bank-history';W36=B/'W036-qm-recent-native-acceptance'
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
WR=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>4*1024**3
    review=read(R/'NUMERICAL-REVIEW.json');assert review['all_pass']
    assert review['old_W046_development_eligible'] is False
    assert sha(W46/'candidate/include/focus/dynamics.hpp')=='b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33'
    for path in (W46/'candidate/include/focus').glob('*.hpp'):
        if path.name!='dynamics.hpp':assert sha(path)==sha(MAIN/'include/focus'/path.name)
    # The notification feature tree is exactly merged main 8dcd839's tree.
    check=subprocess.run(['git','rev-parse','HEAD^{tree}','8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0^{tree}'],cwd=MAIN,capture_output=True,text=True,check=True)
    assert len(set(check.stdout.splitlines()))==1
    shutil.copytree(W46/'candidate/include',R/'source/include')
    for rel in [WR,WR.parent.parent/'plugin.json']:
        dest=R/'source'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(MAIN/rel,dest)
    for name in ['acceptance.cpp','cases.hpp','engineering.cpp','host.cpp']:
        shutil.copyfile(W46/name,R/name)
    for name in ['candidate.patch','always-bank-only.patch']:
        shutil.copyfile(W46/name,R/name)
    # Literal vendor comparisons in the inherited probe are corrected to byte
    # equality before the plan; this changes neither wrapper nor DSP.
    p=R/'acceptance.cpp';s=p.read_text();old='p->info().vendor=="FreqHeads"'
    assert s.count(old)==1;s=s.replace(old,'std::strcmp(p->info().vendor,"FreqHeads")==0');p.write_text(s)
    for p in [R/'numerical_review.py',R/'prepare.py',R/'run.py']:ast.parse(p.read_text())
    baseline=read(B/'BASELINE.json')
    lib=R/'candidate.dylib'
    unused=read(W46/'NONCLICK-PLAN.json')
    unused.update(out=str(R/'nonclick248'),library=str(lib),pins={})
    dump(R/'NONCLICK-PLAN.json',unused)
    paths=[p for p in R.rglob('*') if p.is_file() and p.suffix not in ['.dylib']]
    paths += [W46/'RESULT.json',W46/'FINAL-PINS.json',W46/'REPORT.md',W46/'PLAN-FREEZE.json',
              W36/'PLAN-FREEZE.json',W36/'REPORT.md',W36/'RESULT.json',
              B/'W049-ema-numerical-bound/PLAN-FREEZE.json',B/'W049-ema-numerical-bound/RESULT.json',
              B/'W049-ema-numerical-bound/INDEPENDENT-AUDIT.json',
              B/'BASELINE.json',B/'SCORER.py',B/'common.py',B/'CHARTER.md',
              MAIN/WR,MAIN/'tests/quickmatch_notifications.cpp',
              SDK/'framework/mpc_plugin.h',SDK/'framework/mpc_vst2_abi.h',SDK/'framework/mpc_resources.h']
    paths += [p for p in (W46/'cases').glob('*.json')]
    paths += [B/'W024-qm-latest-notifications/native_quickmatch.cpp',W36/'ownership.cpp']
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W052',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        before_any_candidate_outputs=True,experiment='Independent new numerical-validation epoch and deferred heldout/format qualification of exact W046',
        new_model_count=0,candidate_header_sha256=sha(R/'source/include/focus/dynamics.hpp'),
        live_main='8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0',wrapper_sha256=sha(MAIN/WR),
        scope='Exact W046 DSP; all8headers pinned; exact live-main387parameter wrapper. No production/Git/index/UI/device actions.',
        numerical_gate='A-priori peak/rate-dependent raw+closed steady roundoff bound in numerical_review.bound; independent source proof,4752 Decimal checks,33 rebuilt negative controls and all168 W046 stream bounds pass. All16 old flags and original developmentfalse remain.',
        functional_gates='All original W046 matching/history/quiet/strong/DC guards unchanged; only its separately reviewed raw-vs-closed numerical validator is replaced IN THIS NEW EPOCH. Preserve E056 past and futurefirstthird passes. Keep2W031firstfuturelosses and8historyfirstfuturefails explicit; no futureguarantee.',
        order=['Review exact sealed W046 evidence and derived bounds','Normal+ASanUBSan7guards,6ratepartitionpairs,64bankcells,reset/noalloc/API0',
               'Compile actual387mainwrapper into original W03632 native acceptance probe; endpoint32 before clicks32',
               'All248 unusedbutton waveformhashes currentE056 exact','Main notification ownership test normal+ASanUBSan','SDK native/ARM32/ARM64 build and dynamic75native qualification if earlier gates all pass'],
        new32_gates='Original32 inputs/controls/seeds/clicks5/7/9; all legal reachable recentfirstthird <=.1dB,reportall96 checks; native/core every channel uint32exact;387orderedIDs/15persistent/4programs/FQsg/FreqHeads/v505/statev2-8944/API0;onlyOutput+reset,callbacks exact. No audio files.',
        nonclick_gates='All248 fullstream SHA256exact to accepted currentE056 baseline; no gain/time/phasefit,alignment,resampling,preroll,resets,FIFO,clipomission. Originalbounds/raw128.',
        engineering='Unmodified W046 deferred engineering source, plus main actual notification ownership regression. Unused analytic675fixtures are not selected-output tests for alwaysbank and are NOT claimed run. Exact bank arithmetic inherited from W031; bank-only scope pinned.',
        conditional_native75='Exact main source SDKall --no-ui; original75cases/225clicks everyactualnative/core hash,target,reset,state,latency,callback guard unchanged. Root still owns final source promotion and hardware/perceptual acceptance.',
        all_data_seen_development=True,no_new_Waves_calls=True,no_audio_files_or_arrays_saved=True,
        not_claimed=['IDXbuttonalgorithm','futurelevelguarantee','audibleidentity','MPC CPU or roundtrip','hardware install'],
        pins={str(p.resolve()):sha(p) for p in paths}))
    print('Frozen W052',sha(R/'PLAN-FREEZE.json'))

if __name__=='__main__':main()
