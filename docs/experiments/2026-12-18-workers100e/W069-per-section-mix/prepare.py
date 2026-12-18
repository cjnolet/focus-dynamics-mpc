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
    before = """            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.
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
            for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);"""
    after = """            // Research: local parallel Mix at each original-pole SOS section.
            gain+=(gainTarget-gain)*controlSmoothing;
            mixBlend+=(mixTarget-mixBlend)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            const bool fullWet=mixBlend==1.;
            const double master=fullWet?gain:(1.-mixBlend)+mixBlend*gain;
            const double weight=fullWet?1.:mixBlend*gain/master;
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float ratio=sixthRoot(bandGain[r]/bandGain[edge]);
                shelves[edge].setPoleRatio(ratio);
                if(fullWet) {
                    wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
                } else {
                    wet[0]=shelves[edge].processMixed(wet[0],0,weight);
                    wet[1]=shelves[edge].processMixed(wet[1],1,weight);
                }
            }
            double output[2];
            if(fullWet) {
                wet[0]*=bandGain.back();wet[1]*=bandGain.back();
                for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);
            } else {
                const double top=(1.-weight)+weight*double(bandGain.back());
                for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(master*top*wet[c]-input[c]),-.99,.99);
            }"""
    assert new.count(before) == 1
    new = new.replace(before, after)
    assert new != old
    p.write_text(new)
    patch = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
    p = out / 'include/focus/live_shelf.hpp'
    old = p.read_text()
    needle = 'private:\n    std::array<ShelfSection,3> sections{};'
    replacement = """    double processMixed(double x,std::size_t channel,double weight) noexcept {
        for(auto& section:sections) {
            const double filtered=section.process(x,channel);
            x=weight==1.?filtered:x+weight*(filtered-x);
        }
        return x;
    }
private:
    std::array<ShelfSection,3> sections{};"""
    assert old.count(needle)==1
    new=old.replace(needle,replacement)
    p.write_text(new)
    patch += ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile='a/include/focus/live_shelf.hpp', tofile='b/include/focus/live_shelf.hpp'))
    (R / 'candidate.patch').write_text(patch)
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
    diagnostics=[]
    auto=read(C/'W060-mix-linearity/METADATA-PREFLIGHT.json')
    manual=read(C/'W066-manual-mix-linearity/METADATA-PREFLIGHT.json')
    acquisition=read(C/'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json')
    for mode,meta in [('Auto',auto),('Manual',manual)]:
        for pair in meta['pairs']:
            for mix in [63,100]:
                c=pair[f'mix{mix}_case']
                inp=Path(pair['mix63_case']['input_f32'])
                assert sha(inp)==pair['input_raw_sha256']
                if mode=='Auto' or mix==63:
                    ref=Path(pair[f'reference{mix}']);refhash=pair[f'reference{mix}_sha256']
                else:
                    record=next(q for q in acquisition['cases'] if q['name']==c['name'])
                    ref=Path(record['reference_raw']);refhash=record['reference_raw_sha256']
                assert sha(ref)==refhash
                diagnostics.append(dict(mode=mode,mix=mix,case=c,input=str(inp),input_sha256=sha(inp),reference=str(ref),reference_sha256=refhash))
    dump(R/'DIAGNOSTIC-INVENTORY.json',dict(complete=True,streams=diagnostics))
    pins = [R / p for p in ['prepare.py','run.py','finalize.py','minimal.cpp','minimal','libcandidate.dylib','candidate.patch','DIAGNOSTIC-INVENTORY.json']]
    pins += [C/p for p in ['BASELINE.json','SCORER.py','common.py','CHARTER.md','DISPATCH-NOTES.md',
        'W064-filter-gain-mix/PLAN-FREEZE.json','W064-filter-gain-mix/REPORT-v2.md','W067-mix-bypass-separation/REPORT.md',
        'W060-mix-linearity/METADATA-PREFLIGHT.json','W060-mix-linearity/REPORT.md',
        'W066-manual-mix-linearity/METADATA-PREFLIGHT.json','W066-manual-mix-linearity/REPORT.md',
        'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json']]
    pins += list((out/'include/focus').glob('*.hpp'))+[out/'tools/core_stream.cpp']
    pins += [Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input','reference','baseline_output']:
            p=Path(by[name][key]);assert sha(p)==by[name][key+'_sha256'];pins.append(p)
    for d in diagnostics:pins.extend([Path(d['input']),Path(d['reference'])])
    for name in ['prepare.py', 'run.py', 'finalize.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W069', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        baseline_commit=baseline['main_commit'], hypothesis='Stage-local parallel Mix changes zeros/phase while retaining original raw poles; a distinct alternative to per-band gain morph or shared-wet parallel Mix.',
        distinction='W064/W067 move band amplitudes into poles and fail broader panels. W060/W066 reject shared whole-wet interpolation in Auto and Manual. This one candidate leaves detector gains and ALL original shelf poles unchanged and instead mixes each of45SOS outputs with its own stage input.',
        equations=dict(reset='g=m=q=1; first nonempty Bypass call sets q=0 only; zero-count inert.',
            recurrence='g original target/k20; m+=(clampedMix*.01-m)*k20 independent Bypass; qTarget=Bypass?0:1; q+=(qTarget-q)*(Bypass?k10:k20); event sample updates.',
            master='master=(1-m)+m*g; w=m*g/master; positive g means master>0 and w in[0,1].',
            synthesis='Raw float adjacent-band ratios, original approximate sixth-root, original raw poles. For EVERY SOS H_i: h=H_i(stageInput), stageInput=stageInput+w*(h-stageInput), w==1 uses h directly. Filters always advance, including m==0.',
            output='top=(1-w)+w*double(rawBand.back); internal=master*top*mixedCascade; output=clamp(input+q*(internal-input),-.99,.99).',
            full_wet='At exact m==1 original raw cascade, wet*=rawBand.back and input+q*(g*wet-input) arithmetic are exact; all actualMix100/Bypass streams must be uint32-identical E056. Canonicalq2 actuallyMix63.',
            edges='No epsilon, weight clamp, fallback, retune, FIFO, delay, reset, coefficient fitting. At exact m0 master1/w0/top1 and stageoutput=input while every original filter advances causally.',
            numerical='Independent static complex proof allows derived floating-point forward-error budget, not unjustified binary64 exact equality; same-program fullwet identity remains exact.',
            candidate_count=1,fitted_parameters=0),
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=targets,
        selection='Exact W064 fixed default19+fast+all34 partialMixAuto panel; 51 deduplicated streams, unchanged order/data/windows.',
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='34target primaryABS/RR means >=1percent lower; peak nonincrease1e-8', strict='Every original RR AND peak<=1e-4 retained',
            material='RR/peak delta<=max(.001,.05baseline)+1e-10RR/1e-8peak', clipping='Per-case unexpectedclips never increase .989999; .99 retained',
            means='Panel and all completed nested primaryABS/RR/peak nonincrease1e-10/1e-10/1e-8'),
        engineering='Six rates8/44.1/48/88.2/96/192k; static complex transfer versus independent full-numerator mixed SOS with roundoff allowance; exact raw-pole/domain/m0state/fullwet identity; finite/reset/block/zero-count/Bypass-independence/onsetAPI0; no saved audio.',
        diagnostic='16 cached Auto/Manual streams atMix63/100, bothknees48/96k; all full/nine named stereo windows, fixed permanent paired input, no fit/mask/alignment; diagnostic cannot waive primary failures.',
        conditional_extension='Full248 only if target and every panel gate pass; no ARM/native/long audits after rejection.',
        processing='Freshcore perstream; immutable common/scorer, original raw128 calls shortened only at original bounds, no reset/priming/fittedgain/time/phase/resampling/clippedsample omission; casewise discard.',
        current_main_scope='E056 research nominalCAPI only; root owns future current-mainQuickMatchbank/native387/source reconciliation. Never transplant wrapper.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, candidate_audio_files=0, subagents=0),
        builds=[dict(name=n, argv=a) for n, a in builds], pins={str(p):sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)

if __name__ == '__main__':
    main()
