from pathlib import Path
import ast, datetime, hashlib, json, subprocess

R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert not (R / 'science').exists()
    original = (R / 'minimal.cpp').read_text()
    source = original.replace('double maxResponseError=0.,maxFirstError=0.;',
        'double maxResponseError=0.,maxFirstError=0.,maxMixRecurrenceError=0.;')
    before = 'failures+=active.mixBlend!=expectedM||bypassed.mixBlend!=expectedM||bypassed.blend!=expectedQ;'
    after = '''const double recurrenceError=std::max(std::abs(active.mixBlend-expectedM),std::abs(bypassed.mixBlend-expectedM));
                maxMixRecurrenceError=std::max(maxMixRecurrenceError,recurrenceError);
                // Two independently optimized bounded binary64 recurrences:
                // per-update difference <= 8 epsilon, nonexpansive propagation.
                const double recurrenceBound=8.*std::numeric_limits<double>::epsilon()*double(n+1);
                failures+=recurrenceError>recurrenceBound||active.mixBlend!=bypassed.mixBlend||bypassed.blend!=expectedQ;'''
    assert source.count(before) == 1
    source = source.replace(before, after)
    source = source.replace('<<",\\\"reset_replays\\\":"<<resets',
        '<<",\\\"max_independent_Mix_recurrence_error\\\":"<<maxMixRecurrenceError\n        <<",\\\"reset_replays\\\":"<<resets')
    (R / 'minimal-v2.cpp').write_text(source)
    source = (R / 'run.py').read_text().replace("str(R / 'minimal')", "str(R / 'minimal-v2')")
    source = source.replace("R / 'minimal.stdout'", "R / 'minimal-v2.stdout'")
    source = source.replace("R / 'minimal.stderr'", "R / 'minimal-v2.stderr'")
    source = source.replace("assert q.returncode == 0, q.stdout + q.stderr", "assert q.returncode == 0, q.stdout + q.stderr")
    source = source.replace("engineering = json.loads(q.stdout)", "engineering = json.loads(q.stdout)\n    engineering['original_exact_recurrence_assertion_failures']=796\n    engineering['additive_harness_correction']='ENGINEERING-CORRECTION-FREEZE.json'")
    source = source.replace("plan = read(R / 'PLAN-FREEZE.json')", "plan = read(R / 'PLAN-FREEZE.json')\n    correction = read(R / 'ENGINEERING-CORRECTION-FREEZE.json')\n    for p,h in correction['pins'].items():\n        assert sha(p)==h,p")
    (R / 'run-v2.py').write_text(source)
    source = (R / 'finalize.py').read_text()
    source = source.replace('scientific_failure=not eligible, setup_failure=False,',
        "scientific_failure=not eligible, setup_failure=False,\n        setup_correction='Original independent Mix recurrence uint64-exact predicate failed796times at max5.55e-17; corrected bound8*epsilon*(n+1) is conservative for two bounded nonexpansive independently optimized binary64 recurrences. Original failed executable/logs retained; candidate and all science gates unchanged.',")
    source = source.replace("'PLAN-FREEZE.json pinned", "'PLAN-FREEZE.json pinned")
    source = source.replace("'Only this assigned lane was written.",
        "'The original engineering stopped before scientific scoring on796 exact independent Mix recurrence comparisons (maximum5.55e-17). Additive ENGINEERING-CORRECTION-FREEZE.json replaces only that inappropriate independent binary64 bit-equality predicate with8*epsilon*(sampleIndex+1), derived by bounding each independent bounded-state update and nonexpansive error propagation. Direct active-versus-Bypass Mix/raw detector/band/shelf/history identity and independent Bypass recurrence equality remain exact. The original failure is retained; candidate/source/equations and all scientific gates are unchanged.', '',\n        'Only this assigned lane was written.")
    (R / 'finalize-v2.py').write_text(source)
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
        '-isystem', 'SDKROOT/usr/include/c++/v1', '-I'+str(R / 'candidate/include'),
        str(R / 'minimal-v2.cpp'), '-o', str(R / 'minimal-v2')]
    q = subprocess.run(flags, capture_output=True, text=True)
    (R / 'minimal-v2-compile.stdout').write_text(q.stdout)
    (R / 'minimal-v2-compile.stderr').write_text(q.stderr)
    assert q.returncode == 0, q.stderr
    for name in ['correct_engineering.py', 'run-v2.py', 'finalize-v2.py']:
        ast.parse((R / name).read_text())
    pins = [R / p for p in ['PLAN-FREEZE.json', 'minimal.cpp', 'minimal', 'minimal.stdout', 'minimal.stderr', 'run.py', 'run.stdout', 'run.stderr',
        'minimal-diagnose.cpp', 'minimal-diagnose', 'diagnose.stdout', 'diagnose.stderr',
        'minimal-diagnose-v2.cpp', 'minimal-diagnose-v2', 'diagnose-v2.stdout', 'diagnose-v2.stderr',
        'correct_engineering.py', 'minimal-v2.cpp', 'minimal-v2', 'run-v2.py', 'finalize-v2.py', 'candidate.patch', 'libcandidate.dylib']]
    freeze = dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        scientific_outputs_before_correction=False, candidate_source_library_equations_unchanged=True,
        original_failure=dict(assertion_line=100, instances=796, active_Mix_and_bypass_Mix_flags_each=796,
            max_independent_Mix_error=5.551115123125783e-17, independent_Bypass_errors=0,
            max_independent_Bypass_error=0., all_other_original_assertion_failures=0),
        correction='Only independent Mix recurrence comparison gets conservative bound8*epsilon*(n+1). Exact equality between active and Bypass internal Mix, detector, band and full filter coefficients/histories remains unchanged, as does exact independent q recurrence. No candidate or scientific gate edits.',
        bound_derivation='States/targets/coefficient in[0,1]; difference before rounding propagates with |1-k|<=1. Each independent double subtract/multiply/add update incurs <=3epsilon absolute with target conversion budget<=epsilon. Two implementations differ by<=8epsilon per update; accumulated after n+1 steps<=8epsilon*(n+1). FMA only reduces local arithmetic operations. No observed-error fitted tolerance.',
        pins={str(p):sha(p) for p in pins})
    with (R / 'ENGINEERING-CORRECTION-FREEZE.json').open('x') as f:
        f.write(json.dumps(freeze, indent=2, allow_nan=False)+'\n')
    print('CORRECTION_FROZEN', sha(R / 'ENGINEERING-CORRECTION-FREEZE.json'), flush=True)

if __name__ == '__main__':
    main()
