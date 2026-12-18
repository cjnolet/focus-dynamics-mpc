from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import subprocess
import shutil

R = Path(__file__).resolve().parent
assert shutil.disk_usage(R).free >= 4 * 1024**3
ast.parse(Path(__file__).read_text())
names = ['core', 'controls', 'stability', 'latch-engineering', 'core-sanitized', 'controls-sanitized', 'stability-sanitized', 'latch-engineering-sanitized']
dump(R / 'ENGINEERING-EXECUTION-FREEZE.json', dict(complete=True,
    runner_sha256=sha(__file__), candidate_freeze_sha256=sha(R / 'CANDIDATE-FREEZE.json'),
    build_pins=read(R / 'CANDIDATE-BUILDS.json')['artifacts'], tests=names))
rows = []
for name in names:
    result = subprocess.run([str(R / name)], capture_output=True, text=True, timeout=120)
    (R / (name + '.run.stdout')).write_text(result.stdout)
    (R / (name + '.run.stderr')).write_text(result.stderr)
    rows.append(dict(name=name, returncode=result.returncode, pass_gate=result.returncode == 0, sha256=sha(R / name)))
    print(name, result.returncode, flush=True)
dump(R / 'ENGINEERING-RESULT.json', dict(complete=True, tests=rows, pass_gate=all(x['pass_gate'] for x in rows)))
