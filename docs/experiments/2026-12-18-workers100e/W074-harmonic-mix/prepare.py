from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent;C=R.parent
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
    out=R/'candidate';(out/'include/focus').mkdir(parents=True);(out/'tools').mkdir()
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):shutil.copyfile(p,out/'include/focus'/p.name)
    shutil.copyfile(SOURCE/'tools/core_stream.cpp',out/'tools/core_stream.cpp')
    p=out/'include/focus/dynamics.hpp';old=p.read_text()
    # Start from the reviewed independent-Mix/outer-Bypass topology only.
    separated=(C/'W067-mix-bypass-separation/candidate/include/focus/dynamics.hpp').read_text()
    before='''            if(!fullWet)for(std::size_t b=0;b<bands;++b)
                effectiveBandGain[b]=float((1.-mixBlend+mixBlend*gain*double(bandGain[b]))/effectiveMaster);'''
    after='''            const double weight=fullWet?1.:mixBlend*gain/effectiveMaster;
            // Harmonic interpolation weights inverse gain/compression depth.
            if(!fullWet)for(std::size_t b=0;b<bands;++b)
                effectiveBandGain[b]=float(1./((1.-weight)+weight/double(bandGain[b])));'''
    assert separated.count(before)==1
    new=separated.replace(before,after).replace('// Research: independent internal Mix and outer Bypass states.','// Research: harmonic internal Mix and independent outer Bypass.')
    p.write_text(new)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    flags=['clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(out/'include')]
    builds=[('library',flags+['-dynamiclib',str(out/'tools/core_stream.cpp'),'-o',str(R/'libcandidate.dylib')]),('minimal',flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')])]
    for label,argv in builds:
        q=subprocess.run(argv,capture_output=True,text=True)
        (R/(label+'-compile.stdout')).write_text(q.stdout);(R/(label+'-compile.stderr')).write_text(q.stderr)
        assert q.returncode==0,q.stderr
    prior=read(C/'W064-filter-gain-mix/PLAN-FREEZE.json');panel,targets=prior['panel'],prior['target_cases']
    assert len(panel)==51 and len(targets)==34
    by={c['name']:c for c in baseline['cases']};assert set(targets)<=set(panel)<=set(by)
    diagnostics=read(C/'W072-per-shelf-mix/DIAGNOSTIC-INVENTORY.json')
    assert len(diagnostics['streams'])==16
    dump(R/'DIAGNOSTIC-INVENTORY.json',diagnostics)
    # Scoped source/report novelty check, excluding archived source/candidates/builds.
    terms=['harmonic mix','harmonic band','reciprocal depth','inverse-gain mix','weight/double(bandgain']
    hits=[];searched=0
    for p in sorted(C.parent.rglob('REPORT*.md')):
        if any(t in p.parts for t in ['source','candidate','build','docs','mpc-plugin-builder-sdk']):continue
        text=p.read_text(errors='replace').lower();searched+=1
        found=[t for t in terms if t in text]
        if found:hits.append(dict(path=str(p),terms=found,sha256=sha(p)))
    assert not hits,hits
    dump(R/'NOVELTY.json',dict(complete=True,scoped_reports=searched,terms=terms,hits=hits,
        distinction='W064/W067 arithmetic-band interpolation; W065 geometric-band power; W069/W072 audio mixtures per SOS/whole shelf; W070 pole ratio; W071 zero location. This single fixed model instead interpolates inverse band gain then reciprocates, with W067 independent Mix/Bypass. No prior scoped report describes it. Scoped scan does not prove global semantic uniqueness.'))
    pins=[R/p for p in ['prepare.py','run.py','finalize.py','minimal.cpp','minimal','libcandidate.dylib','candidate.patch','DIAGNOSTIC-INVENTORY.json','NOVELTY.json']]
    pins += [C/p for p in ['BASELINE.json','SCORER.py','common.py','CHARTER.md','DISPATCH-NOTES.md','W064-filter-gain-mix/PLAN-FREEZE.json','W064-filter-gain-mix/REPORT-v2.md','W065-weighted-log-mix/REPORT.md','W066-manual-mix-linearity/REPORT.md','W067-mix-bypass-separation/REPORT.md','W067-mix-bypass-separation/candidate/include/focus/dynamics.hpp','W072-per-shelf-mix/DIAGNOSTIC-INVENTORY.json']]
    pins+=list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp',Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input','reference','baseline_output']:
            p=Path(by[name][key]);assert sha(p)==by[name][key+'_sha256'];pins.append(p)
    for d in diagnostics['streams']:
        for key in ['input','reference']:
            p=Path(d[key]);assert sha(p)==d[key+'_sha256'];pins.append(p)
    for name in ['prepare.py','run.py','finalize.py']:ast.parse((R/name).read_text())
    json.dumps(dict(boolean=True,number=0.,nullable=None),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W074',experiment_count=1,candidate_count=1,fitted_parameters=0,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_outputs_before_freeze=False,
        baseline_commit=baseline['main_commit'],hypothesis='Mix scales inverse gain/compression-drive denominator; harmonic effective bands may explain the Auto/Manual non-parallel Mix residual.',
        equations=dict(reset='g=m=q=1; first nonempty Bypass sets q=0 only; zero-count inert.',
            recurrence='g original target/k20; m+=(clampedMix*.01-m)*k20 independent Bypass; qTarget=Bypass?0:1; q+=(qTarget-q)*(Bypass?k10:k20), event-sample. k20=1-exp(-1/(sr*.020)), k10=1-exp(-1/(sr*.010)).',
            master='master=fullWet?g:1-m+m*g; w=fullWet?1:m*g/master.',
            bands='At m!=1: effectiveBand[j]=float(1/((1-w)+w/double(rawBand[j]))). Original float adjacent ratios, original approximate sixth-root, E056 shelf coefficients/cascade. At m==1: exact original raw float bands.',
            output='Wet cascade multiplied by effectiveBand.back() using original order; internal=master*wet; output=clip(input+q*(internal-input),-.99,.99). At m==1 exact original gain*wet and input+q*(gain*wet-input) arithmetic retained.',
            edges='Finite clamped m in[0,1], originalg>0 and rawBand in[1e-20,1] imply master>0,w in[0,1],effectiveBand in[rawBand,1]. m0 yields unity master/bands. Actual q2Mix63 is not fullwet.',
            unchanged='Raw detectors/envelope/curve/gain laws/getters unchanged. No other parameters/calibration/fallback, FIFO, staging, delay, fit/alignment or conditional model.'),
        distinction='Harmonic inverse-gain interpolation differs from arithmetic W064/W067, geometric W065, local audio Mix W069/W072, pole-ratio W070 and zero-location W071. W060/W066 motivate non-parallel structure only.',
        out=str(R/'science'),library=str(R/'libcandidate.dylib'),panel=panel,target_cases=targets,
        selection='Exact W064 fixed default19+fast+34 partialMixAuto: 51 deduplicated streams; same order/data/windows.',
        target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),diagnostic_full248=False,
        gates=dict(target='34 primarytarget ABS/RR>=1percentlower; peaknonincrease1e-8',strict='Every original RR AND peak<=1e-4 retained',material='RR/peak delta<=max(.001,.05baseline)+1e-10RR/1e-8peak',clipping='Unexpectedclipcounts never increase .989999; legacy.99 retained',means='Panel/all completednested primaryABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='6rates8/44.1/48/88.2/96/192k; independent harmonic algebra and conditioned complexB/A response bound; finite/domain/reset/block1,37,128/neutralwire/zero-count; independentm/qrecurrence8eps*(n+1); internalBypassindependence; inputrelativeonset/API0; cached/procedural actualfullwetBypassuint32identity. No false exact independent arithmetic predicate.',
        diagnostic='8 partialMix63 Auto/Manual +8pairedMix100 existing cachedprobes; original full+ninenamed stereo windows; no new oracle; diagnostic cannot override broad gates.',
        conditional_extension='Full248 only if primary and everypanelgatepass; noARM/extendednativeafterreject.',
        processing='Freshcoreperstream; immutablecommon/scorer; originalraw128shortenedonlyatoriginalbounds; casewisediscard; noreset/priming/gainfit/timealign/mask/resampling.',
        current_main_scope='E056nominalCAPIresearch; rootownsseparateQuickMatchbank/native387/sourcecompatibility; nevertransplantwrapper.',
        permissions=dict(reference_calls=0,Git_mutations=0,production_edits=0,device_actions=0,candidate_audio_files=0,subagents=0),builds=[dict(name=n,argv=a) for n,a in builds],pins={str(p):sha(p) for p in pins}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'targets',len(targets),flush=True)
if __name__=='__main__':main()
