from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(C / 'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    out = R / 'candidate'
    (out / 'include/focus').mkdir(parents=True)
    (out / 'tools').mkdir()
    for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
        shutil.copyfile(p, out / 'include/focus' / p.name)
    shutil.copyfile(SOURCE / 'tools/core_stream.cpp', out / 'tools/core_stream.cpp')
    p = out / 'include/focus/dynamics.hpp'
    old = p.read_text()
    new = old.replace('gain=blend=1.;', 'gain=blend=mixBlend=1.;')
    new = new.replace('const double blendTarget=p.bypass?0.:double(p.mix)*.01;',
        'const double blendTarget=p.bypass?0.:1.;\n        const double mixTarget=double(p.mix)*.01;')
    new = new.replace('double gain=1.,blend=1.,inputPower=0.,outputPower=0.;',
        'double gain=1.,blend=1.,mixBlend=1.,inputPower=0.,outputPower=0.;')
    before = '''            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.
            // The top-band attenuation follows the cascade (static telescope).
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float ratio=sixthRoot(bandGain[r]/bandGain[edge]);
                shelves[edge].setPoleRatio(ratio);
                wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
            }
            wet[0]*=bandGain.back();wet[1]*=bandGain.back();
            // Live measured response starts on the event sample. These smoothers
            // update before audio and add no audio/control staging queue.
            gain+=(gainTarget-gain)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            double output[2];
            for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);'''
    after = '''            // Research: independent internal Mix and outer Bypass states.
            // Mix moves each numerator zero from the original pole toward its original zero.
            gain+=(gainTarget-gain)*controlSmoothing;
            mixBlend+=(mixTarget-mixBlend)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            const bool fullWet=mixBlend==1.;
            const double effectiveMaster=fullWet?gain:(1.-mixBlend)+mixBlend*gain;
            const double weight=fullWet?1.:mixBlend*gain/effectiveMaster;
            const double effectiveTop=fullWet?double(bandGain.back()):(1.-weight)+weight*double(bandGain.back());
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float rawRatio=sixthRoot(bandGain[r]/bandGain[edge]);
                if(fullWet)shelves[edge].setPoleRatio(rawRatio);
                else shelves[edge].setZeroWeight(rawRatio,weight);
                wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
            }
            wet[0]*=effectiveTop;wet[1]*=effectiveTop;
            double output[2];
            for(std::size_t c=0;c<2;++c)output[c]=fullWet?
                std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99):
                std::clamp(input[c]+blend*(effectiveMaster*wet[c]-input[c]),-.99,.99);'''
    assert new.count(before) == 1
    new = new.replace(before, after)
    assert new != old
    p.write_text(new)
    (R / 'candidate.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    p = out / 'include/focus/live_shelf.hpp'
    shelf_old = p.read_text()
    marker = '    double process(double x,std::size_t c) noexcept {'
    section_method = """    // Research: preserve the original dynamic pole and morph numerator zero.
    void setZeroWeight(double ratio,double weight) noexcept {
        const double pole=zero*ratio,effectiveZero=pole+weight*(zero-pole);
        const double den=1.+pole*k+pole*pole;
        const double difference=effectiveZero-pole,sum=effectiveZero+pole;
        const double squareDifference=difference*sum;
        c0=(difference*k+squareDifference)/den;
        c1=2.*squareDifference/den;
        c2=(-difference*k+squareDifference)/den;
        a1=2.*(pole*pole-1.)/den;a2=(1.-pole*k+pole*pole)/den;
        identity=effectiveZero==pole;
    }
"""
    assert shelf_old.count(marker)==1
    shelf_new=shelf_old.replace(marker,section_method+marker)
    marker='    double process(double x,std::size_t channel) noexcept {'
    assert shelf_new.count(marker)==1
    shelf_new=shelf_new.replace(marker,'    void setZeroWeight(double ratio,double weight) noexcept {for(auto& section:sections)section.setZeroWeight(ratio,weight);}'+'\n'+marker)
    p.write_text(shelf_new)
    with (R/'candidate.patch').open('a') as f:
        f.write(''.join(difflib.unified_diff(shelf_old.splitlines(True),shelf_new.splitlines(True),fromfile='a/include/focus/live_shelf.hpp',tofile='b/include/focus/live_shelf.hpp')))
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
        '-isystem', 'SDKROOT/usr/include/c++/v1', '-I'+str(out / 'include')]
    builds = [('library', flags + ['-dynamiclib', str(out / 'tools/core_stream.cpp'), '-o', str(R / 'libcandidate.dylib')]),
        ('minimal', flags + [str(R / 'minimal.cpp'), '-o', str(R / 'minimal')])]
    for label, argv in builds:
        q = subprocess.run(argv, capture_output=True, text=True)
        (R / (label+'-compile.stdout')).write_text(q.stdout)
        (R / (label+'-compile.stderr')).write_text(q.stderr)
        assert q.returncode == 0, q.stderr
    prior = read(C / 'W064-filter-gain-mix/PLAN-FREEZE.json')
    panel, targets = prior['panel'], prior['target_cases']
    assert len(panel) == 51 and len(targets) == 34
    by = {c['name']: c for c in baseline['cases']}
    assert set(targets) <= set(panel) <= set(by)
    meta = read(C / 'W060-mix-linearity/METADATA-PREFLIGHT.json')
    manual=read(C / 'W066-manual-mix-linearity/METADATA-PREFLIGHT.json')
    acquisition=read(C / 'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json')
    for pair, record in zip(manual['pairs'], acquisition['cases']):
        assert record['actual_process_controls'] == pair['mix100_case']['actual_exposed_core_controls']
        assert record['input_raw_sha256'] == pair['input_raw_sha256']
        pair['reference100']=record['reference_raw'];pair['reference100_sha256']=record['reference_raw_sha256']
    meta['pairs'] += manual['pairs']
    dump(R/'DIAGNOSTIC-CASES.json',meta)
    pins = [R / p for p in ['prepare.py', 'run.py', 'finalize.py', 'minimal.cpp', 'minimal', 'libcandidate.dylib', 'candidate.patch', 'DIAGNOSTIC-CASES.json', 'NOVELTY.json']]
    pins += [C / p for p in ['BASELINE.json', 'SCORER.py', 'common.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
        'W064-filter-gain-mix/PLAN-FREEZE.json', 'W064-filter-gain-mix/REPORT-v2.md', 'W064-filter-gain-mix/RESULT-v2.json',
        'W064-filter-gain-mix/candidate.patch', 'W060-mix-linearity/PLAN-FREEZE.json',
        'W060-mix-linearity/REPORT.md', 'W060-mix-linearity/RESULT.json', 'W060-mix-linearity/METADATA-PREFLIGHT.json', 'W066-manual-mix-linearity/REPORT.md','W066-manual-mix-linearity/METADATA-PREFLIGHT.json','oracle10-manual-mix-linearity/ACQUISITION-RESULT.json','W065-weighted-log-mix/REPORT.md','W067-mix-bypass-separation/REPORT.md','W069-per-section-mix/REPORT.md','W070-pole-ratio-mix/REPORT.md','W070-pole-ratio-mix/RESULT.json']]
    pins += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    pins += [Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            p = Path(by[name][key]); assert sha(p) == by[name][key+'_sha256']; pins.append(p)
    for pair in meta['pairs']:
        p = Path(pair['mix63_case']['input_f32'])
        assert sha(p) == pair['input_raw_sha256']; pins.append(p)
        for mix in [63, 100]:
            assert pair[f'mix{mix}_case']['input_f32_sha256'] == pair['input_raw_sha256']
            p = Path(pair[f'reference{mix}'])
            assert sha(p) == pair[f'reference{mix}_sha256']; pins.append(p)
    for name in ['prepare.py', 'run.py', 'finalize.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W071', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        baseline_commit=baseline['main_commit'], hypothesis='Mix moves each numerator zero linearly from its original dynamic pole toward its original fixed zero, retaining original poles and raw compression bands, with independent internal Mix and outer Bypass.',
        distinction='W070 moved the pole at fixed zero. W071 retains original pole p=z*rawSixthRoot(float(rawGnext/rawGprev)) and changes physical numerator zero to p+w*(z-p). W069 stage-audio blend instead linearly combines complete numerator polynomials: its quadratic-zero term differs by w*(1-w)*(z-p)^2. W064/W067 amplitude, W065 geometric bands are separate. No tuning or alternate candidate.',
        equations=dict(reset='g=m=q=1. First nonempty call with Bypass sets q=0 only. Zero-count call remains inert.',
            targets='g original E056 master target; mTarget=clampedFiniteMix*.01 independent of Bypass; qTarget=Bypass?0:1.',
            recurrence='g+=(gTarget-g)*k20; m+=(mTarget-m)*k20; q+=(qTarget-q)*(Bypass?k10:k20), event-sample updates; k20=1-exp(-1/(sr*.020)), k10=1-exp(-1/(sr*.010)).',
            partial='master=(1-m)+m*g; w=m*g/master; rawRatio=existingSixthRoot(float(rawGnext/rawGprev)); p=z*double(rawRatio); zeff=p+w*(z-p) in binary64; original k=1/Q. D=(1+p*k+p*p,2*(p*p-1),1-p*k+p*p); N=(1+zeff*k+zeff*zeff,2*(zeff*zeff-1),1-zeff*k+zeff*zeff). Each SOS has high-frequency gain1. Residual c=(N-D)/D0 computed through factored difference. effTop=(1-w)+w*double(rawG.back); internal=master*effTop*cascade; output=clamp(input+q*(internal-input),-.99,.99).',
            full_wet='At exact m==1 use original float rawRatio (converted exactly to double), original raw top and EXACT E056 input+q*(g*originalWet-input) arithmetic. All unchanged-Mix100 streams including Bypass must be uint32-bitexact to E056.',
            edges='m continues during Bypass. q has no detector/filter/coefficient dependency. Finite clamped m in[0,1], positive original g give master>0; no epsilon/clamp/fallback. At exact m0, w0, zeff=p, N=D, residualc=0, identitywire=true, effTop=master=1, retaining original poles and existing E056 unity state rules. At exact m1 call original setPoleRatio and original output arithmetic, not an algebraically equivalent recomputation. Actual q2 isMix63, not fullwet. Independent zero-weight1 coefficient checks use epsilon budget because zeff=p+1*(z-p) need not round exactly to z.',
            unchanged='Raw analysis, bandGain and reduction getters, detector/envelope/curve laws, original float roots/cascade, master gain target and rounding remain unchanged; noFIFO/delay/staging/model fit.',
            candidate_count=1, fitted_parameters=0),
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=targets,
        selection='Exact W064 fixed default19+fast+all34 partialMixAuto panel; 51 deduplicated streams, unchanged order/data/windows.',
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='34target primaryABS/RR means >=1percent lower; peak nonincrease1e-8', strict='Every original RR AND peak<=1e-4 retained',
            material='RR/peak delta<=max(.001,.05baseline)+1e-10RR/1e-8peak', clipping='Per-case unexpectedclips never increase .989999; .99 retained',
            means='Panel and all completed nested primaryABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='6rates8/44.1/48/88.2/96/192k; 360 independent SOS zero-law rows plus144 cascade control rows/constant-frequency response with a priori128*DBLepsilon*(1+absH)*conditioning bound; firstfloat8*FLTepsilon*(1+absy), independentMix8*DBLepsilon*(n+1); exact only paired same arithmetic; finite/domain/reset/block1,37,128; event-sample independentMix/Bypass/coefficients including firstBypass; zero-count; neutralwire; input-relative onset/API0; every cached allMix100 stream includingBypass and12procedural fullwetautomation streams bitexact E056. No candidateaudio retained.',
        diagnostic='16 cached raw references: 8 fixed partialMix63 probes (4 Auto W060 +4 Manual W066) plus8 fullMix100 identity controls; use paired permanent input whose hash equals both capture input hashes, fixing known stale temporary path before execution; full/nine named stereo metrics, no fit/mask/alignment; cannot waive panel rejection.',
        conditional_extension='Full248 only if target and every panel gate pass; no ARM/native/long audits after rejection.',
        processing='Freshcore perstream; immutable common/scorer, original raw128 calls shortened only at original bounds, no reset/priming/fittedgain/time/phase/resampling/clippedsample omission; casewise discard.',
        current_main_scope='E056 research nominalCAPI only; root owns future current-mainQuickMatchbank/native387/source reconciliation. Never transplant wrapper.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, candidate_audio_files=0, subagents=0),
        builds=[dict(name=n, argv=a) for n, a in builds], pins={str(p):sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)

if __name__ == '__main__':
    main()
