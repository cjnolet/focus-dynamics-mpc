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

def dump(p, v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v, indent=2, allow_nan=False) + '\n')

def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(C / 'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    reports = [
        'parallel20d/09-gain-placement/REPORT.md',
        'parallel20c/10-exact-dc-normalization/REPORT.md',
        'parallel20c/13-wet-limiter-routing/REPORT.md',
        'workers100e/W022-wet-state-homotopy/REPORT.md',
        'workers100e/W038-autogain-scalar-mechanism/REPORT.md',
        'workers100e/W050-autogain-neutral-discriminator/REPORT.md',
        'workers100e/W053-autogain-postblend/REPORT.md',
        'workers100e/W054-autogain-dry-routing/REPORT.md',
        'workers100e/W055-autogain-fullwet-equal-target/REPORT.md',
        'workers100e/W059-output-quantization/REPORT.md',
        'workers100e/W060-mix-linearity/REPORT.md']
    query = ['rg', '--files', str(M), '-g', '*REPORT*.md', '-g', '*.patch', '-g', 'prepare*.py',
             '-g', '!**/source*/**', '-g', '!**/candidate*/**', '-g', '!**/build/**',
             '-g', '!**/docs/**', '-g', '!**/trials/**', '-g', '!**/sdk/**',
             '-g', '!**/*cache*/**', '-g', '!**/archive*/**']
    paths = [Path(p) for p in subprocess.check_output(query, text=True).splitlines()]
    paths = [p for p in paths if not p.is_relative_to(R)]
    terms = ['effmaster', 'effectivebandgain', 'filter-gain/mix', 'per-band amplitude']
    hits = []
    for p in paths:
        t = p.read_text(errors='replace').lower()
        matched = [term for term in terms if term in t]
        if matched:
            hits.append(dict(path=str(p), sha256=sha(p), terms=matched))
    dump(R / 'NOVELTY.json', dict(complete=True, searched_files=len(paths), terms=terms, hits=hits,
        reviewed_reports={str(M / p): sha(M / p) for p in reports},
        distinction='W060 motivates this later candidate but implements no model. Prior gain-placement models move fixed wet compression scalars/numerators and preserve parallel audio Mix; W022 mixes whole synthesis realizations; W053/W054 reposition master controls; none reviewed interpolates the 16 compression amplitudes by Mix then divides out an interpolated master before the existing shelf cascade. Scoped scan cannot prove global semantic uniqueness.'))
    out = R / 'candidate'
    (out / 'include/focus').mkdir(parents=True)
    (out / 'tools').mkdir()
    for p in sorted((SOURCE / 'include/focus').glob('*.hpp')):
        shutil.copyfile(p, out / 'include/focus' / p.name)
    shutil.copyfile(SOURCE / 'tools/core_stream.cpp', out / 'tools/core_stream.cpp')
    p = out / 'include/focus/dynamics.hpp'
    old = p.read_text()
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
    after = '''            // The original smoothers still update on the event sample.
            gain+=(gainTarget-gain)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            // Research: interpolate per-band amplitude, rather than dry audio.
            // Retain the exact original branch and arithmetic at full wet.
            const bool fullWet=blend==1.;
            const double effectiveMaster=fullWet?gain:1.-blend+blend*gain;
            auto effectiveBandGain=bandGain;
            if(!fullWet)for(std::size_t b=0;b<bands;++b)
                effectiveBandGain[b]=float((1.-blend+blend*gain*double(bandGain[b]))/effectiveMaster);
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
                std::clamp(effectiveMaster*wet[c],-.99,.99);'''
    assert old.count(before) == 1
    new = old.replace(before, after)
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
    fast = read(C / 'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    targets = [c['name'] for c in baseline['cases'] if any(
        0. < float(p.get('mix', 100.)) < 100. and p.get('auto_gain', 'Auto ') == 'Auto '
        and float(p.get('threshold', 0.)) < 0. and not p.get('bypass', False)
        for p in c['process_controls'])]
    panel = list(dict.fromkeys(baseline['default_panel'] + fast + targets))
    by = {c['name']: c for c in baseline['cases']}
    assert len(targets) > 0 and set(targets) <= set(panel) <= set(by)
    pins = [R / p for p in ['prepare.py', 'run.py', 'minimal.cpp', 'minimal', 'libcandidate.dylib', 'candidate.patch', 'NOVELTY.json']]
    pins += [C / p for p in ['BASELINE.json', 'SCORER.py', 'common.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
                            'W003-fast-dynamics/PLAN-FREEZE.json', 'W060-mix-linearity/PLAN-FREEZE.json',
                            'W060-mix-linearity/RESULT.json', 'W060-mix-linearity/METADATA-PREFLIGHT.json']]
    pins += [M / p for p in reports]
    pins += list((out / 'include/focus').glob('*.hpp')) + [out / 'tools/core_stream.cpp']
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            p = Path(by[name][key]); assert sha(p) == by[name][key+'_sha256']; pins.append(p)
    pre = read(C / 'W060-mix-linearity/METADATA-PREFLIGHT.json')
    # The diagnostic paths and controls are frozen by the W060 metadata artifact.
    pins += [C / 'W060-mix-linearity/experiment.py', C / 'libcurrent-main.dylib',
             Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in ['prepare.py', 'run.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(boolean=True, number=0., nullable=None), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W064', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), scientific_outputs_before_freeze=False,
        baseline_commit=baseline['main_commit'], hypothesis='Mix interpolates the per-band linear attenuation profile before audio synthesis, instead of summing dry audio with a shared wet waveform.',
        equations=dict(states='Original gain and blend reset/targets/20ms recurrences, Bypass10ms. Both updates move before synthesis with same event-sample value, no extra state/FIFO.',
            partial='m=1-b+b*g; e[j]=float((1-b+b*g*double(rawBandGain[j]))/m); ratio=originalSixthRoot(e[j+1]/e[j]) with original float division; original shelves; wet*=e[15]; output=clamp(m*wet,-.99,.99).',
            full_wet='If and only if actual double blend==1, e is exact original float bandGain, m is g, and output uses EXACT original input+b*(g*wet-input) arithmetic. Original shelf order/root and raw gains/meters unchanged.',
            edges='Sanitized Mix and positive gain imply b in[0,1] and m>0. No fallback epsilon/clamp or alternate variant. At exact b0 e=1,m=1; current E056 unity behavior applies. First requested Bypass retains original initial b0.',
            interpretation='Amplitude interpolation differs from interpolation in dB, detector Mix, master relocation, wet-state homotopy and prior gain-placement models. Static transfer telescope is approximate because original SixthRoot is approximate.',
            fitted_parameters=0, candidate_count=1),
        out=str(R / 'science'), library=str(R / 'libcandidate.dylib'), panel=panel, target_cases=targets,
        selection='Default19 then 3 fast analogues then inventory-order cases with any nonbypassed 0<Mix<100, Auto Gain and Threshold<0; deduplicate. Controls/names only, no output inspection.',
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        gates=dict(target='Target primary ABS and RR means >=1percent lower, peak nonincrease1e-8', strict='Retain every original RR AND peak<=1e-4 record',
            material='RR/peak delta<=max(.001,.05*baseline)+1e-10RR/1e-8peak', clipping='Per-case unexpected clips never increase at .989999; .99 retained',
            means='All initial-panel and every completed nested primary ABS/RR/peak means nonincreasing1e-10/1e-10/1e-8'),
        engineering='Six rates8/44.1/48/88.2/96/192k. One-sample independent effective-gain/master and complex fixed-frequency coefficient checks over4Mix*3Output*2Knee. Finite/control-domain/reset, block1/37/128, zero-count no-state, input-relative onset17/API0. Fullwet synthetic6rate control-automation streams bitexact baseline and every fixed-panel all-Mix100/noBypass cached stream bitexact incl q2. No audio saved.',
        diagnostic='After minimal engineering and main panel, compare all8 W060 raw cached references (4knees/rates eachMix63/100) as original full/named stereo metrics with baseline/candidate, actual exposed controls, raw128, nofit. Diagnostic cannot waive mainpanel gates; no target tuned to it.',
        conditional_extension='Full248 only after declared target AND all initialpanel gates pass. Stop/reject otherwise; no retune, ARM/native/UI or extended audit after rejection.',
        processing='Fresh core perstream; original raw128/bounds/windows and immutable common/scorer; casewise buffers discarded; no gain/time/phase fit/alignment/resampling/priming/reset/clipping exclusion.',
        current_main_scope='E056 research source only. Current-main QuickMatch bank requires separate compatibility. Never transplant this old wrapper or claim promotion.',
        permissions=dict(reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, audio_files_created=0, subagents=0),
        builds=[dict(name=n,argv=a) for n,a in builds], pins={str(p):sha(p) for p in pins}))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)

if __name__ == '__main__':
    main()
