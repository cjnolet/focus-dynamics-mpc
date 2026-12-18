from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,collections,datetime,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
sha,read,dump=C.sha,C.read,C.dump
COMPILER=['clang++','-std=c++17','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1']
def compile_it(cmd,prefix):
    p=subprocess.run(cmd,text=True,capture_output=True)
    prefix.with_suffix('.compile.stdout').write_text(p.stdout);prefix.with_suffix('.compile.stderr').write_text(p.stderr)
    assert p.returncode==0,(prefix,p.stderr)
    return dict(argv=cmd,returncode=p.returncode)
def main():
    assert not (R/'PLAN-FREEZE.json').exists();assert shutil.disk_usage(R).free>=4*1024**3
    b=read(ROOT/'BASELINE.json')
    for p,h in b['source_pins'].items():assert sha(p)==h,p
    assert sha(b['library'])==b['library_sha256']
    prototype=R/'prototype';shutil.copytree(C.SOURCE/'include',prototype/'include')
    shutil.copy2(C.SOURCE/'tools/core_stream.cpp',prototype/'core_stream.cpp')
    old=ROOT.parent/'parallel20c/04-physical-svf'
    physics=(old/'source/include/focus/live_shelf.hpp').read_text()
    physics=physics.replace('namespace focus::live {','namespace focus::physical {',1)
    (prototype/'include/focus/physical_shelf.hpp').write_text(physics)
    p=prototype/'include/focus/dynamics.hpp';t=p.read_text()
    patches=[('#include "live_shelf.hpp"','#include "live_shelf.hpp"\n#include "physical_shelf.hpp"\n#include "homotopy_alpha.hpp"'),
      ('for(std::size_t b=0;b+1<bands;++b)shelves[b].prepare(crossovers[b],sr);','for(std::size_t b=0;b+1<bands;++b){shelves[b].prepare(crossovers[b],sr);physicalShelves[b].prepare(crossovers[b],sr);}'),
      ('for(auto& shelf:shelves) {shelf.reset();shelf.setPoleRatio(1.);}','for(auto& shelf:shelves) {shelf.reset();shelf.setPoleRatio(1.);}\n        for(auto& shelf:physicalShelves) {shelf.reset();shelf.setPoleRatio(1.);}'),
      ('double wet[2]={input[0],input[1]};','double wet[2]={input[0],input[1]};\n            double physicalWet[2]={input[0],input[1]};'),
      ('wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);','wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);\n                physicalShelves[edge].setPoleRatio(ratio);\n                physicalWet[0]=physicalShelves[edge].process(physicalWet[0],0);physicalWet[1]=physicalShelves[edge].process(physicalWet[1],1);'),
      ('wet[0]*=bandGain.back();wet[1]*=bandGain.back();','wet[0]*=bandGain.back();wet[1]*=bandGain.back();\n            physicalWet[0]*=bandGain.back();physicalWet[1]*=bandGain.back();\n            if constexpr (homotopyAlpha!=0.) {\n                for(std::size_t c=0;c<2;++c)wet[c]=(1.-homotopyAlpha)*wet[c]+homotopyAlpha*physicalWet[c];\n            }'),
      ('std::array<live::Shelf,bands-1> shelves{};live::SixthRoot sixthRoot;','std::array<live::Shelf,bands-1> shelves{};live::SixthRoot sixthRoot;\n    std::array<physical::Shelf,bands-1> physicalShelves{};')]
    for a,z in patches:assert t.count(a)==1,a;t=t.replace(a,z,1)
    p.write_text(t)
    (prototype/'include/focus/homotopy_alpha.hpp').write_text('#pragma once\nnamespace focus {inline constexpr double homotopyAlpha=1.;}\n')
    # Adapt the previously frozen physical equations/tests; no copied audio or output corpus.
    e=(old/'engineering.cpp').read_text().replace('#include "source/include/focus/live_shelf.hpp"','#include "prototype/include/focus/physical_shelf.hpp"').replace('focus::live::Shelf','focus::physical::Shelf')
    # The textual replacement also changes baseline_focus; explicitly retain accepted-A type.
    e=e.replace('baseline_focus::physical::','baseline_focus::live::')
    (R/'branch_engineering.cpp').write_text(e)
    shutil.copy2(C.SOURCE/'include/focus/live_shelf.hpp',R/'baseline_live_shelf.hpp')
    build=[]
    for sanitized in [False,True]:
        label='branch-engineering'+('-sanitized' if sanitized else '')
        flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
        binary=R/label;cmd=COMPILER+flags+[str(R/'branch_engineering.cpp'),'-o',str(binary)]
        build.append(compile_it(cmd,R/label)|dict(binary=str(binary),sha256=sha(binary)))
    endpoints=[]
    for alpha in [0.,1.]:
        folder=R/'endpoints'/('alpha'+str(int(alpha)));shutil.copytree(prototype/'include',folder/'include')
        (folder/'include/focus/homotopy_alpha.hpp').write_text('#pragma once\nnamespace focus {inline constexpr double homotopyAlpha='+format(alpha,'.17g')+';}\n')
        lib=folder/'libendpoint.dylib';cmd=COMPILER+['-O3','-dynamiclib','-I'+str(folder/'include'),str(prototype/'core_stream.cpp'),'-o',str(lib)]
        build.append(compile_it(cmd,folder/'library')|dict(binary=str(lib),sha256=sha(lib)))
        endpoints.append(dict(alpha=alpha,library=str(lib),library_sha256=sha(lib),source=str(folder)))
    for sanitized in [False,True]:
        label='contract-endpoint1'+('-sanitized' if sanitized else '')
        flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitized else ['-O3']
        binary=R/label;cmd=COMPILER+flags+['-I'+str(R/'endpoints/alpha1/include'),str(R/'contract.cpp'),'-o',str(binary)]
        build.append(compile_it(cmd,R/label)|dict(binary=str(binary),sha256=sha(binary)))
    dump(R/'BUILD.json',build)
    train=['live-active-bus-hard-fast-r48000','auto-active-hard-manual-r048000']
    target=[f'live-active-bus-hard-fast-r{s}' for s in [44100,96000]]
    combined=list(dict.fromkeys(b['default_panel']+[f'live-active-bus-hard-fast-r{s}' for s in [44100,48000,96000]]))
    panel=[n for n in combined if n not in train]
    by={c['name']:c for c in b['cases']}
    assert len(combined)==21 and len(panel)==19 and set(train).isdisjoint(panel) and set(target)<=set(panel)
    assert 'speed-dev-soft-combined-r96000-q2p0' in panel
    priorreports=[ROOT/'W001-heavy-forensics/REPORT.md',ROOT/'W003-fast-dynamics/REPORT.md',ROOT/'W015-attack-scale-calibration/REPORT.md',old/'REPORT.md',ROOT.parent/'parallel20d/08-q-hybrids/REPORT.md']
    # Enumerate previous complete source identities, not fitted numerical outcomes.
    paths=subprocess.check_output(['rg','--files',str(ROOT.parent)],text=True).splitlines()
    seen=[Path(p) for p in paths if Path(p).name=='dynamics.hpp' and not Path(p).is_relative_to(R)]
    digest=sha(p);assert all(sha(q)!=digest for q in seen)
    novelty=dict(complete=True,scanned_prior_dynamics=len(seen),exact_prior_dynamics_found=False,
      previous_whole_branch='20c04 replaces the audio cascade with physical Cayley only; no parallel complete-cascade wet blend.',
      previous_q_hybrids='20d08 E036-E040 selects different section realizations by fixed Q position; no single global blend of complete wet cascades.',
      new_model='One single alpha blends two full15-shelf cascades after their common top gain. Each branch has independent complete audio histories. Shared16 analysis/envelopes/bandGains; no per-section interpolation.',
      prior_reports={str(q):sha(q) for q in priorreports})
    dump(R/'NOVELTY.json',novelty)
    pins={str(q):sha(q) for q in [R/'prepare.py',R/'run.py',R/'contract.cpp',R/'branch_engineering.cpp',R/'baseline_live_shelf.hpp',R/'NOVELTY.json',R/'BUILD.json',ROOT/'BASELINE.json',ROOT/'common.py',ROOT/'SCORER.py',ROOT/'CHARTER.md',Path(b['library']),Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]+priorreports}
    pins.update(b['source_pins'])
    for source in [prototype,R/'endpoints']:
        for q in source.rglob('*'):
            if q.is_file():pins[str(q)]=sha(q)
    for e in build:pins[e['binary']]=e['sha256']
    for n in train+panel:
        c=by[n]
        for key in ['input','reference','baseline_output']:
            assert sha(c[key])==c[key+'_sha256'];pins[c[key]]=c[key+'_sha256']
    plan=dict(complete=True,worker='W022',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),before_any_scientific_test_output=True,
      hypothesis='Global parallel-complete-cascade realization homotopy improves transient wet waveform agreement while keeping the current accepted envelope/gain model and safeguards.',
      model=dict(alpha_bounds=[0.,1.],alpha='single global constant for every signal/rate/control/band',
        wet='wetA=E056_complete_cascade(input)*topGain; wetB=physicalCayley_complete_cascade(input)*same_topGain; wet=(1-alpha)*wetA+alpha*wetB; explicit alpha==0 returns wetA unchanged.',
        sharing='Exact current16 analysis, envelope state/update, band gains, sixth roots, crossovers, three canonical Qs, top gain, master, Mix, limiter and Bypass behavior; only two independent audio-filter-history branches plus one wet blend.',
        physical_state='A0=[[-k,-1],[1,0]];g=zero*ratio;h=1/ratio;(I-g*A0)vnew=(I+g*A0)vold+g*[1,0]*(xprev+x); y=x+k*(h-1)*v1new+(h*h-1)*v2new.',
        static='At constant coefficients both cascades have same LTI transfer. For each physical section V1/X=g*(1-z^-2)/D,V2/X=g*g*(1+z^-1)^2/D; gh=zero.',
        stability='At zero forcing physical-section state energy change=-g*k*(v1new+v1old)^2<=0. This is not a proof of arbitrary forced full-cascade output boundedness; domain/cycle/actual branch stability tests reported separately.',
        no_selectors='No per-band/signal/rate/control selector, no bypass changes, delay/FIFO, parameter smoothing change, dynamics retune or per-case fitting.'),
      optimizer=dict(bounds=[0.,1.],evaluations=14,order='baseline0, bound1, then12 golden-section evaluations (2 initial interiors plus10 updates)',method='golden section with fc<=fd choosing lower interval; minimum observed finite full-wave meanMSE; ties smaller alpha then trial index. No global-optimum claim or after-failure fallback.'),
      training_names=train,training_objective='Mean of full stereo waveform MSE over each complete original stream, all frames (96000 and144000); equal stream weights; original raw128/control bounds; no alignment/gain/phase/trim/fit.',
      reserved_panel=panel,reserved_target_cases=target,dedup=dict(default19=b['default_panel'],analogue3=[f'live-active-bus-hard-fast-r{s}' for s in [44100,48000,96000]],union21=combined,excluded_training2=train,reserved_unique19=panel),
      target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
      gates='Unchanged strict RR AND peak<=1e-4 preservation; material delta<=max(.001,.05baseline)+1e-10RR/1e-8peak; both clipping count conventions; panel and all nested ABS/RR means<=baseline+1e-10,peak+1e-8. q2 mandatory. Complete19 reserved if finite. Conditional all248 only if normal/sanitized engineering, panel gates and >=1% ABS/RR reserved-fast analogue mean target pass, nonincreasing target peak.',
      engineering=dict(physical_unit_static_rows=480,physical_section_cycle_rows=144,domain_rows=2025,normal_and_asan_ubsan=True,static_tolerance='1e-8+1e-8*acceptedApeak',
        branch_preflight='Both endpoint1 custom contract normal+sanitized:6rates x18block comparisons,6reset,6threshold0 neutrality/onset,API0/finite. Physical branch stability validated before calibration; early reject if nonfinite or unbounded. Original Live stability test for selected complete model.',
        postselect='selected contract + original Live dynamics,observed controls,stability normal+ASan/UBSan; no huge downstream test if branchpreflight fails.'),
      endpoints=endpoints,candidate_freeze='Each adaptive trial exact source/library frozen before its training renders; selected exact source/library and binaries frozen before reserved outputs.',
      protocol='Original raw128 shortened only original bounds,fresh perstream,no addedreset/priming/resampling/alignment,clipped sample omission or gain/time/phase fits. Input/reference/accepted baseline read-only; casewise in-memory scalar scoring.',
      resource_cost='Two complete15BW6-shelf audio branches (45extra biquad/physical sections,stereo histories) plus2 wet weighted sums/sample; shared detector. No hardwareCPU claim; addedmemory/compute must be assessed before any native promotion.',
      new_reference_calls=0,production_changes=0,git_actions=0,device_actions=0,candidate_audio_saved=0,pins=pins)
    json.dumps(dict(ok=True,scalar=float(.5)),allow_nan=False)
    for name in ['prepare.py','run.py']:ast.parse((R/name).read_text())
    dump(R/'PLAN-FREEZE.json',plan);print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':main()
