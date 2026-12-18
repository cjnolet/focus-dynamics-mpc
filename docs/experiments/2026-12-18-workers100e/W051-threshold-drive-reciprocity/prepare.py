from pathlib import Path
import ast, datetime, difflib, hashlib, json, re, shutil, subprocess, sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
C=R.parent
M=C.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())

def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    baseline=read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    out=R/'candidate'
    (out/'include/focus').mkdir(parents=True)
    (out/'tools').mkdir()
    for p in (SOURCE/'include/focus').glob('*.hpp'):shutil.copyfile(p,out/'include/focus'/p.name)
    shutil.copyfile(SOURCE/'tools/core_stream.cpp',out/'tools/core_stream.cpp')
    p=out/'include/focus/dynamics.hpp'
    old=p.read_text()
    before='            thresholdAmplitude+=(amplitudeTarget-thresholdAmplitude)*controlSmoothing;'
    after='            thresholdAmplitude=1./thresholdDrive;'
    assert old.count(before)==1
    new=old.replace(before,after)
    p.write_text(new)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    headers=[];duplicates=[];reciprocal_authorities=[]
    pattern=re.compile(r'thresholdAmplitude\s*=\s*1\.?\s*/\s*thresholdDrive')
    for p in M.rglob('dynamics.hpp'):
        if p.is_relative_to(R):continue
        h=sha(p);headers.append(dict(path=str(p),sha256=h))
        if h==sha(out/'include/focus/dynamics.hpp'):duplicates.append(str(p))
        if pattern.search(p.read_text()):reciprocal_authorities.append(str(p))
    assert not duplicates and not reciprocal_authorities
    reports=['workers100e/W015-attack-scale-calibration/REPORT.md','workers100e/W025-common-envelope-time-scale/REPORT.md','workers100e/W033-capped-low-frequency-time/REPORT.md','workers100e/W045-detector-envelope-ripple-filter/REPORT.md','prepare_inverse_curve.py','prepare_dual_drive_continuous_unit_clear.py']
    dump(R/'NOVELTY.json',dict(complete=True,headers=headers,exact_duplicates=duplicates,reciprocal_floor_authorities=reciprocal_authorities,reviewed=reports,
        distinction='One existing floor state becomes the algebraic reciprocal of existing smoothed drive. No change to drive target/time, detector, Knee or curve reciprocal morph. No new state or calibrated constant. This is not a simple tau sweep.'))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(out/'include')]
    builds=[('library',flags+['-dynamiclib',str(out/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for name,argv in builds:
        q=subprocess.run(argv,capture_output=True,text=True)
        (R/(name+'-compile.stdout')).write_text(q.stdout)
        (R/(name+'-compile.stderr')).write_text(q.stderr)
        assert q.returncode==0,(name,q.stderr)
    targets=['adjust-threshold-r48000','adjust-threshold-r96000','warm-threshold-speed10-r48000','warm-threshold-speed40-r48000']
    panel=list(dict.fromkeys(baseline['default_panel']+targets))
    by={c['name']:c for c in baseline['cases']}
    assert set(panel)<=set(by) and len(panel)==23
    pins=[R/p for p in ['prepare.py','run.py','minimal.cpp','minimal','candidate.patch','libcandidate.dylib','NOVELTY.json']]
    pins+=[C/p for p in ['SCORER.py','common.py','BASELINE.json','CHARTER.md']]
    pins+=[M/p for p in reports]
    pins+=list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp']
    for name in panel:
        for key in ['input','reference','baseline_output']:
            p=Path(by[name][key]);assert sha(p)==by[name][key+'_sha256'];pins.append(p)
    for p in [R/'prepare.py',R/'run.py',C/'SCORER.py',C/'common.py']:ast.parse(p.read_text())
    json.dumps(dict(ok=True,number=0.,nullable=None),allow_nan=False)
    dump(R/'PREFLIGHT-NOTE.json',dict(complete=True,note='One exploratory metadata print indexed process_controls as a sequence and raised KeyError1 before any lane/model creation/freeze/output. Corrected inspection uses control dictionaries; no scientific output or frozen source affected.'))
    pins.append(R/'PREFLIGHT-NOTE.json')
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W051',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=baseline['main_commit'],hypothesis='Independent positive/negative Threshold amplitude smoothers need not stay reciprocal during control changes; using reciprocal drive as the floor authority may improve threshold transients.',
        equations=dict(drive='D += (floatAmplitude(-quantizedThreshold)-D)*alpha20, unchanged, Dreset1',amplitude='A=1/D after same-sample D update; replaces independent A += (amp(T)-A)*alpha20 only',floor='A^8 via existing three squarings; all gain law/shelf/master arithmetic unchanged',reset='D=A=1 unchanged',alternatives=0,fitted_parameters=0),
        scope='Only one assignment in dynamics.hpp. Keep unused amplitudeTarget expression, all seven other headers and core_stream byte-identical. Mathematical warm reciprocal law, not bit-exact static lookup equality: float32 amp(T) can differ from 1/amp(-T). No FIFO, time alignment, fitted gain, signal-specific rules or new parameters.',
        out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=targets,target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),diagnostic_full248=False,
        gates=dict(strict='Retain every baseline record with RR AND peak<=1e-4',material='RR/peak increase <=max(.001,.05baseline)+1e-10RR/1e-8peak',clipping='No percase increased count(absY>=.989999 and absRef<.9), retain legacy .99',means='Panel and every complete nested primary ABS/RR/peak mean nonincrease1e-10/1e-10/1e-8',target='Equal-case four threshold-automation full ABS and RR improve>=1pct, meanpeak nonincrease'),
        engineering='Before waveform outputs: exact reciprocal assignment and product error<=2^-52, positive finite domain/floor/reset across8/44.1/48/88.2/96/192k and stepped Threshold, neutral/active impulse onset/API0; report original-independent-A departure and static lookup reciprocal difference. Verify all23 saved baseline output hashes/scalars exact.',
        conditional_extension='Full248 only if every initial23 gate and target passes. Advanced variable-block/reset/ASan+UBSan/fresh/native387/ARM/UI/state/CPU remains root qualification; no fallback model.',
        processing='Fresh core/originalraw128 bounds/windows, exact current baseline, one case in memory then discarded. No audio arrays saved or new Waves calls.',
        permissions=dict(reference_calls=0,Git_mutations=0,production_edits=0,device_actions=0,audio_files=0),builds=[dict(name=name,argv=argv) for name,argv in builds],pins={str(p):sha(p) for p in pins}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'headers',len(headers),flush=True)

if __name__=='__main__':main()
