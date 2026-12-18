from pathlib import Path
import concurrent.futures, datetime, hashlib, importlib.util, json, os, shutil, subprocess, sys, traceback
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
B = R.parent
W57 = B / 'W057-qm-unused-loss-optimization'
SDK = Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
def dump(path, value):
    with Path(path).open('x') as out:
        out.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
commands = []
def command(name, argv, expected=0, env=None):
    assert shutil.disk_usage(R).free > 4 * 1024**3
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (R / (name + '.stdout')).open('x') as out, (R / (name + '.stderr')).open('x') as err:
        result = subprocess.run([str(a) for a in argv], stdout=out, stderr=err, env=env, timeout=2400)
    row = dict(name=name, argv=[str(a) for a in argv], returncode=result.returncode, expected=expected,
               started_utc=start, ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    dump(R / (name + '-EXIT.json'), row)
    commands.append(row)
    print('COMPLETE', name, result.returncode, flush=True)
    assert result.returncode == expected, row
    return (R / (name + '.stdout')).read_text()
def verify(plan):
    for path, expected in plan['pins'].items():
        assert sha(path) == expected, path
def parallel(jobs):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(command, *args) for args in jobs]
        return [future.result() for future in futures]
def main():
    plan = read(R / 'PLAN-FREEZE.json')
    verify(plan)
    dump(R / 'EXECUTION.json', dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), plan_sha256=sha(R / 'PLAN-FREEZE.json')))
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
             '-isystem', 'SDKROOT/usr/include/c++/v1',
             '-I' + str(SDK / 'framework'), '-I' + str(R / 'source/include')]
    environment = dict(os.environ, ASAN_OPTIONS='detect_leaks=0:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1', PYTHONDONTWRITEBYTECODE='1')
    targets = [('notifications', R / 'source/tests/quickmatch_notifications.cpp'), ('focused', R / 'focused_neutral.cpp'),
               ('engineering', R / 'engineering.cpp'), ('public', R / 'source/tests/live_quickmatch.cpp')]
    for name, source in targets:
        for suffix, extra in [('', []), ('-sanitized', ['-fsanitize=address,undefined', '-fno-omit-frame-pointer'])]:
            command('compile-' + name + suffix, flags + extra + [source, '-o', R / (name + suffix)])
    originalFlags = [('-I' + str(W57 / 'source/include')) if value == '-I' + str(R / 'source/include') else value for value in flags]
    command('compile-original-focused', originalFlags + [R / 'focused_neutral.cpp', '-o', R / 'original-focused'])
    command('compile-candidate', flags + ['-dynamiclib', '-DQM_COVARIANCE=1', R / 'host.cpp', '-o', R / 'candidate.dylib'])
    command('compile-native32', flags + [R / 'acceptance.cpp', '-o', R / 'native32'])
    command('compile-native75', flags + [R / 'native75.cpp', '-o', R / 'native75'])
    command('compile-native-module', flags + ['-dynamiclib', R / 'source/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp', '-o', R / 'native.dylib'])
    outputs = [R / (name + suffix) for name, _ in targets for suffix in ['', '-sanitized']]
    outputs += [R / name for name in ['original-focused', 'candidate.dylib', 'native32', 'native75', 'native.dylib']]
    dump(R / 'BUILD-FREEZE.json', dict(before_any_candidate_output=True, pins={str(p): sha(p) for p in outputs}, commands=commands.copy()))
    command('original-focused', [R / 'original-focused'], 1, environment)
    for name in ['notifications', 'focused', 'engineering']:
        parallel([(name + suffix, [R / (name + suffix)], 0, environment) for suffix in ['', '-sanitized']])
    public = [json.loads(text) for text in parallel([('public' + suffix, [R / ('public' + suffix)], 0, environment) for suffix in ['', '-sanitized']])]
    assert public[0] == public[1] == read(B / 'W058-qm-public-history-regression/candidate.json')
    dump(R / 'PUBLIC-EXACT.json', dict(all_pass=True, normal_sanitized_saved_W058_exact=True, recent_checks=public[0]['recent_checks']))
    # Native endpoint completion still precedes the native click run. The
    # independent W046 command/history replay runs as the second job.
    parallel([('W046-panels', [sys.executable, R / 'run_panels.py'], 0, environment),
              ('new32-endpoints', [R / 'native32', 'endpoints'], 0, environment)])
    parallel([('new32-native', [R / 'native32', 'native'], 0, environment),
              ('native75', [R / 'native75', R / 'native.dylib'], 0, environment)])
    def lineRows(path):
        return [json.loads(line) for line in Path(path).read_text().splitlines()]
    endpointsExact = lineRows(R / 'new32-endpoints.stdout') == lineRows(W57 / 'new32-endpoints.stdout')
    native32Exact = lineRows(R / 'new32-native.stdout') == lineRows(W57 / 'new32-native.stdout')
    native75Exact = read(R / 'native75.stdout') == read(W57 / 'native75-candidate.stdout')
    native = read(R / 'native75.stdout')
    assert endpointsExact and native32Exact and native75Exact
    verify(plan)
    result = dict(worker='W063', complete=True, setup_failure=False, development_eligible=True, true_acceptance=False,
        verdict='QUALIFIED_MINIMAL_NEUTRAL_NOOP_ROOT_REVIEW', candidate_sha256=sha(R / 'source/include/focus/dynamics.hpp'),
        original_actual_SDK_failure_preserved=True, W052_notification_include_setup_error_preserved=True,
        original32_actual_SDK_normal_sanitized_pass=True, focused_normal_sanitized=read(R / 'focused.stdout'),
        focused_original_W057_detected=True, engineering_normal_sanitized=[read(R / (name + '.stdout')) for name in ['engineering', 'engineering-sanitized']],
        W058_public_normal_sanitized_saved_exact=True, W046_panel=read(R / 'W046-PANELS.json'),
        W052_endpoints32_exact=endpointsExact, W052_native32_exact=native32Exact,
        W057_native75_exact=native75Exact, native75_cases=native['case_count'],
        native75_compared_channel_samples=sum(case['compared_channel_samples'] for case in native['cases']),
        unused248_run=False, unused248_reason=plan['unused248'],
        no_audio_arrays_or_files_written=True, no_production_Git_device_Waves_changes=True,
        all_plan_pins_unchanged=True, commands=sorted(commands, key=lambda row: row['started_utc']),
        limits=plan['limits'])
    dump(R / 'RESULT.json', result)
    dump(R / 'FINAL-PINS.json', dict(complete=True, closed_writers=True, pins={str(p): sha(p) for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json'}))
    print('W063 DONE QUALIFIED', flush=True)
if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        dump(R / 'EXECUTION-ERROR.json', dict(error=repr(error), traceback=traceback.format_exc(), commands=commands))
        raise
