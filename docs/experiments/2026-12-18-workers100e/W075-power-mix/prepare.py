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
            // All control recurrences update on the current event sample.
            gain+=(gainTarget-gain)*controlSmoothing;
            mixBlend+=(mixTarget-mixBlend)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            const bool fullWet=mixBlend==1.;
            const double effectiveMaster=fullWet?gain:1.-mixBlend+mixBlend*gain;
            auto effectiveBandGain=bandGain;
            if(!fullWet)for(std::size_t b=0;b<bands;++b)
                {
                    const double weight=mixBlend*gain/effectiveMaster;
                    const double raw=double(bandGain[b]);
                    effectiveBandGain[b]=float(std::sqrt((1.-weight)+weight*raw*raw));
                }
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float ratio=sixthRoot(effectiveBandGain[r]/effectiveBandGain[edge]);
                shelves[edge].setPoleRatio(ratio);
                wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
            }
            wet[0]*=effectiveBandGain.back();wet[1]*=effectiveBandGain.back();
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
    pins = [R / p for p in ['prepare.py', 'run.py', 'finalize.py', 'minimal.cpp', 'minimal', 'libcandidate.dylib', 'candidate.patch']]
    pins += [C / p for p in ['BASELINE.json', 'SCORER.py', 'common.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
        'W064-filter-gain-mix/PLAN-FREEZE.json', 'W064-filter-gain-mix/REPORT-v2.md', 'W064-filter-gain-mix/RESULT-v2.json',
        'W064-filter-gain-mix/candidate.patch', 'W060-mix-linearity/PLAN-FREEZE.json',
        'W060-mix-linearity/REPORT.md', 'W060-mix-linearity/RESULT.json', 'W060-mix-linearity/METADATA-PREFLIGHT.json', 'W065-weighted-log-mix/REPORT.md', 'W067-mix-bypass-separation/REPORT.md', 'W066-manual-mix-linearity/REPORT.md', 'W066-manual-mix-linearity/METADATA-PREFLIGHT.json', 'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json']]
    pins += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    pins += [Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            p = Path(by[name][key]); assert sha(p) == by[name][key+'_sha256']; pins.append(p)
    diagnostic_cases = read(R / 'DIAGNOSTIC-CASES.json')['cases']
    assert len(diagnostic_cases)==16
    for c in diagnostic_cases:
        for key in ['input_raw','reference_raw']:
            q=Path(c[key]); assert sha(q)==c[key+'_sha256']; pins.append(q)
    pins += [R / 'NOVELTY.json', R / 'DIAGNOSTIC-CASES.json']
    for name in ['prepare.py', 'run.py', 'finalize.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W075', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        baseline_commit=baseline['main_commit'], hypothesis='Power attenuation interpolation retains a larger effective band magnitude than arithmetic amplitude interpolation and may improve partial-Mix compression depth.',
        distinction='One globally fixed power-mean interpolation of attenuation, not detector RMS. Distinct from W064/W067 amplitude, W065 geometric and W074 harmonic; topology fixed to W067 separation. No other DSP change, parameters, sweeps or fallback.',
        equations=dict(reset='g=m=q=1. First nonempty call with Bypass sets q=0 only. Zero-count call remains inert.',
            targets='g original E056 master target; mTarget=clampedFiniteMix*.01 independent of Bypass; qTarget=Bypass?0:1.',
            recurrence='g+=(gTarget-g)*k20; m+=(mTarget-m)*k20; q+=(qTarget-q)*(Bypass?k10:k20), event-sample updates; k20=1-exp(-1/(sr*.020)), k10=1-exp(-1/(sr*.010)).',
            partial='master=(1-m)+m*g; w=m*g/master; e[j]=float(sqrt((1-w)+w*double(rawBandGain[j])*double(rawBandGain[j]))); original float adjacent division, approximate sixth-root and E056 shelf cascade; top attenuation e[15]; internalOutput=master*wet. output=clamp(input+q*(internalOutput-input),-.99,.99).',
            full_wet='At exact m==1 use original raw float bandGain and EXACT E056 input+q*(g*originalWet-input) arithmetic. All unchanged-Mix100 streams including Bypass must be uint32-bitexact to E056.',
            edges='m continues during Bypass. q has no detector/filter/coefficient dependency. Finite clamped m in[0,1], positive original g give master>0; no epsilon/clamp/fallback. At exact m0 e=1/master1. Actual canonicalq2 isMix63, not a fullwet identity stream.',
            unchanged='Raw analysis, bandGain and reduction getters, detector/envelope/curve laws, original float roots/cascade, master gain target and rounding remain unchanged; noFIFO/delay/staging/model fit.',
            candidate_count=1, fitted_parameters=0, numerical_oracle_budget='Hypot identity power oracle64epsilon*(1+abs oracle), covering fewer than16 binary64 operations/libm roundings in stable nonnegative equations; float cast2floatEpsilon*(1+oracle). Independent recurrence8epsilon(n+1) from two bounded nonexpansive rounded updates. Static rational response uses prospective per-section512eps*(1+sumAbsNormalizedCoefficients), bounding fewer than64 real operations times8 for two rounded expressions, propagated through denominator margin |D|-delta and45section products. No exact ideal telescope. First storedfloat2floatEps*(1+absY); same-arithmetic partition/fullwet identities stay exact.'),
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=targets,
        selection='Exact W064 fixed default19+fast+all34 partialMixAuto panel; 51 deduplicated streams, unchanged order/data/windows.',
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='34target primaryABS/RR means >=1percent lower; peak nonincrease1e-8', strict='Every original RR AND peak<=1e-4 retained',
            material='RR/peak delta<=max(.001,.05baseline)+1e-10RR/1e-8peak', clipping='Per-case unexpectedclips never increase .989999; .99 retained',
            means='Panel and all completed nested primaryABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='Sixrates8/44.1/48/88.2/96/192k; independent hypot scalar power-mean oracle including m0/m1, positive finite domain and RMS>=arithmetic mean; static full-numerator-vs-residual complex response at fixed nonzero frequencies; same-arithmetic firstfloat reconstruction; independent recurrence bound8eps(n+1), direct pairedBypassstates bitexact; reset/block1,37,128/zero-count/neutralwire/onsetAPI0; cached+12procedural fullwetBypass identity.',
        diagnostic='16 cached raw references: 8 fixed partialMix63 Manual/Auto probes plus8 paired fullMix100 identity controls across Hard/Soft and48/96k; permanent identical paired inputs; full plus all9named windows stereo, no fit/mask/alignment; cannot waive panel rejection.',
        conditional_extension='Full248 only if target and every panel gate pass; no ARM/native/long audits after rejection.',
        processing='Freshcore perstream; immutable common/scorer, original raw128 calls shortened only at original bounds, no reset/priming/fittedgain/time/phase/resampling/clippedsample omission; casewise discard.',
        current_main_scope='E056 research nominalCAPI only; root owns future current-mainQuickMatchbank/native387/source reconciliation. Never transplant wrapper.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, candidate_audio_files=0, subagents=0),
        builds=[dict(name=n, argv=a) for n, a in builds], pins={str(p):sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)

if __name__ == '__main__':
    main()
