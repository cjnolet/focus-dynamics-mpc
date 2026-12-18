from pathlib import Path
import sys
sys.dont_write_bytecode = True
import json
import shutil
import subprocess

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R.parent))
from common import read, sha, dump
import SCORER
import independent


def main():
    plan = read(R/'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    assert shutil.disk_usage(R).free >= 4*1024**3
    numerical = independent.execute()
    dump(R/'INDEPENDENT-RECURRENCE.json', numerical)
    assert numerical['all_pass'], numerical
    result = subprocess.run([str(R/'minimal')], capture_output=True, text=True)
    (R/'minimal.stdout').write_text(result.stdout)
    (R/'minimal.stderr').write_text(result.stderr)
    minimal = json.loads(result.stdout)
    dump(R/'MINIMAL-ENGINEERING.json', minimal)
    assert result.returncode == 0 and minimal['all_pass'], minimal
    dump(R/'ENGINEERING-RESULT.json', dict(complete=True, all_pass=True, independent=numerical, minimal=minimal,
         engineering_precedes_scientific_waveforms=True, extended_native_ARM_UI_state_CPU_not_run=True))
    SCORER.execute(R/'PLAN-FREEZE.json')


if __name__ == '__main__':
    main()
