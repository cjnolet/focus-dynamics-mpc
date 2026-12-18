from pathlib import Path
import ast, datetime, difflib, hashlib, json, shutil

R=Path(__file__).resolve().parent; B=R.parent
W46=B/'W046-qm-always-bank-history'; W52=B/'W052-qm-bound-qualification'
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-history/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def patch(a,b):
    return ''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp'))

assert not (R/'PLAN-FREEZE.json').exists()
assert shutil.disk_usage(R).free>4*1024**3
for f in R.glob('*.py'):ast.parse(f.read_text())
json.dumps(dict(finite=1.,undefined=None),allow_nan=False)
old=(W46/'candidate/include/focus/dynamics.hpp').read_text()
assert sha(W46/'candidate/include/focus/dynamics.hpp')=='b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33'
assert sha(MAIN/'include/focus/dynamics.hpp')==sha(W46/'candidate/include/focus/dynamics.hpp')
new=old
changes=[('virtualGain.fill(1.);virtualPower.fill(0.);virtualClipLoss.fill(0.);','virtualGain.fill(1.);virtualPower.fill(0.);'),
('                const double loss=.5*(std::max(0.,pre0*pre0-post0*post0)+std::max(0.,pre1*pre1-post1*post1));\n',''),
('                virtualClipLoss[j]+=meterSmoothing*(loss-virtualClipLoss[j]);\n',''),
('virtualGain{},virtualGainTarget{},virtualPower{},virtualClipLoss{};','virtualGain{},virtualGainTarget{},virtualPower{};')]
for a,b in changes:
    assert new.count(a)==1,a
    new=new.replace(a,b)
assert 'virtualClipLoss' not in new
for rel in ['include']:
    shutil.copytree(W52/'source'/rel,R/'source'/rel)
(R/'source/include/focus/dynamics.hpp').write_text(new)
wr=Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
(R/'source'/wr.parent).mkdir(parents=True)
shutil.copyfile(MAIN/wr,R/'source'/wr)
assert sha(R/'source'/wr)==sha(W52/'source'/wr)
for f in (R/'source/include/focus').glob('*.hpp'):
    if f.name!='dynamics.hpp':assert sha(f)==sha(MAIN/'include/focus'/f.name)
(R/'unused-loss-only.patch').write_text(patch(old,new))
base=Path(read(B/'BASELINE.json')['source'])/'include/focus/dynamics.hpp'
(R/'candidate.patch').write_text(patch(base.read_text(),new))
# Preserve all diagnostic slots except the intentionally removed loss state.
host=(W52/'host.cpp').read_text().replace('out[130+j]=d.virtualClipLoss[j]','out[130+j]=0.')
host+='\nextern "C" std::size_t review_object_bytes(){return sizeof(focus::Dynamics);}\n'
assert 'virtualClipLoss' not in host
(R/'host.cpp').write_text(host)
(R/'baseline-host.cpp').write_text((W52/'host.cpp').read_text()+'\nextern "C" std::size_t review_object_bytes(){return sizeof(focus::Dynamics);}\n')
eng=(W52/'engineering.cpp').read_text().replace('&&d.virtualClipLoss[j]==0','')
assert 'virtualClipLoss' not in eng
(R/'engineering.cpp').write_text(eng)
for name in ['acceptance.cpp','cases.hpp']:shutil.copyfile(W52/name,R/name)
shutil.copyfile(B/'W024-qm-latest-notifications/native_quickmatch.cpp',R/'native75.cpp')
# Source use proof includes executable runtime paths, excluding research docs.
uses=[]
for top in ['include','plugin','mpc','tools','tests']:
    for p in (MAIN/top).rglob('*'):
        if p.is_file() and p.suffix in ['.hpp','.h','.cpp','.cc','.c'] and 'build' not in p.parts:
            for i,line in enumerate(p.read_text(errors='replace').splitlines(),1):
                if 'virtualClipLoss' in line:uses.append(dict(path=str(p.relative_to(MAIN)),line=i,text=line))
