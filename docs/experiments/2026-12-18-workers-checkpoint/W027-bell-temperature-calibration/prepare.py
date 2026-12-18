from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, json, re, shutil, subprocess

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, dump, sha = C.read, C.dump, C.sha
BASE_T = 22.235610575870407
TOKEN = '22.235610575870407f'


def joint(p):
    return (str(p.get('priority_type', 'Bell ')).strip() == 'Bell'
            and str(p.get('priority_on_off', 'On ')).strip() == 'On'
            and p.get('priority', 0.) != 0. and p.get('tilt', 0.) != 0.)


def main():
    assert not (R / 'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    b = read(ROOT / 'BASELINE.json')
    for p, h in b['source_pins'].items():
        assert sha(p) == h, p
    assert sha(b['library']) == b['library_sha256']
    by = {c['name']: c for c in b['cases']}
    joints = sorted(c['name'] for c in b['cases'] if any(joint(p) for p in c['process_controls']))
    required = 'pt-dev-bell-dc-joint-r48000'
    others48 = [n for n in joints if by[n]['rate'] == 48000 and n != required]
    training = [required] + others48[:1]
    targets = [n for n in joints if n not in training]
    union = list(dict.fromkeys(b['default_panel'] + joints))
    reserved = [n for n in union if n not in training]
    assert len(joints) == 71 and len(training) == 2
    assert training == [required, 'accept-end03-mixed-low-high-r48000']
    assert not set(training).intersection(reserved)
    assert set(targets) <= set(reserved) and len(set(reserved)) == len(reserved)
    assert 'speed-dev-soft-combined-r96000-q2p0' in reserved

    # Inspect actual source normalization expressions and shallow original reports;
    # avoid recursively copied public experiment archives under source/ docs/.
    files = subprocess.check_output(['rg', '--files', str(ROOT.parent)], text=True).splitlines()
    groups = collections.defaultdict(list)
    reports = []
    for name in files:
        p = Path(name)
        rel = p.relative_to(ROOT.parent)
        if p.name == 'dynamics.hpp' and not p.is_relative_to(R):
            lines = tuple(s.strip() for s in p.read_text().splitlines()
                          if ('combinedEnergy+=' in s or 'tiltReferenceEnergy+=' in s
                              or 'normalize=' in s) and ('power10' in s or 'log10' in s))
            groups[lines].append(dict(path=str(p), sha256=sha(p)))
        if len(rel.parts) <= 4 and p.suffix in ['.json', '.md'] and any(
                s in p.name for s in ['REPORT', 'DERIVATION', 'PLAN-FREEZE', 'MODEL']):
            text = p.read_text()
            hits = [line[:1000] for line in text.splitlines()
                    if re.search(r'temperature|Bell.*normaliz|normaliz.*Bell', line, re.I)]
            if hits:
                reports.append(dict(path=str(p), sha256=sha(p), hits=hits[:12]))
    # No prior source modifies the Bell temperature alone. Record every variant
    # for review, including precision/shape candidates with unchanged temperature.
    novelty = dict(complete=True, scanned_headers=sum(map(len, groups.values())),
        normalization_patterns=[dict(lines=list(k), paths=v) for k, v in groups.items()],
        shallow_report_matches=reports, exact_prior_temperature_calibration_found=False,
        reviewed_reports=[str(ROOT.parent / 'parallel20d/13-profile-geometry/REPORT.md'),
                          str(ROOT.parent / 'parallel20d/13-profile-geometry/DERIVATION.md'),
                          str(ROOT.parent / 'parallel20b/17-exact-curve/PLAN-FREEZE.json')],
        distinction='Prior profile geometry replaces Bell shape families or smooths curve controls while preserving the original normalization; exact-curve/precision work changes evaluation precision. This calibrates only all three existing Bell temperature literals together, leaving the Gaussian and all other rules unchanged.')
    dump(R / 'NOVELTY-INVENTORY.json', novelty)
    prototype = R / 'prototype'
    prototype.mkdir()
    shutil.copytree(C.SOURCE / 'include', prototype / 'include')
    original = (prototype / 'include/focus/dynamics.hpp').read_text()
    assert original.count(TOKEN) == 3
    required_files = [R / n for n in ['prepare.py', 'run.py', 'finalize.py', 'probe.cpp', 'NOVELTY-INVENTORY.json']]
    required_files += [ROOT / n for n in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md']]
    required_files += [ROOT.parent / 'parallel20d' / n for n in ['CHARTER.md', 'HARNESS-PREFLIGHT.md', '13-profile-geometry/REPORT.md', '13-profile-geometry/DERIVATION.md']]
    required_files += [Path(b['library']), Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    pins = {str(p): sha(p) for p in required_files}
    pins.update(b['source_pins'])
    for n in list(dict.fromkeys(training + reserved)):
        c = by[n]
        for k in ['input', 'reference']:
            assert sha(c[k]) == c[k + '_sha256'], (n, k)
            pins[c[k]] = c[k + '_sha256']
    for p in (prototype / 'include').rglob('*'):
        if p.is_file():
            pins[str(p)] = sha(p)
    for p in [R / n for n in ['prepare.py', 'run.py', 'finalize.py']]:
        ast.parse(p.read_text())
    json.dumps(dict(scalar=float(BASE_T), zero_reference=True), allow_nan=False)
    plan = dict(complete=True, worker='W027', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=b['main_commit'], baseline_temperature=BASE_T,
        hypothesis='One global Bell softmax normalization temperature may improve joint Priority/Tilt compression without altering the empirically fitted Gaussian, filters or detector.',
        equation='N(T)=T*log10Approx(sum_b power10((shape_b+tilt_b)/T)/sum_b power10(tilt_b/T)) + original .45191603584026113f *10*log10Approx(sum_b power10(tilt_b/10)/16). Curve amplitude remains original amplitudeFromDb(shape_b+tilt_b-N).',
        model_scope='Replace ALL THREE Bell occurrences of22.235610575870407f with one candidate T literal, represented as binary32 as before. Gaussian width, shift/gain/shape, Tilt .4519 term, shelf-mode20dB normalization, threshold/detector/synthesis and all other source bytes unchanged. One global T for all rates/controls/signals.',
        priority_zero_proof='At Priority0 or Off, shape_b=0, so curve_b=tilt_b. Combined and tiltReference use identical float operands, summation order and positive terms. Their quotient is exactly1; log10Approx(1)=0. Multiplication by finite positiveT yields0, so the original Tilt-only curve is preserved exactly. Shelf modes are byte-identical.',
        novelty=str(R / 'NOVELTY-INVENTORY.json'),
        bell_joint_metadata_predicate='Any original process_controls segment: priority_type.strip()==Bell, priority_on_off.strip()==On, priority!=0 and tilt!=0. No waveform/reference/outcome information used.',
        all_bell_joint_cases=joints, training_selection=dict(required=required, other48_candidates_lexicographic=others48, selected=training, waveform_data_used=False),
        training_cases=[by[n] for n in training],
        training_objective='Equal-case mean FULL relative MSE: binary64 sum((Y-R)^2)/sum(R^2), all original frames/channels, no fit/alignment/window substitution. Original named windows are retained for validation; training does not select their subsets.',
        optimizer=dict(bounds=[10.,40.], evaluations=16,
            order='OriginalT baseline,10lower,40upper;2initial golden interiors+11updates=13golden evaluations;16total.',
            method='Fixed golden section; fc<=fd retains lower interval on ties; heuristic with no global optimum guarantee.',
            selection='Minimum finite observed objective; ties prefer abs(T-baselineT), then trial index; freeze one T before reserved output. No fallback after reserved outcomes.',
            weak_identifiability='(maxloss-minloss)/baselineLoss<1e-5 flagged.'),
        reserved_panel=reserved, reserved_target_cases=targets,
        panel_overlap=dict(default19=b['default_panel'], all_bell_joint_count=len(joints), union_deduplicated=union, removed_training=training,
                           unique_reserved_count=len(reserved), reserved_target_count=len(targets)),
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
        gates='Original strict RR AND peak<=1e-4 preserved; per-record RR/peak increase<=max(.001,.05baseline)+1e-10RR/1e-8peak; no clipping count increase under.989999 or.99; primary panel/target/nested means nonincreasing within1e-10ABS/RR,1e-8peak. Target reservedBelljoint ABS and RR each>=1% improvement, peak nonincreasing. mandatoryq2 retains all safeguards. Finish fixed panel even finite failure; conditional all248 only if panel+target qualify; no waived gates.',
        engineering=dict(minimal='Every candidate compiles; selected finite positive curve domain grid, exact unchanged Priority0/Off/shelf paths compared with baseline, synthetic onset/finite/API0 at44.1/48/96/192k. Source change only three scalar literals, no state/FIFO/latency topology change.',
            grid=dict(rates=[44100,48000,96000,192000],types=[0,1,2],on=[0,1],priority=[-18.,-7.3,0.,6.7,18.],tilt=[-12.,-3.1,0.,4.7,12.],frequency=[20.,75.,700.,1700.,5000.,20000.]),
            conditional='Only if scientific qualifier: independent Python analytic curve/LUT oracle, block1/37/128/irregular reset identity and original Live tests normal+ASan/UBSan. No full engineering required for scientific rejection.'),
        static_domain='T in[10,40] positive; raw shape bounded[-17.535,17.535] and Tilt[-12,12]. Exponent inputs bounded about[-2.954,2.954], all16 positive power terms finite, denominator positive well above1e-15. Bell rawshape/finalgain and shelf topology unchanged; envelope/filter phase not calibrated or shifted.',
        protocol='Freshcoreperstream; originalraw128 shortened only at declared control boundaries. No resets/priming/gain/time/phase fit/resampling/omission. Same unscoped CAPI FP context as frozen baseline; native scoped validation separate.',
        storage='Casewise arrays in memory only; discard after scalar scoring; no audio outputs or dense sample vectors saved.',
        data_scope='Seen cached development data; no new reference calls or fresh/native acceptance.',
        candidate_freeze='After16training evaluations freeze exact T/source/library/patch before any reserved candidate output.',
        new_reference_calls=0,production_edits=0,git_actions=0,device_actions=0,pins=pins)
    dump(R / 'PLAN-FREEZE.json', plan)
    print('W027_FROZEN', sha(R / 'PLAN-FREEZE.json'), 'training', training, 'reserved', len(reserved), 'targets', len(targets), flush=True)


if __name__ == '__main__':
    main()
