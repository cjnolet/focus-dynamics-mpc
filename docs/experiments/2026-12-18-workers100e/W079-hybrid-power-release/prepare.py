from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import difflib
import json
import shutil
import subprocess

R = Path(__file__).resolve().parent
C, M = R.parent, R.parent.parent
sys.path.insert(0, str(C))
from common import SOURCE, read, sha, dump

COMPILER = ['clang++', '-std=c++17', '-O3', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1']


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest, path
    assert sha(baseline['library']) == baseline['library_sha256']
    candidate = R/'candidate'
    candidate.mkdir()
    shutil.copytree(SOURCE/'include', candidate/'include')
    header = candidate/'include/focus/dynamics.hpp'
    original = header.read_text()
    old = '                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);'
    new = '                energy[b]=updateDetectorEnvelope(old,instantaneous,attackCoeff[b],releaseCoeff[b]);'
    assert original.count(old) == 1
    current = original.replace(old, new)
    anchor = 'private:\n    static constexpr float detectorScale='
    helper = '''private:
    static double updateDetectorEnvelope(double old,double instantaneous,float attack,float release) noexcept {
        if(instantaneous>old || instantaneous==0.)
            return old+(instantaneous-old)*double(instantaneous>old?attack:release);
        if(instantaneous==old)return old;
        const double r=double(release);
        const double r2=2.*r-r*r;
        const double oldPower=old*old;
        return std::sqrt(std::max(0.,oldPower+r2*(instantaneous*instantaneous-oldPower)));
    }
    static constexpr float detectorScale='''
    assert current.count(anchor) == 1
    current = current.replace(anchor, helper)
    header.write_text(current)
    for path in (SOURCE/'include/focus').glob('*.hpp'):
        if path.name != 'dynamics.hpp':
            assert sha(path) == sha(candidate/'include/focus'/path.name)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), current.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
    reports = {
        'W003': C/'W003-fast-dynamics/REPORT.md',
        'W015': C/'W015-attack-scale-calibration/REPORT.md',
        'W045': C/'W045-detector-envelope-ripple-filter/REPORT.md',
        'W061': C/'W061-envelope-branch-crossing/REPORT.md',
        'W040': C/'W040-interior-rms-observable/REPORT.md',
        'RMS': M/'parallel20/11-rms-envelope/REPORT.md',
        'log': M/'parallel20b/06-log-envelope/REPORT.md',
        'integration': M/'parallel20d/14-detector-integration/REPORT.md',
        'cascade': M/'parallel10/05-detector-cascade/REPORT.md',
        'dual': M/'parallel20/12-dual-envelope/REPORT.md'}
    # Scoped report/patch scan excludes archives, builds, SDK and published copies.
    scan = []
    for base in [M/'parallel10', M/'parallel20', M/'parallel20b', M/'parallel20c', M/'parallel20d', C]:
        for path in base.rglob('REPORT.md'):
            if any(part in {'source', 'candidate', 'prototype', 'docs', 'build', 'sdk'} or part.startswith('build-') for part in path.relative_to(base).parts):
                continue
            text = path.read_text()
            matches = [line for line in text.splitlines() if
                       ('release' in line.lower() and any(term in line.lower() for term in ['power-domain', 'hybrid', 'r2=', '2*r-r*r', '2.*r-r*r']))]
            if matches:
                scan.append(dict(path=str(path), sha256=sha(path), matching_lines=matches))
    novelty = dict(complete=True, exact_hybrid_found=False,
        distinction='Original ABS attack, positive falling branch only uses power update with exact represented-release complement square; zero tails retain original arithmetic.',
        prior_RMS='Both branches power domain; existing or half-rate coefficient, not2r-r^2 only on falling.',
        prior_W040='Normalized interior-only RMS on both branches; unchanged edge bands.',
        prior_log='Both branches logarithmic with positive floor.',
        prior_W015='Globally scaled attack coefficient; release unchanged.',
        prior_W045='Separate low-pass stage after original absolute envelope.',
        prior_W061='FOH forcing with analytic within-sample branch crossing.',
        scoped_report_keyword_matches=scan,
        reviewed_report_pins={str(path):sha(path) for path in reports.values()})
    dump(R/'NOVELTY.json', novelty)
    builds = [
        ('candidate', COMPILER+['-dynamiclib', '-I'+str(candidate/'include'), str(SOURCE/'tools/core_stream.cpp'), '-o', str(R/'libcandidate.dylib')]),
        ('rule', COMPILER+['-dynamiclib', '-I'+str(candidate/'include'), str(R/'rule_api.cpp'), '-o', str(R/'librule.dylib')]),
        ('minimal', COMPILER+['-I'+str(candidate/'include'), str(R/'minimal.cpp'), '-o', str(R/'minimal')])]
    build_records = []
    for name, argv in builds:
        result = subprocess.run(argv, capture_output=True, text=True)
        (R/(name+'.compile.stdout')).write_text(result.stdout)
        (R/(name+'.compile.stderr')).write_text(result.stderr)
        build_records.append(dict(name=name, argv=argv, returncode=result.returncode))
        if result.returncode:
            dump(R/'PREFREEZE-BUILD-ERROR.json', build_records)
            raise RuntimeError(result.stderr)
    dump(R/'BUILD.json', build_records)
    targets = read(C/'W003-fast-dynamics/PLAN-FREEZE.json')['temporal_cases']
    panel = list(dict.fromkeys(baseline['default_panel']+targets))
    assert len(targets) == 3 and len(panel) == 21
    cases = {case['name']:case for case in baseline['cases']}
    assert set(panel) <= set(cases)
    files = [R/name for name in ['prepare.py', 'run.py', 'independent.py', 'minimal.cpp', 'rule_api.cpp',
             'candidate.patch', 'libcandidate.dylib', 'librule.dylib', 'minimal', 'NOVELTY.json', 'BUILD.json', 'finish.py']]
    files += [C/name for name in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
                                 'W003-fast-dynamics/PLAN-FREEZE.json']]
    files += list(reports.values())
    files += [M/'parallel20d/CHARTER.md', M/'parallel20d/HARNESS-PREFLIGHT.md']
    files += list((candidate/'include/focus').glob('*.hpp'))
    files += [Path(baseline['library']), SOURCE/'tools/core_stream.cpp',
              Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            path = Path(cases[name][key])
            assert sha(path) == cases[name][key+'_sha256'], path
            files.append(path)
    for name in ['prepare.py', 'run.py', 'independent.py', 'finish.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(complete=True, scalar=0., nullable=None), allow_nan=False)
    pins = {str(path):sha(path) for path in files}
    pins.update(baseline['source_pins'])
    plan = dict(complete=True, worker='W079', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), baseline_commit=baseline['main_commit'],
        hypothesis='Original amplitude-domain attack plus zero-tail-preserving power release may improve fast/deep transition matching without retuning tau.',
        equations=dict(
            forcing='I=abs(original analysis MID)*original detectorScale, old=energy; original interpolated binary32 attack a and release r promoted to double.',
            rising='I>old: old+(I-old)*double(a), original arithmetic exactly.',
            zero='I==0: old+(I-old)*double(r), original arithmetic exactly; tested before equality.',
            equal='I==old: return old exactly.',
            positive_falling='0<I<old: r2=2*r-r*r in binary64, q=old*old+r2*(I*I-old*old), next=sqrt(max(0,q)).',
            physical='Ideal zero forcing decays sqrt((1-r)^2*old^2)=(1-r)*old, same original zero-release time; positive forcing changes program dependence.',
            initial='Existing reset energy=0, no additional state, original desiredSpeed invalidation.',
            fitted_parameters=0, alternatives=0),
        unchanged='All coefficient tables/interpolation/timeFactors/analysis, threshold/curve/gain laws, E056 shelf, master gain/Mix/limiter, controls/wrappers/version/state. No FIFO/delay/calibration/fit/resampling/reset/priming.',
        library=str(R/'libcandidate.dylib'), out=str(R/'science'), panel=panel, target_cases=targets,
        target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
        order=panel+[name for name in cases if name not in panel],
        gates=dict(target='Equal-case fast3 primary full ABS and RR at least1%lower with nonincreasing peak.',
                   regression='Immutable SCORER all strict/material RR+peak/clip counts under both conventions/panel and complete nested mean rules. Complete21 even after finite failure.',
                   conditional='Only if engineering, primary target and every21 panel gate passes, extend to all248. No alternate or model edits after outcomes.'),
        engineering=dict(before_waveforms='90digit Decimal independent convex-power formula plus recurrent state, domain/static/reset/actual-process matching,1/37/128/512 blocks, neutral+active onset/API0 at6rates.',
            coefficient_domain='Represented float a,r in[1e-7,.0125], release max current at8k approximately.0124222; nonzero scalar levels1e-140..1e100, normal square products.',
            numerical_budget='32*u*max(old,I), u=2^-53; release r<=.0125 gives q>=.975*old^2 and excludes cancellation. Fewer than10 roundings plus sqrt;32u is conservative propagated local budget. Recurrence nonexpansive on each branch, so sum local budgets. Unchanged rising/zero arithmetic and static points are separately bitexact.',
            limits='Minimal normal engineering; noARM/native387/extendedCPU/hardware afterreject.'),
        processing='Fresh core each stream; original raw128/event boundaries; every original window/alias/zero flag/clip sample; fixed source FPcontext and original alignment.',
        storage='Casewise memory; no candidate audio retained,4GiBguard,atmost2jobs.',
        permissions=dict(new_reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, subagents=0), pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)


if __name__ == '__main__':
    main()
