from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
M = C.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def write(p, value):
    with Path(p).open('x') as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():
        assert sha(p)==h,p
    out=R/'candidate'
    (out/'include/focus').mkdir(parents=True)
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):
        shutil.copyfile(p,out/'include/focus'/p.name)
    (out/'tools').mkdir()
    shutil.copyfile(SOURCE/'tools/core_stream.cpp',out/'tools/core_stream.cpp')
    old=(out/'include/focus/dynamics.hpp').read_text()
    new=old
    edits=[
        ('            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));',
         '            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));\n            bandGainSmoothing[b]=1.-std::exp(-6.283185307179586476925286766559*double(frequency[b])/double(sr));'),
        ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
         '        energy={};reduction={};bandGain.fill(1.f);logGainState.fill(0.);curveAmplitude.fill(1.f);'),
        ('                bandGain[b]=float(std::clamp(std::max(minimumGain,shaped),1e-20,1.));',
         '                const float target=float(std::clamp(std::max(minimumGain,shaped),1e-20,1.));\n                if(target==1.f) {logGainState[b]=0.;bandGain[b]=1.f;}\n                else {\n                    logGainState[b]+=(std::log(double(target))-logGainState[b])*bandGainSmoothing[b];\n                    bandGain[b]=float(std::exp(logGainState[b]));\n                }'),
        ('    std::array<double,bands> energy{};',
         '    std::array<double,bands> energy{},logGainState{},bandGainSmoothing{};')]
    for a,b in edits:
        assert new.count(a)==1
        new=new.replace(a,b)
    (out/'include/focus/dynamics.hpp').write_text(new)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    prior=[]
    identical=[]
    semantic=[]
    for p in M.rglob('dynamics.hpp'):
        if p.is_relative_to(R):
            continue
        h=sha(p)
        prior.append(dict(path=str(p),sha256=h))
        if h==sha(out/'include/focus/dynamics.hpp'):
            identical.append(str(p))
        text=p.read_text()
        if 'std::log(double(target))' in text or 'logGainState' in text:
            semantic.append(str(p))
    assert not identical
    reports=[
        C/'W043-band-gain-ripple-smoothing/REPORT.md',
        C/'W045-detector-envelope-ripple-filter/REPORT.md',
        M/'parallel20b/03-gain-ballistics/REPORT.md',
        M/'parallel20b/12-speed-smoothing/REPORT.md',
        M/'parallel10/03-curve-smoothing/RESULT.md',
        M/'parallel20/04-double-bandgain/REPORT.md',
        C/'W037-steady-side-spectrum/REPORT.md']
    write(R/'NOVELTY.json',dict(complete=True,cached_dynamics_headers_checked=len(prior),exact_duplicates=identical,
        log_gain_identifier_or_exact_log_target_prior_hits=semantic,headers=prior,reviewed_reports=[str(p) for p in reports],
        distinction='Same fixed physical-center coefficient as W043, but exact natural-log gain state and exp conversion: a geometric rather than arithmetic EMA. Its different Jensen mean/transient strength is the only new domain. Not W045 energy filtering, asymmetric attack/release ballistics, curve/control smoothing, new constants, lookup approximations or staging. No semantic identity claim follows merely from header hashes.'))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(out/'include')]
    builds=[('library',flags+['-dynamiclib',str(out/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),
            ('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name,argv in builds:
        p=subprocess.run(argv,text=True,capture_output=True)
        (R/(name+'-compile.stdout')).write_text(p.stdout)
        (R/(name+'-compile.stderr')).write_text(p.stderr)
        assert p.returncode==0,(name,p.stderr)
    fast=read(C/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel=list(dict.fromkeys(baseline['default_panel']+fast))
    assert len(panel)==21 and len(fast)==3
    by={c['name']:c for c in baseline['cases']}
    assert set(panel)<=set(by)
    paths=[R/'prepare.py',R/'minimal.cpp',R/'minimal',R/'libcandidate.dylib',R/'run.py',R/'candidate.patch',R/'NOVELTY.json',C/'SCORER.py',C/'common.py',C/'BASELINE.json',C/'libcurrent-main.dylib',C/'CHARTER.md',C/'W003-fast-dynamics/PLAN-FREEZE.json']
    paths+=reports+list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp']
    for name in panel:
        for k in ['input','reference','baseline_output']:
            p=Path(by[name][k])
            assert sha(p)==by[name][k+'_sha256']
            paths.append(p)
    pins={str(p):sha(p) for p in paths}
    for p in [R/'prepare.py',R/'run.py',C/'SCORER.py',C/'common.py']:
        ast.parse(p.read_text())
    json.dumps(dict(value=True,number=0.,nullable=None),allow_nan=False)
    write(R/'PLAN-FREEZE.json',dict(complete=True,worker='W048',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=baseline['main_commit'],hypothesis='Exact log-gain EMA with unchanged physical-center cutoff may suppress active fast/deep attenuation ripple with different geometric mean/transient strength than W043. No vendor architecture inference.',
        equations=dict(target='Original float(std::clamp(std::max(minimumGain,shaped),1e-20,1.)) unchanged',
            coefficient='c_b=1-exp(-2*pi*f_b/sr), double, f_b=unchanged stored physical band center; identical to W043',
            reset='ell_b=0 double, bandGain=1 float',
            update='if target==1.f: ell_b=0 and bandGain=1.f exactly; else ell_b += (std::log(double(target))-ell_b)*c_b; bandGain=float(std::exp(ell_b)); before audio',
            math='Natural log/exp exactly from std library, no lookup/approximation. Equivalent geometric EMA in real arithmetic, distinct from W043 arithmetic EMA.',
            free_parameters=0,fitted_parameters=0,alternatives=0),
        scope='Only post-law clamped bandgain target transport. Analysis/envelopes/curve/law/master/exact E056 shelf and other7 headers/core transport unchanged. No W031 bank/W045 energy filter/audio FIFO/control staging/added API latency. Measure causal scalar log-step response separately from impulse/API latency.',
        out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=fast,
        target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease_tolerance=1e-8),diagnostic_full248=False,
        gates=dict(strict='Retain every baseline RR AND peak<=1e-4 record',material='Perrecord RR/peak increase <= max(.001,.05*baseline)+1e-10 RR/1e-8 peak',
            clipping='No increased percase count absY>=.989999 with absRef<.9; retain legacy.99',
            means='Panel and every complete nested primary ABS/RR/peak mean nonincrease within1e-10/1e-10/1e-8',
            q2='Retain baseline clip/material/strict and means protections; no inherited E056 benefit credited to W048'),
        conditional_extension='Only if initial21 target and every regression gate pass: same candidate all248. Full sanitizer/block/reset/CPU cost study only if qualified; no alternative or fallback after failure.',
        engineering='Before science: independent expm1 coefficient oracle, actual-process affine log EMA vs delta update and exp-to-float tolerance, geometric constant-target closed form, log/linear finite-domain and unity/reset checks, neutral+active impulse/API0 at six rates. Scalar target-step response crossing is causal attenuation, not audio delay. Current baseline reproduces21 arrays uint32-exact and all scalars before candidate science.',
        processing='Fresh core perstream, original raw128 shortened only original bounds, original windows/projections, casewise memory then discard. No fittedgain/time/phase/alignment/resampling/reset/preroll/clipped omission.',
        permissions=dict(reference_calls=0,Git_mutations=0,device_actions=0,production_edits=0,audio_files_created=0),builds=[dict(name=n,argv=a) for n,a in builds],pins=pins))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'headers',len(prior),'log_search_hits',len(semantic),flush=True)

if __name__=='__main__':
    main()