assert len(uses)==3 and all(u['path']=='include/focus/dynamics.hpp' for u in uses)
dump(R/'SOURCE-USE-PROOF.json',dict(complete=True,occurrences=uses,
    reasoning='Only declaration, reset write, and self-recurrent update; no selector/guard/audio/meter/serialization read. Loss local feeds only removed self-update. Always-bank reads virtualPower; all analytic/moment/guard code is byte-preserved.',
    exact_removed_replacements=changes,removed_array_bytes=65*8,
    quickMatch_unchanged=old[old.index('    void quickMatch('):old.index('    void process(')]==new[new.index('    void quickMatch('):new.index('    void process(')],
    selector_unchanged=old[old.index('    double counterfactualOutput('):old.index('    std::array<double,virtualNodes>')]==new[new.index('    double counterfactualOutput('):new.index('    std::array<double,virtualNodes>')]))
unused=read(W52/'NONCLICK-PLAN.json');unused.update(out=str(R/'nonclick248'),library=str(R/'candidate.dylib'),pins={})
dump(R/'NONCLICK-PLAN.json',unused)
paths=[p for p in R.rglob('*') if p.is_file()]
paths += [B/'BASELINE.json',B/'SCORER.py',B/'common.py',B/'CHARTER.md',B/'DISPATCH-NOTES.md',
    W46/'PLAN-FREEZE.json',W46/'RESULT.json',W46/'run.py',W52/'RESULT.json',W52/'native75.stdout',W52/'new32-native.stdout',
    W52/'new32-endpoints.stdout', W52/'candidate.dylib', W46/'candidate/library.dylib',
    B/'W042-qm-control-history-limits/run.py',B/'W042-qm-control-history-limits/meter.dylib',
    B/'W031-qm-dense-bank-boundary/run.py',B/'W031-qm-dense-bank-boundary/scope.dylib',W46/'observer.dylib',base]
paths += list((W46/'cases').glob('*.json'))+list((W46/'endpoints').glob('*.json'))
paths += list((W52/'source/include/focus').glob('*.hpp'))
paths += [MAIN/wr]+list((MAIN/'include/focus').glob('*.hpp'))
plan=read(W46/'PLAN-FREEZE.json')
paths += [Path(p) for p in plan['pins'] if p.endswith('.npy')]
paths += [Path(read(B/'BASELINE.json')['library'])]
dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W057',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    before_any_candidate_outputs=True,new_model_count=0,
    baseline_header_sha256=hashlib.sha256(old.encode()).hexdigest(),candidate_header_sha256=sha(R/'source/include/focus/dynamics.hpp'),
    hypothesis='Delete only unobserved per-node virtualClipLoss arithmetic/state; retain exact audio, selected Output, guards, bankGain/bankPower and analytics/moments; reduce local process CPU.',
    source_change='Four literal replacements in SOURCE-USE-PROOF.json, no other production change.',
    order=['compile and seal libraries before first render','normal+ASanUBSan engineering','all72 W046 click programs and96 selected-output past streams +16 endpoint streams exact except removed debug loss field',
           'W052 new32 endpoints then native32 exact saved scalar rows','paired actual387 native75 sourceW046/candidate plus saved W052 diagnostic','248unusedbutton exactE056 hashes','bounded sameprocess CPUbenchmark'],
    hard_gates='No waiver: all audio hashes/channel values, all Output commands and retained bank/guard/statistics exactly equal exactW046 baseline; normal and ASanUBSan finite/reset/partition/allocation/API0 guards pass. Only omitted debug clip_loss may differ by design. All existing functional/future limitations retained.',
    native75='Same clangO3 compiler/library flags for both exactW046 and candidate modules; every saved row/audio hash/command/guard must match paired baseline. Original W052 SDK-generated module saved rows also compared separately and differences reported, never silently substituted.',
    benchmark=dict(trials=9,warmup_trials=2,frames_per_trial=96000,rate=48000,block=128,
        programs=['neutral threshold0 autooff output0 mix100','active threshold-30 autoon output18 mix35','limiting threshold-12 autoon output24 mix81'],
        order='rotate E056,W046,candidate order by trial modulo3, same process, fresh prepare outside timing, fixed128 procedural input scratch; include memcpy/identicalCAPIcalls, no allocation inside process',
        target='candidate median process ns/frame lower than W046 on active and limiting; report all9 values, median/range and ratios versusE056; localMac only, no hardwareCPU claim'),
    all_data_seen_development=True,no_Waves_Git_production_device_subagents=True,no_audio_files=True,max_jobs=2,free_guard_bytes=4*1024**3,
    pins={str(p.resolve()):sha(p) for p in paths}))
print('FROZEN',sha(R/'PLAN-FREEZE.json'))
