from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import difflib
import hashlib
import json
import shutil
import subprocess

R = Path(__file__).resolve().parent
B = R.parent
W = B / 'W005-quickmatch-quadratic'
S = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())


def dump(name, value):
    with (R/name).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    for p in [R/'prepare.py', R/'run.py']:
        ast.parse(p.read_text())
    json.dumps(dict(pass_value=True, finite_scalar=0.), allow_nan=False)
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=S, text=True).strip() == '24b2344c79671a05df915f083f3846def5ed91bc'
    old_plan = read(W/'PLAN-FREEZE.json')
    base = (S/'include/focus/dynamics.hpp').read_text()
    old = (W/'A1B1_E056_covariance/include/focus/dynamics.hpp').read_text()
    before = 'const double a=B>=0.?(q!=0.?C/q:0.):q/A;'
    after = 'const double a=!std::signbit(B)?(q!=0.?C/q:0.):q/A;'
    assert old.count(before) == 1
    new = old.replace(before, after)
    model_root = R/'candidate'
    shutil.copytree(W/'A1B1_E056_covariance/include', model_root/'include')
    (model_root/'include/focus/dynamics.hpp').write_text(new)
    for p in (S/'include').rglob('*.hpp'):
        if p.name != 'dynamics.hpp':
            assert sha(p) == sha(model_root/'include'/p.relative_to(S/'include'))
    for name, text, old_text, from_name in [
        ('candidate.patch', new, base, 'a/include/focus/dynamics.hpp'),
        ('branch-only.patch', new, old, 'a/W005/include/focus/dynamics.hpp')]:
        (R/name).write_text(''.join(difflib.unified_diff(old_text.splitlines(True), text.splitlines(True),
            fromfile=from_name, tofile='b/include/focus/dynamics.hpp')))
    for source, target in [('host.cpp', 'host.cpp'), ('engineering-additive.cpp', 'engineering.cpp'), ('decimal-fixtures.txt', 'decimal-fixtures.txt')]:
        shutil.copyfile(W/source, R/target)
    assert len((R/'decimal-fixtures.txt').read_text().splitlines()) == 675
    flags = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT',
             '-isystem', 'SDKROOT/usr/include/c++/v1']
    library = model_root/'library.dylib'
    commands = [('candidate', flags + ['-O3', '-dynamiclib', '-DQM_COVARIANCE=1', '-I'+str(model_root/'include'), str(R/'host.cpp'), '-o', str(library)])]
    for sanitize in [False, True]:
        name = 'engineering-sanitized' if sanitize else 'engineering'
        command = flags + ['-O1' if sanitize else '-O3', '-I'+str(model_root/'include'), str(R/'engineering.cpp'), '-o', str(R/name)]
        if sanitize:
            command += ['-fsanitize=address,undefined', '-fno-omit-frame-pointer']
        commands.append((name, command))
    commands.append(('branch-parity', flags + ['-O3', str(R/'branch-parity.cpp'), '-o', str(R/'branch-parity')]))
    builds = []
    for name, command in commands:
        result = subprocess.run(command, capture_output=True, text=True)
        (R/(name+'-compile.stdout')).write_text(result.stdout)
        (R/(name+'-compile.stderr')).write_text(result.stderr)
        builds.append(dict(name=name, argv=command, returncode=result.returncode))
        assert result.returncode == 0, result.stderr
    baseline_model = old_plan['models']['A1B0_E056_ratio']
    assert sha(baseline_model['library']) == baseline_model['library_sha256']
    for p in (S/'include').rglob('*.hpp'):
        assert sha(p) == sha(Path(baseline_model['source'])/'include'/p.relative_to(S/'include'))
    candidate_model = dict(source=str(model_root), library=str(library), library_sha256=sha(library))
    models = dict(A1B0_E056_ratio=baseline_model, A1B1_E056_covariance=candidate_model)
    dump('BUILD.json', dict(complete=True, commands=builds, models=models,
         fixture_rows=675, fixture_sha256=sha(R/'decimal-fixtures.txt'),
         fixture_exact_W005_copy=sha(R/'decimal-fixtures.txt') == sha(W/'decimal-fixtures.txt'),
         engineering_exact_W005_additive_copy=sha(R/'engineering.cpp') == sha(W/'engineering-additive.cpp')))
    baseline = read(B/'BASELINE.json')
    dump('NONCLICK-PLAN.json', dict(out=str(R/'nonclick248'), library=str(library),
         panel=baseline['default_panel'], target_cases=baseline['default_panel'],
         target=dict(min_absolute_rms_fraction=0., min_relative_rms_fraction=0.),
         diagnostic_full248=True, purpose='Conditional button-unused engineering: all248 exact E056 hashes; no independent sonic gain claim.',
         pins={str(library):sha(library)}))
    cases = old_plan['cases']
    assert len(cases) == 40
    pinned = [R/'prepare.py', R/'run.py', R/'host.cpp', R/'engineering.cpp', R/'branch-parity.cpp',
              R/'engineering', R/'engineering-sanitized', R/'branch-parity', R/'decimal-fixtures.txt',
              R/'BUILD.json', R/'candidate.patch', R/'branch-only.patch', R/'NONCLICK-PLAN.json',
              W/'PLAN-FREEZE.json', W/'prepare.py', W/'run.py', W/'ENGINEERING-RESULT.json',
              W/'FUNCTIONAL-RESULT.json', W/'REPORT.md', W/'CONTINUATION-READINESS.json',
              W/'SIGNED-ZERO-DIAGNOSIS.json', B/'BASELINE.json', B/'SCORER.py', B/'common.py',
              B.parent/'parallel20b/quickmatch-independent-review/CASES.json']
    pins = {str(p):sha(p) for p in pinned}
    for model in models.values():
        pins[model['library']] = sha(model['library'])
        for p in (Path(model['source'])/'include').rglob('*.hpp'):
            pins[str(p)] = sha(p)
    for c in cases:
        assert sha(c['input']) == c['input_sha256']
        pins[c['input']] = c['input_sha256']
    dump('PLAN-FREEZE.json', dict(complete=True, worker='W008', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         hypothesis='One signbit-consistent stable quadratic root branch repairs W005 negative-zero B at full wet without changing other solver/window behavior.',
         source_commit='24b2344c79671a05df915f083f3846def5ed91bc',
         exact_only_correction=dict(before=before, after=after),
         candidate_equations='Unchanged W005: A=m*m*Pwet;B=2*m*(1-m)*Cross;C=((1-m)^2-1)*Pdry;q=-.5*(B+copysign(sqrt(B*B-4*A*C),B));a=!signbit(B)?(q!=0?C/q:0):q/A;Output=clamp(20log10(a)-existingfloatAutoGain,-30,24).',
         unchanged='E056 shelf,300msEMA,current smoothedblend,all guards,all input/output/wet/cross statistics updates,makeup,reset,process arithmetic; no solver/window fallback.',
         prior_rejection_preserved='W005 original54/675 Decimal failures and scientific rejection stay immutable.',
         models=models, cases=cases,
         protocol=old_plan['protocol'], feasibility=old_plan['feasibility'],
         primary_gates=old_plan['primary_gates'],
         sequential_gates=['Normal AND ASan+UBSan: all675 exact Decimal fixtures <=8e-6dB;7 unchanged guards;3 partition-rate pairs;reset;zero process/click allocations;latency0.',
             'All fixture nonzeroB and positivezeroB root bit patterns unchanged versus W005; all54 negativezeroB rows select positive root.',
             'Only after engineering passes rerender all40 E056 constantOutput endpoints BEFORE all40 baseline/candidate click replays.',
             'Apply every unchanged W005 functional gate against E056;8 nonstationary diagnostics fully retained separately.',
             'Only after every prior gate passes evaluate248 unusedbutton exact outputhashes and common regression gates.'],
         no_Waves_or_plugin_loads=True, new_reference_calls=0, audio_arrays_saved=0,
         native387_ARM_state_UI_actual_IDX_button_and_fresh_acceptance='Root-owned and not performed by W008.', pins=pins))
    print('W008_FROZEN', sha(R/'PLAN-FREEZE.json'), flush=True)


if __name__ == '__main__':
    main()
