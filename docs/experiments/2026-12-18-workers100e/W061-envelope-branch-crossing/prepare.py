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
C = R.parent
M = C.parent
sys.path.insert(0, str(C))
from common import SOURCE, read, sha, dump

COMPILER = ['clang++', '-std=c++17', '-O3', '-isysroot',
            'SDKROOT', '-isystem',
            'SDKROOT/usr/include/c++/v1']


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    assert sha(baseline['library']) == baseline['library_sha256']
    candidate = R/'candidate'
    candidate.mkdir()
    shutil.copytree(SOURCE/'include', candidate/'include')
    shutil.copyfile(R/'envelope_branch.hpp', candidate/'include/focus/envelope_branch.hpp')
    header = candidate/'include/focus/dynamics.hpp'
    original = header.read_text()
    current = original
    replacements = [
        ('#include "live_shelf.hpp"', '#include "live_shelf.hpp"\n#include "envelope_branch.hpp"'),
        ('energy={};reduction={};', 'energy={};detectorPreviousAbs={};reduction={};'),
        ('                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);',
         '                energy[b]=live::BranchEnvelope::update(old,detectorPreviousAbs[b],instantaneous,detectorAttack[b],detectorRelease[b]);\n                detectorPreviousAbs[b]=instantaneous;'),
        ('            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);',
         '            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);\n            detectorAttack[b]=live::BranchEnvelope::make(double(attackCoeff[b]));\n            detectorRelease[b]=live::BranchEnvelope::make(double(releaseCoeff[b]));'),
        ('    std::array<double,bands> energy{};',
         '    std::array<double,bands> energy{},detectorPreviousAbs{};\n    std::array<live::BranchEnvelope::Coeff,bands> detectorAttack{},detectorRelease{};')]
    for before, after in replacements:
        assert current.count(before) == 1, before
        current = current.replace(before, after)
    header.write_text(current)
    for path in (SOURCE/'include/focus').glob('*.hpp'):
        if path.name != 'dynamics.hpp':
            assert sha(path) == sha(candidate/'include/focus'/path.name)
    patch = ''.join(difflib.unified_diff(original.splitlines(True), current.splitlines(True),
                                        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
    patch += ''.join(difflib.unified_diff([], (R/'envelope_branch.hpp').read_text().splitlines(True),
                                         fromfile='/dev/null', tofile='b/include/focus/envelope_branch.hpp'))
    (R/'candidate.patch').write_text(patch)
    prior = M/'parallel20d/14-detector-integration'
    prior_preparation = (prior/'prepare.py').read_text()
    assert 'instantaneous>old?detectorAttack[b]:detectorRelease[b]' in prior_preparation
    assert 'crossing=' not in prior_preparation
    novelty = dict(complete=True, prior_E066='Exact ABS-endpoint FOH, current endpoint chooses one branch for entire interval.',
                   prior_E069='Allows signed forcing to cross zero, but envelope branch still fixed; different event.',
                   new_model='ODE branch is determined by u(t)-E(t); exact event root and opposite tau on remaining interval. Previous ABS vs envelope sets initial branch.',
                   no_semantically_matching_prior_model_found=True,
                   reviewed_reports=[str(prior/'REPORT.md'), str(C/'W003-fast-dynamics/REPORT.md'), str(C/'W025-common-envelope-time-scale/REPORT.md'), str(C/'W045-detector-envelope-ripple-filter/REPORT.md')],
                   exact_prior_source_pin=sha(prior/'prepare.py'),
                   candidate_dynamics_sha256=sha(header), helper_sha256=sha(R/'envelope_branch.hpp'))
    dump(R/'NOVELTY.json', novelty)
    builds = [('candidate', COMPILER+['-dynamiclib', '-I'+str(candidate/'include'), str(SOURCE/'tools/core_stream.cpp'), '-o', str(R/'libcandidate.dylib')]),
              ('rule', COMPILER+['-dynamiclib', str(R/'rule_api.cpp'), '-o', str(R/'librule.dylib')]),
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
    files = [R/p for p in ['prepare.py', 'run.py', 'independent.py', 'minimal.cpp', 'rule_api.cpp',
                          'envelope_branch.hpp', 'candidate.patch', 'libcandidate.dylib', 'librule.dylib', 'minimal',
                          'NOVELTY.json', 'BUILD.json', 'seal.py']]
    files += [C/p for p in ['BASELINE.json', 'common.py', 'SCORER.py', 'CHARTER.md', 'DISPATCH-NOTES.md',
                           'W003-fast-dynamics/PLAN-FREEZE.json', 'W003-fast-dynamics/REPORT.md',
                           'W025-common-envelope-time-scale/REPORT.md', 'W045-detector-envelope-ripple-filter/REPORT.md']]
    files += [M/p for p in ['parallel20d/CHARTER.md', 'parallel20d/HARNESS-PREFLIGHT.md',
                           'parallel20d/14-detector-integration/REPORT.md', 'parallel20d/14-detector-integration/prepare.py']]
    files += list((candidate/'include/focus').glob('*.hpp'))
    files += [Path(baseline['library']), SOURCE/'tools/core_stream.cpp',
              Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for name in panel:
        for key in ['input', 'reference', 'baseline_output']:
            path = Path(cases[name][key])
            assert sha(path) == cases[name][key+'_sha256'], path
            files.append(path)
    for name in ['prepare.py', 'run.py', 'independent.py', 'seal.py']:
        ast.parse((R/name).read_text())
    json.dumps(dict(complete=True, scalar=0., nullable=None), allow_nan=False)
    dump(R/'PREFLIGHT-NOTE.json', dict(complete=True, scientific_outputs_before_freeze=0,
         metadata_only_failures=['Initial inspection requested nonexistent envelope.hpp; source is inline in dynamics.hpp.',
                                 'Initial W003 report pathname was incorrect; actual W003-fast-dynamics report read.',
                                 'A broad prior-report rg included archived copies and exceeded output budget; replaced with report-only filtered scan.'],
         model_or_gate_changes=0))
    files.append(R/'PREFLIGHT-NOTE.json')
    pins = {str(path):sha(path) for path in files}
    pins.update(baseline['source_pins'])
    plan = dict(complete=True, worker='W061', experiment_count=1,
                created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                baseline_commit=baseline['main_commit'],
                hypothesis='Exact within-sample attack/release branch changes under causal linear ABS forcing may improve fast/deep transition matching beyond branch-frozen integration.',
                equations=dict(time='Normalized sample interval s in[0,1], dt=1/sr; tauSamples=-1/log1p(-c) equals physical tau/dt.',
                    forcing='u(s)=prevAbs+(currentAbs-prevAbs)*s; v=currentAbs-prevAbs; r0=prevAbs-Eold.',
                    ode='dE/ds=(u-E)/tauBranch; attack if r>=0 else release. Same represented binary32 c as current tables/interpolation.',
                    residual='r(s)=v*tau+(r0-v*tau)*exp(-s/tau).',
                    crossing='If r0>=0 & v<0 or r0<0 & v>0, tc=tau*log1p(-r0/(v*tau)), algebraically -tau*ln(-v*tau/(r0-v*tau)). If0<=tc<1, Ec=u(tc); integrate remaining1-tc from r=0 with opposite tau.',
                    segment='E(h)=Eold+(u0-Eold)*[-expm1(-h/tau)]+v*h*[1+expm1(-h/tau)/(h/tau)]. Ramp weight uses fixed sixth-order Taylor for x<1e-3, truncation below binary64 rounding in domain.',
                    edge_cases='v0: constant forcing, no crossing; r00 and v<0: immediate release for full interval; r00 and v>=0: attack; tc1: no second segment needed. Linear nonnegative endpoints allow at most one branch crossing. No clamps or heuristic tolerances in candidate.',
                    reset='prevAbs=0, energy=0, existing desiredSpeed invalidation preserved; cached tau recomputed only when represented Speed coefficients change.',
                    fitted_parameters=0, alternatives=0),
                unchanged='Detector amplitude/analysis/timeFactor/coefftables/Speed interpolation, Threshold and gain laws, controls, E056 shelves, Mix/AutoGain/Output/limiter, wrappers/version/state. Only detector recurrence/history and derived coefficient caches change. No audio FIFO, gain/time/phase fit, resampling, priming or new resets.',
                library=str(R/'libcandidate.dylib'), out=str(R/'science'),
                panel=panel, target_cases=targets,
                target=dict(min_absolute_rms_fraction=.01, min_relative_rms_fraction=.01), diagnostic_full248=False,
                order=panel+[name for name in cases if name not in panel],
                gates=dict(target='Equal-case full fast3 ABS and RR improve at least1%; mean peak nonincreasing.',
                           regression='All original strict, material RR/peak, both unexpected clip counts, panel and complete nested mean rules unchanged in immutable SCORER.py. Complete21 even if finite waveform gates fail.',
                           conditional='All248 only if engineering, primary target and every fixed-panel regression gate pass. No altered candidate or fallback after outcomes.'),
                engineering=dict(before_waveforms='Independent70-digit Decimal residual/bisection plus8 numerical RK4 ODE cases; C++ finite/nonnegative/convex-domain, constant forcing, actualcore finite detector state/reset/block/onset/API checks.',
                                 limits='Minimal normal engineering only. No extendedARM/native387/UI/state/CPU or fresh vendor loads after reject. Root owns acceptance.'),
                baseline='Pinned currentE056 library/source and saved original arrays/scalars; no stale f0 predictions.',
                processing='Fresh core each stream, original raw128 calls shortened only at original bounds; original fixed alignment/all windows and samples retained; nominal CAPI same FP context as baseline.',
                storage='One input/reference/candidate stream in memory; candidate discarded immediately after scalar scores. No candidate audio saved.',
                permissions=dict(new_reference_calls=0, Git_mutations=0, production_edits=0, device_actions=0, subagents=0),
                pins=pins)
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), 'panel', len(panel), 'targets', len(targets), flush=True)


if __name__ == '__main__':
    main()
