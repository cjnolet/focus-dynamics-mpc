from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import shutil
import subprocess

R = Path(__file__).resolve().parent
assert shutil.disk_usage(R).free >= 4 * 1024**3
ast.parse(Path(__file__).read_text())
names = ['core', 'controls', 'stability', 'routing-formula',
    'core-sanitized', 'controls-sanitized', 'stability-sanitized', 'routing-formula-sanitized']
builds = read(R / 'CANDIDATE-BUILDS.json')['artifacts']
for n, h in builds.items():
    assert sha(R / n) == h, n
dump(R / 'ENGINEERING-EXECUTION-FREEZE.json', dict(complete=True,
    runner_sha256=sha(__file__), candidate_freeze_sha256=sha(R / 'CANDIDATE-FREEZE.json'),
    build_pins=builds, tests=names, independent_formula_tolerance=1e-6))
rows = []
for name in names:
    result = subprocess.run([str(R / name)], capture_output=True, text=True, timeout=180)
    (R / (name + '.run.stdout')).write_text(result.stdout)
    (R / (name + '.run.stderr')).write_text(result.stderr)
    row = dict(name=name, returncode=result.returncode, pass_gate=result.returncode == 0, sha256=sha(R / name))
    if name.startswith('routing-formula'):
        row['observations'] = json.loads(result.stdout)
    rows.append(row)
    print(name, result.returncode, flush=True)
dump(R / 'ENGINEERING-RESULT.json', dict(complete=True, tests=rows, pass_gate=all(x['pass_gate'] for x in rows)))
