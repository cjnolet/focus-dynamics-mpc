"""Compile/run the frozen public source; retain scalar JSON and command logs only."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    plan = json.loads((ROOT / 'PLAN-FREEZE.json').read_text())
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    assert shutil.disk_usage(ROOT).free > 4 * 1024**3
    records = []
    for command in plan['commands']:
        started = datetime.datetime.now(datetime.timezone.utc).isoformat()
        environment = dict(os.environ)
        environment.update(command.get('environment', {}))
        result = subprocess.run(command['argv'], capture_output=True, text=True, env=environment)
        (ROOT / (command['name'] + '.stdout')).write_text(result.stdout)
        (ROOT / (command['name'] + '.stderr')).write_text(result.stderr)
        record = dict(name=command['name'], argv=command['argv'], returncode=result.returncode,
                      started_utc=started, ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        records.append(record)
        dump(ROOT / 'EXECUTION.json', records)
        print(command['name'], result.returncode, flush=True)
        assert result.returncode == command['expected_exit'], record
        if command.get('public_json'):
            value = json.loads(result.stdout)
            # Parse with the standard library and reserialize with nonfinite rejection.
            dump(ROOT / (command['name'] + '.json'), value)
            assert value['recent_checks'] == 72 and len(value['cases']) == 24
            if command['name'] == 'baseline':
                assert not value['all_pass'] and value['recent_failures'] > 0
            else:
                assert value['all_pass'] and value['recent_failures'] == 0
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    print('COMPLETE', flush=True)

if __name__ == '__main__':
    main()
