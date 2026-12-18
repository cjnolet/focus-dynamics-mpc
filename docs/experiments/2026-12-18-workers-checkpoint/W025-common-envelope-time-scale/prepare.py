from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, json, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
sha, read, dump = C.sha, C.read, C.dump
ATTACK = 'attackTable[b][k]=float(1.-std::exp(-1./(double(sr)*ms*.001*double(timeFactor[b]))));'
RELEASE = 'releaseTable[b][k]=float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(timeFactor[b]))));'


def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    baseline = read(ROOT / 'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    oracle = read(ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json')
    result_by = {c['name']: c for c in read(ROOT / 'oracle02-fast/RESULTS.json')['cases']}
    names = ['fast-r048000-t42-s001-control', 'fast-r048000-t42-s025-control',
             'live-active-bus-hard-fast-r48000', 'auto-active-hard-manual-r048000']
    by = {c['name']: c for c in baseline['cases']}
    training = []
    for name in names[:2]:
        c = next(c for c in oracle['cases'] if c['name'] == name)
        rr = result_by[name]
        x = np.load(c['input'], allow_pickle=False)
        assert x.dtype == np.float32 and x.shape == (100800, 2)
        assert np.array_equal(x[:, 0].view(np.uint32), x[:, 1].view(np.uint32))
        assert c['kind'] == 'control' and c['rate'] == 48000 and c['bounds'] == [0, 100800]
        training.append(c | dict(process_controls=c['actual_exposed_core_controls'],
            reference_raw=rr['reference_raw'], reference_raw_sha256=rr['reference_raw_sha256'],
            reference_format='raw_float32', original_baseline_score=rr['currentmain'],
            input_sha256=sha(c['input'])))
    for name in names[2:]:
        c = by[name]
        assert c['rate'] == 48000
        training.append(c | dict(reference_format='npy', original_baseline_score=c['baseline']))
    target = [f'live-active-bus-hard-fast-r{sr}' for sr in [44100, 96000]]
    analogues = [f'live-active-bus-hard-fast-r{sr}' for sr in [44100, 48000, 96000]]
    union = list(dict.fromkeys(baseline['default_panel'] + analogues))
    panel = [n for n in union if n not in names]
    assert len(baseline['default_panel']) == 19 and len(union) == 21 and len(panel) == 19
    assert len(set(panel)) == len(panel) and set(panel) <= set(by)
    assert not set(names).intersection(panel) and set(target) <= set(panel)
    mandatory = ['speed-dev-soft-combined-r96000-q2p0',
                 'new-reset08-strong-limiting-mix-output-r96000',
                 'fresh-knee09-limiting-mixed-guard-r96000']
    assert set(mandatory) <= set(panel)
    paths = subprocess.check_output(['rg', '--files', str(ROOT.parent)], text=True).splitlines()
    groups = collections.defaultdict(list)
    for item in paths:
        p = Path(item)
        if p.name == 'dynamics.hpp' and not p.is_relative_to(R):
            lines = tuple(s.strip() for s in p.read_text().splitlines()
                          if 'attackTable[b][k]=' in s or 'releaseTable[b][k]=' in s or 'energy[b]=' in s)
            groups[lines].append(dict(path=str(p), sha256=sha(p)))
    for lines, entries in groups.items():
        for line in lines:
            if 'releaseTable[b][k]=' in line and line != RELEASE:
                assert '-2./' in line, line
                assert all('energyStage1' in Path(e['path']).read_text() for e in entries)
    novelty = dict(complete=True, scanned_headers=sum(map(len, groups.values())),
        patterns=[dict(lines=list(k), paths=v) for k, v in groups.items()],
        exact_prior_candidate_found=False,
        distinction='One global alpha multiplies BOTH original physical attack and release tau after the release max(10,2*ms) floor. '
        'This preserves the physical release/attack tau ratio. W015 changes attack alone and its ratio/steady response. '
        'No second tracker/stage, squaring, RMS, independent max envelopes, Speed quantization, analytic fractional interpolation or coefficient smoothing. '
        'Current float table storage and interpolation stay exact. Prior two-stage half-tau cascade changes the state law and is distinct.')
    dump(R / 'NOVELTY-INVENTORY.json', novelty)
    prototype = R / 'prototype'
    prototype.mkdir()
    shutil.copytree(C.SOURCE / 'include', prototype / 'include')
    original = (prototype / 'include/focus/dynamics.hpp').read_text()
    assert original.count(ATTACK) == original.count(RELEASE) == 1
    files = [Path(__file__).resolve(), R / 'run.py', R / 'engineering.cpp', R / 'coefficient_probe.cpp',
             R / 'audit.py', R / 'finalize.py', R / 'NOVELTY-INVENTORY.json', R / 'PREFLIGHT.json', R / 'PREFLIGHT-SETUP-NOTE.json',
             ROOT / 'BASELINE.json', ROOT / 'common.py', ROOT / 'SCORER.py', ROOT / 'CHARTER.md',
             ROOT.parent / 'parallel20d/CHARTER.md', ROOT.parent / 'parallel20d/HARNESS-PREFLIGHT.md',
             ROOT / 'oracle02-fast/ROOT-ORACLE-FREEZE.json', ROOT / 'oracle02-fast/RESULTS.json',
             Path(baseline['library']),
             Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for folder in ['W003-fast-dynamics', 'W009-edge-direction', 'W011-early-late-discriminator', 'W015-attack-scale-calibration']:
        files.append(ROOT / folder / 'REPORT.md')
    for name in ['live_dynamics.cpp', 'live_controls_observed.cpp', 'live_stability.cpp']:
        files.append(C.SOURCE / 'tests' / name)
    pins = {str(p): sha(p) for p in files}
    pins.update(baseline['source_pins'])
    for c in training:
        pins[c['input']] = c['input_sha256']
        key = 'reference_raw' if c['reference_format'] == 'raw_float32' else 'reference'
        pins[c[key]] = sha(c[key])
    for name in panel:
        c = by[name]
        for key in ['input', 'reference']:
            assert sha(c[key]) == c[key + '_sha256']
            pins[c[key]] = c[key + '_sha256']
    for p in (prototype / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    plan = dict(complete=True, worker='W025', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='A common physical envelope time-scale can improve fast/deep transitions while preserving the original attack/release tau ratio and all current-main safeguards.',
        model=dict(equation='attackTauMs=(k+1)*timeFactor[b]*alpha; releaseTauMs=max(10,2*(k+1))*timeFactor[b]*alpha; '
            'c=float(1-exp(-1/(sr*tauMs*.001))). alpha in[.5,4], multiplication appended after original timeFactor in both original denominators.',
            release_floor='alpha is OUTSIDE max(10,2*ms); it scales the existing 10ms floor too.',
            exact_baseline='alpha1 uses original source expressions with no added multiplication and the exact immutable baseline library.',
            scope='One fixed scalar for all16 bands, rates, Knee/control values and signals; preparation expressions only. '
            'Original float table storage, Speed interpolation, rectified one-stage detector, all state/curves/shelves/routing remain exact. No added state, allocation, FIFO or latency.',
            physical_ratio='releaseTau/attackTau=max(10,2*ms)/ms for every alpha; float coefficient rounding still occurs at original storage.'),
        novelty=str(R / 'NOVELTY-INVENTORY.json'), training_cases=training,
        training_objective='Equal-case mean of four full stereo relative MSE values: sum((candidate-reference)^2)/sum(reference^2), binary64 reduction. '
            'Original complete frames/channels at48k; no transformed/fitted/resampled/shifted/trimmed audio or h0-only objective.',
        optimizer=dict(bounds=[.5,4.], evaluations=16,
            method='Fixed-budget golden section; heuristic, no global optimum guarantee.',
            order='alpha1 baseline, alpha0.5 lower, alpha4 upper; two initial golden interiors then11 updates =13golden evaluations =16total.',
            branch='fc<=fd retains lower interval on ties.',
            selection='Minimum finite observed objective over all16; tie breaks abs(alpha-1), then trial index. No post-reserved fallback.',
            weak_identifiability='Report(maxloss-minloss)/baseline; <1e-5 flagged.'),
        reserved_panel=panel, reserved_target_cases=target,
        panel_overlap=dict(default19=baseline['default_panel'], W003_three_analogues=analogues,
            union_deduplicated=union, removed_training_overlap=[n for n in union if n in names],
            unique_union_streams=len(union), unique_reserved_streams=len(panel), mandatory_cases=mandatory),
        prospective_target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01),
        gates='Original strict conjunctive RR/peak<=1e-4; per-record RR/peak material delta max(.001,.05baseline)+1e-10RR/1e-8peak; '
            'no increase in per-case unexpected clipping counts under both.989999 and.99; nonincreasing panel and nested primary means '
            'within1e-10ABS/RR,1e-8peak. Reserved44.1/96k fast target ABS/RR improve>=1% and mean peak nonincreasing. '
            'Finish fixed19 even on finite scientific failure. Conditional248 only if engineering/panel/target all pass. No waived gate.',
        candidate_freeze='Freeze exact selected alpha/source/library/patch and engineering binaries after16 training evaluations, before reserved renders.',
        engineering=dict(rates=[8000,44100,48000,88200,96000,192000],
            checks='All16x400 attack/release coefficient formulas, bounds/monotonicity and exact stored/interpolated values; '
            'physical tau-ratio identity; scale1 exact source/library/training scalars; closed-form recurrence steps;80digit Decimal sparse reference; '
            'fixed/single/irregular block/reset identity, finite output, Threshold0 neutrality, signal onset/API0; original3Live tests normal+ASan/UBSan.',
            static_domain='sr>=8000,ms>=1,timeFactor>=1,alpha>=.5 gives finite positive tau. Both table coefficients satisfy0<c<1; '
            'unchanged convex float interpolation preserves bounds; E+=(x-E)c preserves nonnegative interval for finite nonnegative input/state. '
            'Alpha outside floor preserves physical tau ratio; common scaling need not preserve rectifier steady response. No audio FIFO/new processing allocation.'),
        protocol='Freshcoreperstream; original raw128 shortened only at original control bounds; no resets/priming/alignment/resampling/clipped omission. '
            'Same unscoped CAPI FP context as frozen current-main baseline; actual-native scoped FP acceptance remains separate.',
        storage='Onecase in memory; scalarJSON/reports/sourcepatch/libs/hashes only; discard outputs after scoring; no saved candidate audio/vectors.',
        data_scope='All cached references are seen development/mechanism data, not prospective fresh acceptance.',
        new_reference_calls=0, production_edits=0, native_wrapper_edits=0, device_actions=0, git_actions=0, pins=pins)
    for name in ['prepare.py', 'run.py', 'audit.py', 'finalize.py']:
        ast.parse((R / name).read_text())
    json.dumps(dict(ok=True, zero_reference=True, scalar=float(np.float32(.5))), allow_nan=False)
    dump(R / 'PLAN-FREEZE.json', plan)
    print('W025_FROZEN', sha(R / 'PLAN-FREEZE.json'), len(panel), flush=True)


if __name__ == '__main__':
    main()
