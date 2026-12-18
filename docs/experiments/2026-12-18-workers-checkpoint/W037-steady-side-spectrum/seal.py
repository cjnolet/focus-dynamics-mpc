"""Seal W037 scalar/source lane only after analysis and report writers close."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json

R = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    result = json.loads((R / 'RESULT.json').read_text())
    assert result['complete'] and result['reference_evaluated']
    assert (R / 'REPORT.md').exists()
    assert not (R / 'FINAL-PINS.json').exists()
    proposal = json.loads((R / 'ORACLE-PROPOSAL-FREEZE.json').read_text())
    execution = json.loads((R / 'REFERENCE-EXECUTION-FREEZE.json').read_text())
    external = proposal['pins'] | execution['pins'] | result['root_acquisition_pins']
    for p, expected in external.items():
        assert sha(p) == expected, p
    files = sorted(p for p in R.iterdir() if p.is_file())
    assert not any(p.is_dir() for p in R.iterdir())
    assert all(p.suffix in ('.py', '.md', '.json', '.stdout', '.stderr') for p in files)
    for p in files:
        if p.suffix == '.py':
            ast.parse(p.read_text(), filename=str(p))
        elif p.suffix == '.json':
            value = json.loads(p.read_text())
            json.dumps(value, allow_nan=False)
    value = dict(complete=True, worker='W037-steady-side-spectrum',
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_writers_closed_before_sealing=True, no_audio_arrays_or_dense_vectors_in_lane=True,
        source_model_and_reference_pins_reverified=True,
        lane_pins={str(p): sha(p) for p in files},
        external_pins=external)
    with (R / 'FINAL-PINS.json').open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
