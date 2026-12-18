from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, hashlib, json, re, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
sha, read, dump = C.sha, C.read, C.dump


def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(ROOT / 'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    oracle = read(ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json')
    results = read(ROOT / 'oracle02-fast/RESULTS.json')
    result_by = {c['name']: c for c in results['cases']}
    names = ['fast-r048000-t42-s001-control', 'fast-r048000-t42-s025-control']
    training = []
    for name in names:
        c = next(c for c in oracle['cases'] if c['name'] == name)
        rr = result_by[name]
        x = np.load(c['input'], allow_pickle=False)
        assert x.dtype == np.float32 and x.shape == (100800, 2)
        assert np.array_equal(x[:, 0].view(np.uint32), x[:, 1].view(np.uint32))
        assert c['kind'] == 'control' and c['rate'] == 48000 and c['bounds'] == [0, 100800]
        training.append(c | dict(process_controls=c['actual_exposed_core_controls'],
            reference_raw=rr['reference_raw'], reference_raw_sha256=rr['reference_raw_sha256'],
            original_baseline_score=rr['currentmain'], input_sha256=sha(c['input'])))
    target = [f'live-active-bus-hard-fast-r{sr}' for sr in [44100, 48000, 96000]]
    panel = list(baseline['default_panel'])
    panel.extend(n for n in target if n not in panel)
    by = {c['name']: c for c in baseline['cases']}
    assert len(baseline['default_panel']) == 19 and len(panel) == 21
    assert len(set(panel)) == 21 and set(panel) <= set(by)
    assert not set(names).intersection(panel)

    # Inventory source equations, not numeric reference outcomes, to avoid repeating a model.
    paths = subprocess.check_output(['rg', '--files', str(ROOT.parent)], text=True).splitlines()
    groups = collections.defaultdict(list)
    for text in paths:
        p = Path(text)
        if p.name == 'dynamics.hpp' and not p.is_relative_to(R):
            lines = tuple(s.strip() for s in p.read_text().splitlines()
                          if 'attackTable[b][k]=' in s or 'energy[b]=' in s)
            groups[lines].append(dict(path=str(p), sha256=sha(p)))
    reports = [ROOT.parent / p for p in [
        'parallel10/05-detector-cascade/REPORT.md',
        'parallel10/06-speed-quantization/REPORT.md',
        'parallel20/11-rms-envelope/REPORT.md',
        'parallel20/12-dual-envelope/REPORT.md',
        'parallel20b/12-speed-smoothing/REPORT.md',
        'parallel20c/11-analytic-speed/REPORT.md']]
    # This is a preparatory arithmetic edit, not a state-law or interpolation edit.
    source_line = 'attackTable[b][k]=float(1.-std::exp(-1./(double(sr)*ms*.001*double(timeFactor[b]))));'
    possible_scale_patterns = []
    for lines, paths in groups.items():
        for line in lines:
            if 'attackTable[b][k]=' in line and line != source_line:
                possible_scale_patterns.append(dict(line=line, paths=paths,
                    interpretation='Existing half-tau TWO-STAGE cascade; energyStage1 changes detector state law.'
                    if '-2./' in line else 'Must inspect before execution'))
    assert all('-2./' in p['line'] for p in possible_scale_patterns)
    novelty = dict(complete=True, scanned_headers=sum(map(len, groups.values())),
        patterns=[dict(lines=list(k), paths=v) for k, v in groups.items()],
        nonbaseline_attack_table_patterns=possible_scale_patterns,
        reports={str(p): sha(p) for p in reports}, exact_prior_candidate_found=False,
        distinction='One existing absolute-amplitude tracker; only its attack table tau is multiplied globally. '
        'No second tracker/stage, squaring, new state, release change, speed quantization, direct fractional law or coefficient smoothing. '
        'Half-tau two-stage cascade is not the alpha0.5 single-stage candidate.')
    dump(R / 'NOVELTY-INVENTORY.json', novelty)
    prototype = R / 'prototype'
    prototype.mkdir()
    shutil.copytree(C.SOURCE / 'include', prototype / 'include')
    assert (prototype / 'include/focus/dynamics.hpp').read_text().count(source_line) == 1
    pins = {str(p): sha(p) for p in [Path(__file__).resolve(), R / 'run.py',
        R / 'engineering.cpp', R / 'coefficient_probe.cpp', R / 'NOVELTY-INVENTORY.json',
        ROOT / 'BASELINE.json', ROOT / 'common.py', ROOT / 'SCORER.py',
        ROOT / 'CHARTER.md', ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json',
        ROOT / 'oracle02-fast/RESULTS.json', ROOT / 'oracle03-envelope-grid/ROOT-ORACLE-FREEZE.json',
        ROOT / 'oracle03-envelope-grid/RESULTS.json',
        ROOT / 'W003-fast-dynamics/REPORT.md', ROOT / 'W009-edge-direction/REPORT.md',
        ROOT / 'W011-early-late-discriminator/REPORT.md', Path(baseline['library']),
        Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]}
    pins.update(baseline['source_pins'])
    for c in training:
        pins[c['input']] = c['input_sha256']
        pins[c['reference_raw']] = c['reference_raw_sha256']
    for p in reports:
        pins[str(p)] = sha(p)
    for p in (prototype / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    for name in ['live_dynamics.cpp', 'live_controls_observed.cpp', 'live_stability.cpp']:
        p = C.SOURCE / 'tests' / name
        pins[str(p)] = sha(p)
    plan = dict(complete=True, worker='W015', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        hypothesis='One global attack-time multiplier improves fast/deep full-waveform agreement while retaining current-main safeguards.',
        baseline_commit=baseline['main_commit'],
        model=dict(equation='c_attack(b,k)=float(1-exp(-1/(sr*(k+1)*.001*timeFactor[b]*alpha))); alpha in[.5,4]. '
            'Current float table interpolation in Speed remains bit-for-bit unchanged; release table/expression/interpolation unchanged.',
            exact_baseline='alpha1 uses the original source expression and immutable baseline library; no added multiplication.',
            scope='Only preparation attack tau multiplier; all bands, sample rates, controls and signals use the same scalar. '
            'No Threshold/Knee/rate/input selector, new state, floor/shelf/curve/routing change or audio FIFO.',
            implementation='One constant-alpha header/library per evaluation; copy exact selected trial source/library as candidate.'),
        novelty=str(R / 'NOVELTY-INVENTORY.json'), training_cases=training,
        training_objective='Mean of the two original full-stereo waveform mean squared errors, binary64 reduction; all100800 original frames each. '
            'Original48k MID-only Threshold-42 Speed1/25 actual-exposed controls. No h0-only fit, trimming, weighting, delay/gain/phase fitting.',
        optimizer=dict(bounds=[.5,4.], evaluations=16,
            method='Fixed-budget golden section; heuristic, no global optimum guarantee.',
            order='alpha1 baseline, alpha0.5 lower, alpha4 upper; c,d interior then11 additional updates =13 golden evaluations =16total.',
            branch='fc<=fd retains lower interval on ties.',
            selection='Minimum finite observed objective over all16; tie breaks by abs(alpha-1), then trial index. No after-result fallback.',
            weak_identifiability='Report(maxloss-minloss)/baseline; <1e-5 flagged.'),
        reserved_panel=panel, reserved_target_cases=target,
        panel_overlap=dict(default19=len(baseline['default_panel']), hard_fast3=len(target),
                           overlap=['live-active-bus-hard-fast-r48000'], unique_streams=len(panel)),
        prospective_target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01,
                                reference='Three original Hard-fast rate analogues; target peak mean nonincreasing.'),
        gates='Original strict AND RR/peak1e-4, material delta max(.001,.05baseline)+tolerance, both clipping conventions, '
            'nonincreasing panel/nested primary means. Finish fixed21 even on finite scientific failure. '
            'Conditional248 only if all engineering, panel, target guards pass. No waived gate.',
        candidate_freeze='After16training trials select ONE alpha; freeze exact source/library/patch + engineering binaries before reserved renders.',
        engineering=dict(rates=[8000,44100,48000,88200,96000,192000],
            checks='Full16x400 coefficient tables vs exact implementation; release unchanged; interpolated coefficient domain; '
            'closed-form attack/release steps; 80digit Decimal sparse coefficient reference; fixed/irregular/reset render identity; '
            'Threshold0 exact neutrality; signal onset and API0; original3Live tests, normal+ASan/UBSan.',
            static_domain='sr>=8000,Speed>=1,timeFactor>=1,alpha>=.5 gives positive finite tau; 0<c<1, '
            'convex interpolation preserves0<c<1; E+=(x-E)c preserves interval for finite nonnegative x,E. '
            'Release unchanged. No audio FIFO or new processing allocation.'),
        protocol='Fresh core per stream; raw128 shortened only at original bounds; no resets/priming/alignment/resampling/clipped omission.',
        storage='In-memory one case at a time; discard outputs immediately after scalar scoring; retain no candidate audio/sample vectors.',
        new_oracle_data='Previously seen mechanism evidence; training/reserved cached cases are not fresh reference acceptance.',
        new_reference_calls=0, production_edits=0, native_wrapper_edits=0, device_actions=0, git_actions=0,
        pins=pins)
    # Serialization/parse preflight precedes scientific execution.
    json.dumps(dict(ok=True, zero_reference=True, scalar=float(np.float32(.5))), allow_nan=False)
    for name in ['prepare.py', 'run.py']:
        ast.parse((R / name).read_text())
    dump(R / 'PLAN-FREEZE.json', plan)
    print('W015_FROZEN', sha(R / 'PLAN-FREEZE.json'), len(panel), flush=True)


if __name__ == '__main__':
    main()
