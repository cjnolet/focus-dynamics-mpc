from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import time

LANE = Path(__file__).resolve().parent
SOURCE = LANE / 'source'
SDK = 'PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk'
MAIN = 'PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc'
PYTHON = 'PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python'
CMAKE = '/Applications/CLion.app/Contents/bin/cmake/mac/aarch64/bin/cmake'
CTEST = '/Applications/CLion.app/Contents/bin/cmake/mac/aarch64/bin/ctest'
MACSDK = 'SDKROOT'
flags = '-isystem ' + MACSDK + '/usr/include/c++/v1'
rows = []
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', ASAN_OPTIONS='detect_leaks=0:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
commands = []
for name, extra in [('normal', ''), ('asan-ubsan', ' -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer')]:
    build = LANE / ('build-' + name)
    commands.append((name + '-configure', [CMAKE, '-S', str(SOURCE), '-B', str(build),
                    '-DCMAKE_CXX_COMPILER=/usr/bin/clang++', '-DCMAKE_OSX_SYSROOT=' + MACSDK,
                    '-DFOCUS_MPC_SDK_DIR=' + SDK, '-DCMAKE_CXX_FLAGS=' + flags + extra]))
    if name == 'normal':
        commands.append((name + '-build', [CMAKE, '--build', str(build), '-j2']))
        commands.append((name + '-ctest', [CTEST, '--test-dir', str(build), '--output-on-failure', '-E', '^focus_audio_hygiene$']))
    else:
        commands.append((name + '-build', [CMAKE, '--build', str(build), '-j2', '--target', 'focus_quickmatch_notifications_test']))
        commands.append((name + '-test', [str(build / 'focus_quickmatch_notifications_test')]))
commands += [('original-repo-hygiene', [PYTHON, MAIN + '/tools/check_no_audio.py', '--repo', MAIN]),
             ('unchanged-ui-tests', [PYTHON, '-m', 'unittest', 'discover', '-s', MAIN + '/tests', '-p', 'test_onepage_skin.py'])]
freeze = dict(commands=[dict(name=n, argv=a) for n, a in commands], env_overrides={k: env[k] for k in ['PYTHONDONTWRITEBYTECODE', 'ASAN_OPTIONS', 'UBSAN_OPTIONS']},
              script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              hygiene_note='Source-only archive has no Git index; exclude that CTest and explicitly run same unchanged hygiene tool against the original read-only tracked main.',
              ui_note='UI assets are unchanged and not copied; run seven existing one-page UI tests read-only against original source.')
(LANE / 'EXECUTION-FREEZE.json').write_text(json.dumps(freeze, indent=2, allow_nan=False) + '\n')
for name, argv in commands:
    assert shutil.disk_usage(LANE).free >= 4 * 1024**3
    started = time.monotonic()
    with (LANE / (name + '.stdout')).open('w') as out, (LANE / (name + '.stderr')).open('w') as err:
        result = subprocess.run(argv, cwd=LANE, env=env, stdout=out, stderr=err, timeout=240)
    row = dict(name=name, argv=argv, returncode=result.returncode, seconds=time.monotonic()-started)
    rows.append(row)
    (LANE / 'EXECUTION.json').write_text(json.dumps(dict(rows=rows), indent=2, allow_nan=False) + '\n')
    print(name, result.returncode, flush=True)
    if result.returncode:
        raise SystemExit('Retained failed step: ' + name)
