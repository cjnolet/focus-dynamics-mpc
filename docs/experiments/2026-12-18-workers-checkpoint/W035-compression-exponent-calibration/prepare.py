from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, json, re, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(R))
import common as C
import run as runner
read, sha, dump = C.read, C.sha, C.dump


def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(ROOT / 'BASELINE.json')
    prior = read(ROOT / 'W025-common-envelope-time-scale/PLAN-FREEZE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    original = (C.SOURCE / 'include/focus/dynamics.hpp').read_text()

    paths = subprocess.check_output(['rg', '--files', str(ROOT.parent)], text=True).splitlines()
    matches, duplicate = [], []
    headers = [Path(p) for p in paths if Path(p).name == 'dynamics.hpp' and not Path(p).is_relative_to(R)]
    for p in headers:
        text = p.read_text()
        lines = [dict(line=i + 1, text=line) for i, line in enumerate(text.splitlines())
                 if re.search(r'pow\s*\(\s*shaped|compressionExponent|compression.exponent', line, re.I)]
        if lines:
            matches.append(dict(path=str(p), sha256=sha(p), lines=lines))
        # Exact current-E056 model class, accepting any exponent literal.
        if 'compressionExponent' in text:
            normalized = re.sub(r'compressionExponent\s*=\s*[^;]+;', 'compressionExponent=ETA;', text)
            expected = re.sub(r'compressionExponent\s*=\s*[^;]+;', 'compressionExponent=ETA;', runner.model_source(original, .75))
            same_others = all(p.with_name(q.name).exists() and sha(p.with_name(q.name)) == sha(q)
                              for q in (C.SOURCE / 'include/focus').glob('*.hpp') if q.name != 'dynamics.hpp')
            if normalized == expected and same_others:
                duplicate.append(str(p))
    novelty = dict(complete=True, scanned_headers=len(headers), prior_matching_sources=matches,
                   exact_current_E056_eta_calibration_found=bool(duplicate), exact_duplicates=duplicate,
                   distinction='One downstream global exponent on unchanged shaped band gain. W032 detectorScale changes detector amplitude, W015/W025 timing changes envelope coefficients, prior RMS changes power-state recurrence, and Amp4 normalized-detector law assessment is confounded. Prior rejected candidates remain rejected.')
    dump(R / 'NOVELTY-INVENTORY.json', novelty)
    assert not duplicate, 'Exact prior current-E056 exponent calibration found; abort as duplicate.'
    shutil.copytree(C.SOURCE / 'include', R / 'prototype/include')

    # Procedural engineering only: no scientific input/reference arrays read.
    H = C.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w035_preflight_host')
    runs = []
    eta1_library = None
    for label, eta in [('baseline', 1.), ('lower', .5), ('upper', 1.25)]:
        out = R / 'preflight' / label
        out.mkdir(parents=True)
        shutil.copytree(R / 'prototype/include', out / 'include')
        header = out / 'include/focus/dynamics.hpp'
        header.write_text(runner.model_source(header.read_text(), eta))
        (out / 'selected_eta.hpp').write_text('constexpr double selectedEta=' + runner.literal(eta) + ';\n')
        binary = out / 'minimal'
        runner.compile_program(runner.COMPILER + ['-O3', '-I' + str(out / 'include'), '-I' + str(out), str(R / 'minimal.cpp'), '-o', str(binary)], out / 'minimal')
        process = subprocess.run([str(binary)], capture_output=True, text=True, timeout=120)
        (out / 'minimal.stdout').write_text(process.stdout)
        (out / 'minimal.stderr').write_text(process.stderr)
        checks = json.loads(process.stdout)
        assert process.returncode == 0 and checks['all_pass']
        runs.append(dict(label=label, eta=eta, header_sha256=sha(header), binary_sha256=sha(binary), checks=checks))
        if eta == 1.:
            eta1_library = out / 'libeta1.dylib'
            runner.compile_program(runner.COMPILER + ['-O3', '-dynamiclib', '-I' + str(out / 'include'), str(C.SOURCE / 'tools/core_stream.cpp'), '-o', str(eta1_library)], out / 'library')
    identity = []
    for rate in [8000, 44100, 48000, 88200, 96000, 192000]:
        with H.Core(baseline['library'], rate) as old, H.Core(eta1_library, rate) as new:
            for section in range(12):
                ii = np.arange(128, dtype=np.float64) + 128 * section
                x = np.stack([.31 * np.sin(ii * .073) + .09 * np.cos(ii * .27), .19 * np.cos(ii * .041)], axis=1).astype(np.float32)
                controls = dict(threshold=[0., -42., -24.][section % 3], speed=[1., 25., 1.371, 400.][section % 4],
                                knee=['Hard ', 'Soft '][section % 2], auto_gain=['Manual ', 'Auto '][section % 2],
                                output=[-12., 0., 18.][section % 3], mix=[100., 47., 0.][section % 3],
                                priority=float((section % 5 - 2) * 6), tilt=float(section % 3 - 1) * 5,
                                priority_type=['Bell ', 'Lo-Shelf ', 'Hi-Shelf '][section % 3],
                                priority_on_off=['Off ', 'On '][section % 2], bypass=section == 9)
                a, b = old.process(x, controls), new.process(x, controls)
                assert np.array_equal(a.view(np.uint32), b.view(np.uint32)) and old.latency == new.latency == 0
                identity.append(dict(rate=rate, section=section, channel_samples=int(a.size), uint32_exact=True, latency=0))
    for name in ['prepare.py', 'run.py', 'audit.py', 'finalize.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(scalar=float(np.float64(.5)), flag=True), allow_nan=False)
    preflight = dict(complete=True, passed=True, runs=runs, eta1_CAPI_procedural_identity=identity,
                     eta1_library_sha256=sha(eta1_library), exact_baseline_library_sha256=baseline['library_sha256'],
                     scientific_reference_outputs_so_far=0, script_parse_and_strict_JSON_pass=True)
    dump(R / 'PREFLIGHT.json', preflight)

    training, panel = prior['training_cases'], prior['reserved_panel']
    by = {c['name']: c for c in baseline['cases']}
    assert len(training) == 4 and len(panel) == 19 and not set(c['name'] for c in training).intersection(panel)
    files = [p for p in R.rglob('*') if p.is_file()]
    files += [ROOT / n for n in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md',
              'W025-common-envelope-time-scale/PLAN-FREEZE.json', 'W025-common-envelope-time-scale/REPORT.md',
              'W011-early-late-discriminator/REPORT.md', 'W032-detector-scale-calibration/REPORT.md',
              'oracle02-fast/ROOT-ORACLE-FREEZE.json', 'oracle02-fast/RESULTS.json']]
    files += [ROOT.parent / n for n in ['parallel20d/CHARTER.md', 'parallel20d/HARNESS-PREFLIGHT.md',
              'parallel20/11-rms-envelope/REPORT.md',
              'main055-near-grid-speed-engineering/independent-review/AVOID-REPEAT-SOURCE-CAUSAL-MATRIX.md',
              'main055-near-grid-speed-engineering/independent-review/AVOID-REPEAT-SOURCE-CAUSAL-MATRIX.json']]
    files += [Path(baseline['library']), Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [C.SOURCE / 'tests' / n for n in ['live_dynamics.cpp', 'live_controls_observed.cpp', 'live_stability.cpp']]
    pins = {str(p): sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for c in training:
        key = 'reference_raw' if c['reference_format'] == 'raw_float32' else 'reference'
        for k in ['input', key]:
            assert sha(c[k]) == c[k + '_sha256']
            pins[c[k]] = c[k + '_sha256']
    for name in panel:
        for k in ['input', 'reference']:
            c = by[name]
            assert sha(c[k]) == c[k + '_sha256']
            pins[c[k]] = c[k + '_sha256']
    plan = dict(complete=True, worker='W035', experiment_count=1, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                baseline_commit=baseline['main_commit'],
                hypothesis='A single global compression exponent after unchanged shaped BANDGAIN may reduce fast/deep error without altering detector law, timing, or gain floors.',
                model=dict(parameter='constexpr double compressionExponent', bounds=[.5, 1.25], baseline_coordinate=1.,
                           equation='calibrated = (eta == 1) ? shaped : pow(shaped,eta); bandGain=float(clamp(max(minimumGain,calibrated),1e-20,1)).',
                           scope='One eta across all bands, rates, Knees, signals and controls. All envelope/Threshold/AutoGain makeup/curve/audio shelf/routing/state calculations stay original; no FIFO, allocation or latency.',
                           numeric_identity='Search coordinate and actual constant are binary64 with round-trip .17g literal and recorded bits; eta1 explicitly returns original shaped. Its library is rebuilt and verifies original scalar scores.',
                           static_domain='For finite nonoverflowing upstream processing, original shaped is in[0,1]; eta in[.5,1.25] is finite positive. pow(shaped,eta) is finite in[0,1], preserves exact zero and unity; eta1 returns shaped directly. Existing minimumGain and clamp retain [1e-20,1] bandGain. Arbitrarily huge finite input may still overflow unchanged upstream calculations.'),
                training_cases=training, training_objective=prior['training_objective'],
                optimizer=dict(bounds=[.5, 1.25], evaluations=16, method='Fixed-budget golden section; no global optimality claim.',
                               order='eta1, lower.5, upper1.25, two golden interiors then11 golden updates =13golden evaluations,16total.',
                               branch='fc<=fd retains lower interval on ties.', selection='Minimum finite observed objective; exact ties earliest trial. No fallback after reserved output.',
                               weak_identifiability='(maxloss-minloss)/baselineloss<1e-5 flagged.'),
                reserved_panel=panel, reserved_target_cases=prior['reserved_target_cases'], panel_overlap=prior['panel_overlap'],
                prospective_target=prior['prospective_target'], gates=prior['gates'],
                candidate_freeze='Selected binary64 eta/source/library/patch/minimal binary frozen after16training and before any reserved output.',
                engineering=dict(required_before_science='Minimal eta1/bound domain/unity/eta1 identity/finite/Threshold0 onset/API0; actual procedural eta1 CAPI uint32 identity to immutable baseline, no scientific references.',
                                 conditional='Only if19reserved target+strict/material/clip/means qualify: normal+ASanUBSan full contracts/Live tests, desktop whole-CAPI pow wall time, then conditional248; root owns native387/ARM/state/UI/fresh acceptance.',
                                 rates=[8000, 44100, 48000, 88200, 96000, 192000]),
                protocol=prior['protocol'], storage=prior['storage'], data_scope=prior['data_scope'],
                new_reference_calls=0, production_edits=0, native_wrapper_edits=0, device_actions=0, git_actions=0, pins=pins)
    dump(R / 'PLAN-FREEZE.json', plan)
    print('W035_FROZEN', sha(R / 'PLAN-FREEZE.json'), len(headers), len(panel), flush=True)


if __name__ == '__main__':
    main()
