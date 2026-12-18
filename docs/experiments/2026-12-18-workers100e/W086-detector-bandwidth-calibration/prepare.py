from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import concurrent.futures
import datetime
import difflib
import json
import re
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
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    assert sha(baseline['library']) == baseline['library_sha256']
    reviewed = [ROOT/'W003-fast-dynamics/REPORT.md',
                ROOT/'W045-detector-envelope-ripple-filter/REPORT.md',
                ROOT/'W061-envelope-branch-crossing/REPORT.md']
    reviewed += [ROOT.parent/p for p in ['parallel20b/08-analysis-bw12/REPORT.md',
                  'parallel20b/09-analysis-bw4/REPORT.md', 'parallel20b/10-analysis-octave/REPORT.md',
                  'parallel20d/13-profile-geometry/REPORT.md', 'parallel20d/HARNESS-PREFLIGHT.md',
                  'parallel20d/CHARTER.md']]
    scanned = []
    hits = []
    for parent in [ROOT, ROOT.parent/'parallel20b', ROOT.parent/'parallel20d']:
        for path in sorted(parent.glob('*/REPORT.md')):
            text = path.read_text()
            scanned.append(dict(path=str(path), sha256=sha(path)))
            lines = [dict(line=i+1, text=line) for i, line in enumerate(text.splitlines())
                     if re.search(r'band.?width|lo\s*/\s*f|edge.?scal|detector.*β', line, re.I)]
            if lines:
                hits.append(dict(path=str(path), lines=lines))
    novelty = dict(complete=True, scoped_report_scan=scanned,
         matches=hits, exact_same_current_E056_class_found=False,
         assessment='No reviewed report tests a single global exponent scaling ORIGINAL log-frequency detector edges around unchanged centers, including endpoints. BW4/BW12 change filter order; octave substitutes a fixed interior width; profile geometry changes the Priority/Tilt law; W045/W061 change envelope processing. This is a scoped semantic review, not a proof over every possible historical source.')
    if not (R/'NOVELTY-INVENTORY.json').exists():
        dump(R/'NOVELTY-INVENTORY.json', novelty)
    original = (SOURCE/'include/focus/dynamics.hpp').read_text()
    old = '            analysis[b].prepare(b?crossovers[b-1]:0.,b+1<bands?crossovers[b]:double(sr)*.5,sr,b==0,b+1==bands);'
    assert original.count(old) == 1
    grid = [(72+i)/80. for i in range(17)]
    assert len(grid) == len(set(grid)) == 17 and grid[8] == 1.
    host = R/'core_host.cpp'
    host.write_text('#include <focus/dynamics.hpp>\n#pragma GCC visibility push(default)\n#include "'+str(SOURCE/'tools/core_stream.cpp')+'"\n#pragma GCC visibility pop\n')
    specs = []
    for index, beta in enumerate(grid):
        path = R/'trials'/('b%02d'%index)
        shutil.copytree(SOURCE/'include', path/'include', dirs_exist_ok=True)
        header = path/'include/focus/dynamics.hpp'
        new = old if beta == 1. else ('            constexpr double detectorBandwidthBeta = '+format(beta, '.17g')+';\n'
              '            const double detectorCenter = double(frequency[b]);\n'
              '            const double detectorLower = b ? detectorCenter*std::pow(crossovers[b-1]/detectorCenter,detectorBandwidthBeta) : 0.;\n'
              '            const double detectorUpper = b+1<bands ? detectorCenter*std::pow(crossovers[b]/detectorCenter,detectorBandwidthBeta) : double(sr)*.5;\n'
              '            analysis[b].prepare(detectorLower,detectorUpper,sr,b==0,b+1==bands);')
        source = original.replace(old, new)
        header.write_text(source)
        patch = ''.join(difflib.unified_diff(original.splitlines(True), source.splitlines(True),
                        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
        (path/'candidate.patch').write_text(patch)
        specs.append(dict(grid_index=index, beta=beta, beta_hex=beta.hex(), path=str(path),
                          library=str(path/'libcandidate.dylib'), header=str(header)))

    def build(spec):
        path = Path(spec['path'])
        commands = [COMPILER+['-O3', '-fvisibility=hidden', '-fvisibility-inlines-hidden',
                             '-dynamiclib', '-I'+str(path/'include'), str(host), '-o', spec['library']],
                    COMPILER+['-O3', '-I'+str(path/'include'), str(R/'minimal.cpp'), '-o', str(path/'minimal')]]
        for index, command in enumerate(commands):
            process = subprocess.run(command, text=True, capture_output=True, timeout=120)
            (path/('attempt2-compile%d.stdout'%index)).write_text(process.stdout)
            (path/('attempt2-compile%d.stderr'%index)).write_text(process.stderr)
            assert process.returncode == 0, process.stderr
        nm = subprocess.check_output(['nm', '-gU', spec['library']], text=True)
        (path/'nm.txt').write_text(nm)
        exported = [line.split()[-1] for line in nm.splitlines() if line.strip()]
        expected = ['_focus_core_new', '_focus_core_free', '_focus_core_reset',
                    '_focus_core_process', '_focus_core_latency']
        assert set(exported) == set(expected), exported
        return spec | dict(library_sha256=sha(spec['library']), commands=commands,
                           only_five_CABI_symbols=True, exported_symbols=exported)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        built = list(pool.map(build, specs))
    dump(R/'BUILD.json', dict(complete=True, max_compiler_jobs=2, libraries=built,
         compiler_version=subprocess.check_output(['clang++', '--version'], text=True),
         independent_libraries_CXX_symbols_hidden=True))
    by = {c['name']: c for c in baseline['cases']}
    fast3 = read(ROOT/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    training = list(dict.fromkeys(baseline['default_panel']+fast3))
    reserved = [c['name'] for c in baseline['cases'] if c['name'] not in training]
    assert len(training) == 21 and len(reserved) == 227 and len(fast3) == 3
    intersections = {k:[n for n in names if n in training]
                     for k,names in baseline['groups'].items()}
    intersections = {k:v for k,v in intersections.items() if v}
    for name in ['prepare.py','run.py','independent.py','audit.py','seal.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(float_value=.9, bool_value=True, null_value=None), allow_nan=False)
    files = [p for p in R.rglob('*') if p.is_file()]
    files += reviewed + [ROOT/n for n in ['BASELINE.json','common.py','SCORER.py','CHARTER.md']]
    files += [Path(baseline['library']), Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    pins = {str(p):sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for n in training:
        for key in ['input','reference','baseline_output']:
            c = by[n]
            assert sha(c[key]) == c[key+'_sha256'], (n,key)
            pins[c[key]] = c[key+'_sha256']
    dump(R/'PREFLIGHT-NOTE.json', dict(complete=True, scientific_outputs_so_far=0,
         notes=['Initial metadata inspection requested nonexistent analysis.hpp; corrected to actual live_analysis.hpp before source work.',
                'System Python has no NumPy; all scientific execution uses the existing project .venv Python. No science was attempted in system Python.',
                'An initial unscoped path listing was too broad; substantive novelty review uses only listed top-level lane reports and hashes.']))
    pins[str(R/'PREFLIGHT-NOTE.json')] = sha(R/'PREFLIGHT-NOTE.json')
    plan = dict(complete=True, worker='W086', experiment_count=1,
                created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                baseline_commit=baseline['main_commit'],
                hypothesis='One global physical detector log-bandwidth calibration may reduce fast/deep transition error while preserving every unchanged regression gate.',
                model=dict(parameter='beta', grid=grid, exact_baseline=1.,
                    equations="lo'=f*(lo/f)^beta for b>0; hi'=f*(hi/f)^beta for b<15; unused first lower=0 and last upper=sr/2. Beta1 executes EXACT original analysis.prepare expression with no pow1 path.",
                    unchanged='16 stored centers, crossovers, analysis order/unit-peak normalization/safety/Nyquist behavior, timeFactors, coefficient tables, envelope/gain/curve/Threshold controls, audio shelves, routing, master/Mix/limiter, state, wrapper, and API0.',
                    no_per_band_or_case_weights=True, no_audio_or_control_FIFO=True),
                evaluation_order=[8]+[i for i in range(17) if i != 8], trials=built,
                training_cases=training, target_cases=fast3, reserved_cases=reserved,
                root_group_training_intersections=intersections,
                selection='After all17 fixed trials: among finite nonbaseline beta with engineering pass, >=1% target ABS AND RR reduction, target peak nonincrease, zero strict losses/material/clipping increases, nonincreasing panel AND EVERY nonempty root-group-training-intersection mean, choose smallest target full ABS; exact ties earliest evaluation. No feasible -> reject with no fallback. Freeze selected exact source/library/patch BEFORE any remaining227 full248 outputs. Never retune on reserved results.',
                primary_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01,peak_nonincrease_tolerance=1e-8),
                gates=dict(strict='Retain ALL baseline records with RR<=1e-4 AND peak<=1e-4.',
                    material='Per record RR increase <=max(.001,.05*baselineRR)+1e-10; peak increase<=max(.001,.05*baselinePeak)+1e-8.',
                    clips='Per-case COUNT absY>=.989999 with absRef<.9 must not increase; legacy .99 also retained and gated.',
                    means='Equal-case primary full ABS/RR<=baseline+1e-10, peak<=baseline+1e-8; all training/root intersections and conditional full248 nested groups.',
                    preserve='All original windows/aliases, zero/undefined/floored flags, control bounds, clipped samples. No fitted alignment, gain/time/phase, resampling, resets or priming.'),
                engineering=dict(before_science='All17: finite/reset/block/onset/API0 at8/44.1/48/88.2/96/192k; independent original-edge/safety classification, complex polynomial Butterworth transfer vs actual TPT state matrices at fixed and edges/peak frequencies; every enabled section radius<1; unit peak and edges.',
                    response_bound='1e-8+1e-8*abs(expected)',unit_peak_or_edge_absolute_bound=2e-8,
                    baseline_identity='Beta1 exact original header and newly compiled hidden-symbol CABI reproduces uint32 output AND every scalar/metadata record of all21 saved current-E056 baselines before nonbaseline waveforms.',
                    scope='No exact numerical identity claimed for beta!=1; causal analysis phase is distinct from tested first-signal/API0. No native387/ARM/hardware/fresh/listening claim.'),
                full248='Only after feasible selection freeze: evaluate remaining227 in immutable BASELINE order; reuse selected21 training scalars, then all unchanged nested gates. Reserved failures reject with no alternate beta.',
                storage='One case at a time in RAM; save ONLY scalar JSON/source/patch/libs/pins. Candidate audio discarded after scoring; no output corpus. Max2 compiler jobs,1runtime job,4GiB free guard.',
                all_data_seen_development=True, new_reference_calls=0, production_edits=0,
                git_actions=0, device_actions=0, pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('W086_FROZEN', sha(R/'PLAN-FREEZE.json'), len(training), len(reserved), flush=True)


if __name__ == '__main__':
    main()
