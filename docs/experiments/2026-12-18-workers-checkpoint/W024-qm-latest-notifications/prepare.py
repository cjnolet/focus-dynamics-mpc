from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent
MAIN=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
 with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def main():
 assert shutil.disk_usage(R).free>4*1024**3
 assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=MAIN,text=True).strip()=='24b2344c79671a05df915f083f3846def5ed91bc'
 rel=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
 for root in ['source','baseline']:
  s=R/root;(s/'include').mkdir(parents=True)
  shutil.copytree(MAIN/'include/focus',s/'include/focus')
  (s/rel.parent).mkdir(parents=True)
  for name in ['plugin.json','src/FOCUSDynamics.cpp']:
   shutil.copy2(MAIN/'mpc/plugins/FOCUS Dynamics'/name,s/'mpc/plugins/FOCUS Dynamics'/name)
 old=(MAIN/rel).read_text();new=old.replace('#include <chrono>','#include <chrono>\n#include <cstdint>')
 new=new.replace('                if(changed)requestDisplayUpdate();','                const auto matchChanges=publishMatchNotifications();\n                if(changed || matchChanges)requestDisplayUpdate();')
 new=new.replace('            set(Output,p.output);\n            set(QuickMatch,0.f);','            const float oldOutput=getNormalised(Output);\n            set(Output,p.output);\n            const bool outputChanged=getNormalised(Output)!=oldOutput;\n            set(QuickMatch,0.f);\n            matchNotifications.fetch_or(MatchReset | (outputChanged?MatchOutput:0),std::memory_order_release);')
 new=new.replace('private:\n    bool publishCurve()', '''private:
    // Coalesce changes; the SDK reads latest Output when notifying the host.
    static constexpr std::uint32_t MatchReset=1u,MatchOutput=2u;
    std::uint32_t publishMatchNotifications() {
        const auto changes=matchNotifications.exchange(0,std::memory_order_acquire);
        if(changes & MatchOutput)notifyHostParameterChanged(Output);
        // An older reset must not erase a newer, unconsumed host click.
        if((changes & MatchReset) && getNormalised(QuickMatch)==0.f && host_ && effect_)
            host_(effect_,audioMasterAutomate,QuickMatch,0,nullptr,0.f);
        return changes;
    }
    bool publishCurve()''')
 new=new.replace('    std::atomic<bool> metersDirty{false},stopMeters{false};','    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"Quick Match pending flags must be lock-free");\n    std::atomic<std::uint32_t> matchNotifications{0};\n    std::atomic<bool> metersDirty{false},stopMeters{false};')
 assert new!=old and 'publishMatchSnapshot' not in new
 (R/'source'/rel).write_text(new)
 (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+str(rel),tofile='b/'+str(rel))))
 helper=R.parent/'W017-qm-notification-snapshot/native_quickmatch.cpp'
 shutil.copy2(helper,R/'native_quickmatch.cpp')
 for p in (R/'source/include/focus').glob('*.hpp'):assert sha(p)==sha(MAIN/'include/focus'/p.name)
 sdkpins={str(SDK/p):sha(SDK/p) for p in ['framework/mpc_plugin.h','framework/mpc_vst2_abi.h','tools/build.py']}
 dump('SOURCE-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),main=str(MAIN),main_head='24b2344c79671a05df915f083f3846def5ed91bc',sourcepins={str(p.relative_to(R)):sha(p) for d in ['source','baseline'] for p in (R/d).rglob('*') if p.is_file()},sdk_pins=sdkpins,all_eight_current_E056_headers_identical=True,only_runtime_delta=str(rel)))
 prior=R.parent.parent/'parallel20c/06-native-qm-notifications'
 paths=[prior/'REPORT.md',prior/'RESULT.json',prior/'candidate.patch',R.parent/'W012-quickmatch-native/REPORT.md',R.parent/'W017-qm-notification-snapshot/REPORT.md',R.parent/'W020-quickmatch-independent-acceptance/REPORT.md',R.parent/'W020-quickmatch-independent-acceptance/ADDITIONAL-HOST-OWNERSHIP-REVIEW.json']
 dump('PRIOR-PINS.json',dict(pins={str(p):sha(p) for p in paths if p.exists()},old20c06_remains_rejected=True,W017_snapshot_remains_rejected=True,W008_DSP_not_transplanted=True))
if __name__=='__main__':main()
