from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess

R=Path(__file__).resolve().parent
C=R.parent
M=C.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def write(p,o):
    with Path(p).open('x') as f:f.write(json.dumps(o,indent=2,allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    baseline=read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    out=R/'candidate';(out/'include/focus').mkdir(parents=True)
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):shutil.copyfile(p,out/'include/focus'/p.name)
    (out/'tools').mkdir();shutil.copyfile(SOURCE/'tools/core_stream.cpp',out/'tools/core_stream.cpp')
    old=(out/'include/focus/dynamics.hpp').read_text();new=old
    edits=[
      ('            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));',
       '            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));\n            bandGainSmoothing[b]=1.-std::exp(-6.283185307179586476925286766559*double(frequency[b])/double(sr));'),
      ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);',
       '        energy={};reduction={};bandGain.fill(1.f);bandGainState.fill(1.);curveAmplitude.fill(1.f);'),
      ('                bandGain[b]=float(std::clamp(std::max(minimumGain,shaped),1e-20,1.));',
       '                const float target=float(std::clamp(std::max(minimumGain,shaped),1e-20,1.));\n                if(target==1.f) {bandGainState[b]=1.;bandGain[b]=1.f;}\n                else {\n                    bandGainState[b]+=(double(target)-bandGainState[b])*bandGainSmoothing[b];\n                    bandGain[b]=float(bandGainState[b]);\n                }'),
      ('    std::array<double,bands> energy{};',
       '    std::array<double,bands> energy{},bandGainState{},bandGainSmoothing{};')]
    for a,b in edits:assert new.count(a)==1;new=new.replace(a,b)
    (out/'include/focus/dynamics.hpp').write_text(new)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    # Exact candidate identity check over every cached dynamics header, before freeze.
    prior=[];identical=[]
    for p in M.rglob('dynamics.hpp'):
        if p.is_relative_to(R):continue
        h=sha(p);prior.append(dict(path=str(p),sha256=h))
        if h==sha(out/'include/focus/dynamics.hpp'):identical.append(str(p))
    assert not identical
    write(R/'NOVELTY.json',dict(complete=True,cached_dynamics_headers_checked=len(prior),exact_duplicates=identical,headers=prior,
        reviewed_reports=['parallel20b/03-gain-ballistics/REPORT.md','parallel20b/12-speed-smoothing/REPORT.md','parallel10/03-curve-smoothing/RESULT.md','parallel20d/13-profile-geometry/REPORT.md','parallel20/04-double-bandgain/REPORT.md','workers100e/W037-steady-side-spectrum/REPORT.md'],
        distinction='Fixed physical-center-frequency symmetric one-pole on clamped float gain targets, explicit target1 unity reset. Not attack/release gain-ballistics, Speed20ms, curve20ms, double/root precision, table/root or staging.'))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(out/'include')]
    builds=[('library',flags+['-dynamiclib',str(out/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),
            ('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name,argv in builds:
        p=subprocess.run(argv,text=True,capture_output=True)
        (R/(name+'-compile.stdout')).write_text(p.stdout);(R/(name+'-compile.stderr')).write_text(p.stderr)
        assert p.returncode==0,(name,p.stderr)
    fast=read(C/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel=list(dict.fromkeys(baseline['default_panel']+fast));assert len(panel)==21 and len(fast)==3
    by={c['name']:c for c in baseline['cases']};assert set(panel)<=set(by)
    pins={}
    paths=[R/'prepare.py',R/'minimal.cpp',R/'minimal',R/'libcandidate.dylib',R/'run.py',R/'candidate.patch',R/'NOVELTY.json',C/'SCORER.py',C/'common.py',C/'BASELINE.json',C/'libcurrent-main.dylib',C/'CHARTER.md',C/'W003-fast-dynamics/PLAN-FREEZE.json',C/'W037-steady-side-spectrum/REPORT.md']
    paths+=list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp']
    for n in panel:
        for k in ['input','reference','baseline_output']:
            p=Path(by[n][k]);assert sha(p)==by[n][k+'_sha256'];paths.append(p)
    for p in paths:pins[str(p)]=sha(p)
    for p in [R/'prepare.py',R/'run.py',C/'SCORER.py',C/'common.py']:ast.parse(p.read_text())
    json.dumps(dict(value=True,number=0.,nullable=None),allow_nan=False)
    write(R/'PLAN-FREEZE.json',dict(complete=True,worker='W043',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=baseline['main_commit'],hypothesis='W037 HardSpeed1 modulation-bin error may be reduced by causal per-band active-attenuation gain ripple smoothing; this does not identify vendor architecture.',
        equations=dict(target='Original float(std::clamp(std::max(minimumGain,shaped),1e-20,1.)) unchanged',coefficient='c_b=1-exp(-2*pi*f_b/sr), double, f_b=unchanged stored physical band center',reset='g_b=1 double',update='if target==1.f: g_b=1 exactly, output=1.f; else g_b += (double(target)-g_b)*c_b, bandGain=float(g_b); update before audio',free_parameters=0,fitted_parameters=0,alternatives=0),
        scope='Only bandgain target transport. Analysis/envelopes/curve/law/master/exact accepted E056 shelf and all other headers unchanged; no W031 bank, audio FIFO, staging, new API, or added audio latency. Causal attenuation response differs from onset/API latency.',
        out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=fast,
        target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease_tolerance=1e-8),
        diagnostic_full248=False,
        gates=dict(strict='Retain every baseline RR AND peak<=1e-4 record',material='Perrecord RR/peak increase <= max(.001,.05*baseline)+1e-10 RR/1e-8 peak',clipping='No increased percase count absY>=.989999 with absRef<.9; retain legacy.99',means='Panel and every complete nested primary ABS/RR/peak mean nonincrease within1e-10/1e-10/1e-8',q2='Retain fixed baseline clip/material/strict and means protections; no inherited E056 benefit credited to W043'),
        conditional_extension='Only if initial21 target and every regression gate pass: same candidate all248 and separate seen W037eight Spectrum diagnostic; full sanitizer/block/CPU only if qualified. No alternative after failure.',
        engineering='Before science: expm1 independent coefficient oracle six rates, actual per-sample recurrence/float cast/convex domain, unity-target and reset, neutral impulse onset/API0; current baseline library reproduces all21 cached arrays bitexact and full/named scalars before candidate.',
        processing='Fresh core perstream, original raw128 shortened only original bounds, original windows/projections; no fitted gains/phase/time, no alignment/resampling/reset/preroll/clipped omission. Single case memory, no output media saved.',
        permissions=dict(reference_calls=0,Git_mutations=0,device_actions=0,production_edits=0,audio_files_created=0),
        communication_interruption='Root reported prior transport disconnect before lane creation. Lane absent; no W043 executor or outputs had launched. Process enumeration unavailable (sysmond absent); no variant/replay/model change.',
        builds=[dict(name=n,argv=a) for n,a in builds],pins=pins))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'headers',len(prior),flush=True)

if __name__=='__main__':main()
