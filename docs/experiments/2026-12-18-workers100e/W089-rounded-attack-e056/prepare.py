from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import difflib
import shutil
import subprocess

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
from common import SOURCE, dump, read, sha

COMPILER = ['clang++', '-std=c++17', '-stdlib=libc++', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1']

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    for path,digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    assert sha(baseline['library']) == baseline['library_sha256']
    for name in ['prepare.py','run.py','seal.py']:
        ast.parse((R/name).read_text())
    old = '''        const float at=value-1.f;const auto index=std::size_t(at);const auto next=std::min(std::size_t(399),index+1);const float t=at-float(index);
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][index]+t*(attackTable[b][next]-attackTable[b][index]);
            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);
        }
'''
    new = '''        const double normalized=double(float(std::log(double(value))/std::log(400.)));
        const double physical=std::exp(normalized*std::log(400.));
        const auto attackIndex=std::size_t(std::clamp(std::floor(physical+.5),1.,400.))-1;
        const float at=value-1.f;const auto index=std::size_t(at);const auto next=std::min(std::size_t(399),index+1);const float t=at-float(index);
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][attackIndex];
            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);
        }
'''
    original = (SOURCE/'include/focus/dynamics.hpp').read_text()
    assert original.count(old) == 1
    changed = original.replace(old,new)
    patch = ''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),
                    fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp'))
    (R/'candidate.patch').write_text(patch)
    shutil.copy2(SOURCE/'tools/core_stream.cpp',R/'core_stream.cpp')
    (R/'core_host.cpp').write_text('#include <focus/dynamics.hpp>\n#pragma GCC visibility push(default)\n#include "core_stream.cpp"\n#pragma GCC visibility pop\n')
    builds = {}
    for arm in ['baseline','candidate']:
        folder = R/arm
        shutil.copytree(SOURCE/'include',folder/'include')
        if arm == 'candidate':
            (folder/'include/focus/dynamics.hpp').write_text(changed)
        command = COMPILER+['-O3','-fvisibility=hidden','-fvisibility-inlines-hidden','-dynamiclib',
                           '-I'+str(folder/'include'),str(R/'core_host.cpp'),'-o',str(folder/'libcore.dylib')]
        result = subprocess.run(command,text=True,capture_output=True,timeout=120)
        (folder/'compile.stdout').write_text(result.stdout)
        (folder/'compile.stderr').write_text(result.stderr)
        assert result.returncode == 0, result.stderr
        nm = subprocess.check_output(['nm','-gU',str(folder/'libcore.dylib')],text=True)
        (folder/'nm.txt').write_text(nm)
        expected = {'_focus_core_new','_focus_core_free','_focus_core_latency','_focus_core_reset','_focus_core_process'}
        assert {line.split()[-1] for line in nm.splitlines() if line.strip()} == expected, nm
        source_pins = {str(p):sha(p) for p in sorted((folder/'include').rglob('*')) if p.is_file()}
        differences = [str(p.relative_to(folder)) for p in sorted((folder/'include').rglob('*'))
                       if p.is_file() and sha(p)!=sha(SOURCE/p.relative_to(folder))]
        assert differences == ([] if arm=='baseline' else ['include/focus/dynamics.hpp'])
        builds[arm] = dict(library=str(folder/'libcore.dylib'),command=command,
                           library_sha256=sha(folder/'libcore.dylib'),source_pins=source_pins,
                           source_differences=differences,hidden_cpp_exact_five_cabi=True)
    command = COMPILER+['-O3','-I'+str(R/'candidate/include'),str(R/'minimal.cpp'),'-o',str(R/'minimal')]
    process = subprocess.run(command,text=True,capture_output=True,timeout=120)
    (R/'minimal-compile.stdout').write_text(process.stdout)
    (R/'minimal-compile.stderr').write_text(process.stderr)
    assert process.returncode == 0, process.stderr
    builds['minimal'] = dict(command=command,executable=str(R/'minimal'),sha256=sha(R/'minimal'))
    dump(R/'BUILD.json',dict(complete=True,builds=builds,scientific_outputs_started=False))
    primary = [c['name'] for c in baseline['cases'] if c['name'].startswith('speed-dev-')]
    assert len(primary) == 26
    panel = primary+[name for name in baseline['default_panel'] if name not in primary]
    assert len(panel) == len(set(panel)) == 44
    reviewed = [ROOT/'CHARTER.md',ROOT/'DISPATCH-NOTES.md',ROOT/'W088-speed-precision-discriminator/REPORT.md',
                ROOT/'W088-speed-precision-discriminator/RESULT.json',
                ROOT.parent/'parallel10/06-speed-quantization/prepare.py',
                ROOT.parent/'parallel10/06-speed-quantization/REPORT.md',
                ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md',ROOT.parent/'parallel20d/CHARTER.md']
    pins = {str(p):sha(p) for p in reviewed+[ROOT/'BASELINE.json',ROOT/'common.py',ROOT/'SCORER.py',
            R/'prepare.py',R/'run.py',R/'seal.py',R/'minimal.cpp',R/'minimal',R/'candidate.patch',
            R/'core_host.cpp',R/'core_stream.cpp',R/'BUILD.json',
            Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]}
    pins.update(baseline['source_pins'])
    for arm in ['baseline','candidate']:
        pins.update(builds[arm]['source_pins'])
        pins[builds[arm]['library']] = builds[arm]['library_sha256']
    dump(R/'PLAN-FREEZE.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         worker='W089',hypothesis='Nearest public-normalized millisecond ATTACK coefficient selection interacts favorably with accepted E056 state stability. Release remains exact existing linear coefficient interpolation.',
         novelty='Old parallel10 nearest_public_normalized changed BOTH attack/release on pre-E056 shelf state and produced three 101302-sample bursts. W088 identifies 1ms Live plateaus only on1..4ms; release floor10 does not identify release rounding above5. This is one attack-only global law with E056, not a repeated old shelf/header or a fresh law acceptance.',
         equations=dict(normalized='n=double(float(log(double(float CAPI physical value))/log(400.)))',
                        public_physical='s=exp(n*log(400.))',attack_index='size_t(clamp(floor(s+.5),1.,400.))-1',
                        attack='attackCoeff[b]=attackTable[b][attack_index]',
                        release='UNCHANGED: original value-1 binary32 index/fraction and linear releaseTable interpolation',
                        state='UNCHANGED: if(value==desiredSpeed)return;desiredSpeed=value; physical float cache, p.speed and public readback untouched'),
         precision='Physical CAPI argument binary32; log/exp binary64 libm; public normalized storage explicitly binary32 then promoted; no fitted tie offset. Exact physical1.5/2.5/3.5 reconstruct below half on this platform. No universal vendor tie-law or behavior above tested low range is assumed.',
         source_epoch=baseline['main_commit'],current_main_integration_requirement='Root newer main a8805315 QuickMatch repair MUST remain intact; supply minimal speed patch only, never transplant this old epoch header.',
         library=builds['candidate']['library'],baseline_library=builds['baseline']['library'],out=str(R/'run'),
         primary26=primary,panel=panel,target_cases=primary,
         target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,mean_peak_nonincrease=True),
         gates=dict(strict='Retain every RR<=1e-4 AND peak<=1e-4 record',material='Per-record RR/peak increase<=max(.001,.05baseline)+1e-10RR/1e-8peak',
                    clipping='No per-case count increase absY>=.989999 with absRef<.9; retain legacy .99',
                    means='Panel and every completed nested group ABS/RR/peak nonincrease within1e-10/1e-10/1e-8',
                    full248='Only after fixed44 panel passes ALL regression gates AND primary26 >=1% meanABS AND >=1%meanRR with nonincreasing meanpeak'),
         baseline_identity='Before candidate scoring reproduce all26 using locally compiled exactE0568headers; require uint32 array equality and every scalar record equal accepted cachedbaseline.',
         engineering='Exact integer coefficients all1..400 at6rates; fractional half-adjacent indices, release interpolation, finite/domain/cache/reset/block/API0/onset checks, invalid CAPI Speed sanitation. Engineering veto => no scientific candidate renders.',
         nominal_vs_actual='Baseline canonical physical requests exactly as frozen. Cached publicnormalized/readback evidence is source provenance, NOT silently substituted process_controls. Seen24 holdouts use exact BASELINE process_controls. Separate scopes retained.',
         execution='Fresh core perstream, raw128 shortened only at original controlbounds; no fitted gain/time/phase/alignment/reset/priming/resampling. Candidate audio discarded percase. <=2jobs and4GiBfree guard. No Waves/Git/device/subagents.',
         pins=pins))
    print('PLAN_FROZEN',sha(R/'PLAN-FREEZE.json'),'panel',len(panel),'primary',len(primary),flush=True)

if __name__ == '__main__':
    main()
