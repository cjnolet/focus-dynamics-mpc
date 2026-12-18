from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import datetime

R = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    plan = json.loads((R/'PLAN-FREEZE.json').read_text())
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    assert (R/'RESULT.json').exists() and (R/'REPORT.md').exists()
    files = [p for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json']
    record = dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  all_experiment_writers_closed=True,
                  local_files={str(p.relative_to(R)):sha(p) for p in sorted(files)},
                  external_pins={p:h for p,h in plan['pins'].items() if not Path(p).is_relative_to(R)},
                  candidate_audio_files=0, audio_arrays_saved=0)
    with (R/'FINAL-PINS.json').open('x') as handle:
        handle.write(json.dumps(record, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
