"""Predeclared conditional checks; run only after every W046 functional gate."""
from pathlib import Path
import json
import os
import subprocess
import sys

R = Path(__file__).resolve().parent
B = R.parent
SDK = Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')

def dump(p, value):
    with p.open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def command(name, argv, env=None):
    p = subprocess.run([str(v) for v in argv], capture_output=True, text=True, env=env, timeout=1800)
    (R/(name+'.stdout')).write_text(p.stdout)
    (R/(name+'.stderr')).write_text(p.stderr)
    dump(R/(name+'-EXIT.json'), dict(argv=[str(v) for v in argv], returncode=p.returncode))
    assert p.returncode == 0, (name, p.stderr)
    return p.stdout

def run(plan):
    flags = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
             '-isystem', 'SDKROOT/usr/include/c++/v1',
             '-I'+str(SDK/'framework'), '-I'+str(R/'candidate/include')]
    engineering = []
    for name, extra in [('engineering', []), ('engineering-sanitized', ['-O1', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'])]:
        command('compile-'+name, flags+extra+[R/'engineering.cpp', '-o', R/name])
        env = os.environ.copy()
        env.update(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
        value = json.loads(command(name, [R/name], env))
        engineering.append(value)
    command('compile-new32', flags+[R/'acceptance.cpp', '-o', R/'new32'])
    endpoints = [json.loads(v) for v in command('new32-endpoints', [R/'new32', 'endpoints']).splitlines()]
    dump(R/'NEW32-ENDPOINTS-BEFORE-CLICKS.json', dict(cases=len(endpoints), before_clicks=True))
    rows = [json.loads(v) for v in command('new32-native', [R/'new32', 'native']).splitlines()]
    recent = []
    for row, endpoint in zip(rows, endpoints):
        assert row['id'] == endpoint['id']
        for j, a in enumerate(row['clicks']):
            reachable = endpoint['low'][j]['output_power'] <= a['past']['input_power'] <= endpoint['high'][j]['output_power']
            recent.append(dict(case=row['id'], click=j+1, reachable=reachable,
                error_db=a['past']['error_db'], passes=(not reachable) or abs(a['past']['error_db']) <= .1))
    new32_pass = len(rows) == 32 and all(v['passes'] for v in recent) and all(
        r['native_core_mismatches'] == 0 and r['native_core_max_error'] == 0 and r['latency'] == 0
        and all(a['only_output_changed'] and a['button_reset_zero'] and a['callbacks_exact'] for a in r['clicks']) for r in rows)
    dump(R/'NEW32-RESULT.json', dict(all_pass=new32_pass, recent=recent, future_retained_in_stdout=True))
    command('nonclick248', [sys.executable, B/'SCORER.py', '--plan', R/'NONCLICK-PLAN.json'])
    # SCORER emits scalar candidate hashes; compare to baseline array raw bytes.
    import hashlib
    import numpy as np
    scored = json.loads((R/'nonclick248/RESULT.json').read_text())
    checks = []
    for c in json.loads((B/'BASELINE.json').read_text())['cases']:
        value = json.loads(Path(scored['cases'][c['name']]['path']).read_text())
        baseline = np.load(c['baseline_output'], mmap_mode='r', allow_pickle=False)
        expected = hashlib.sha256(baseline.tobytes()).hexdigest()
        checks.append(dict(case=c['name'], bitexact=expected == value['output_raw_sha256']))
        del baseline
    nonclick_pass = len(checks) == 248 and all(c['bitexact'] for c in checks)
    dump(R/'NONCLICK-RESULT.json', dict(all248_bitexact=nonclick_pass, checks=checks))
    return dict(run=True, engineering=engineering, new32_pass=new32_pass, unused248=nonclick_pass,
                all_pass=new32_pass and nonclick_pass and all(v['all_pass'] for v in engineering))
