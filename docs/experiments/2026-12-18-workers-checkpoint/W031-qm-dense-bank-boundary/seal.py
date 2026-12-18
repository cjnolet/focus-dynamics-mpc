from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json

R = Path(__file__).resolve().parent
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()

def strict(path):
    def invalid(value):
        raise ValueError('Non-JSON numeric constant '+value)
    return json.loads(Path(path).read_text(), parse_constant=invalid)

def main():
    assert not (R/'FINAL-PINS.json').exists()
    plan, result, audit = [strict(R/name) for name in ['PLAN-FREEZE.json', 'RESULT.json', 'INDEPENDENT-SCALAR-AUDIT.json']]
    assert result['complete'] and audit['all_pass']
    assert result['development_eligible_recent_objective']
    assert not result['development_eligible'] and not result['true_acceptance']
    assert strict(R/'TEMPORARY-CLEANUP.json')['all_pass']
    for path, expected in plan['pins'].items():
        assert sha(path) == expected, path
    files, json_count, python_count = {}, 0, 0
    for path in sorted(R.rglob('*')):
        if not path.is_file():
            continue
        if path.suffix == '.json':
            strict(path)
            json_count += 1
        if path.suffix == '.py':
            ast.parse(path.read_text())
            python_count += 1
        assert path.suffix.lower() not in ['.npy', '.f32', '.f64', '.wav', '.aif', '.aiff', '.flac', '.mp3']
        files[str(path.relative_to(R))] = dict(sha256=sha(path), bytes=path.stat().st_size)
    value = dict(complete=True, worker='W031',
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_scientific_and_audit_writers_closed=True,
        verdict=result['verdict'], source_promotion=False,
        new_model_count=1, plan_sha256=sha(R/'PLAN-FREEZE.json'),
        result_sha256=sha(R/'RESULT.json'), report_sha256=sha(R/'REPORT.md'),
        candidate_header_sha256=sha(R/'candidate/include/focus/dynamics.hpp'),
        candidate_library_sha256=sha(R/'candidate/library.dylib'),
        independent_scalar_audit_sha256=sha(R/'INDEPENDENT-SCALAR-AUDIT.json'),
        all_frozen_pins_rechecked=True, strict_JSON_files=json_count,
        parsed_Python_files=python_count, file_count=len(files), files=files)
    with (R/'FINAL-PINS.json').open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False)+'\n')
    print(sha(R/'FINAL-PINS.json'))

if __name__ == '__main__':
    main()
