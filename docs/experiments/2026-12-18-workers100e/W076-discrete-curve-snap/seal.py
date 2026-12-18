"""Verify frozen inputs, then seal this completed scalar-only diagnostic."""
from pathlib import Path
import ast
import hashlib
import json

R = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def reject_constant(value):
    raise ValueError(value)


plan = json.loads((R / "PLAN-FREEZE.json").read_text(), parse_constant=reject_constant)
for path, digest in plan["pins"].items():
    assert sha(path) == digest, path
for p in R.glob("*.py"):
    ast.parse(p.read_text())
for p in R.glob("*.json"):
    json.loads(p.read_text(), parse_constant=reject_constant)
paths = sorted(p for p in R.iterdir() if p.is_file())
assert not (R / "FINAL-PINS.json").exists()
assert not any(p.suffix in {".npy", ".f64", ".wav", ".dylib"} for p in paths)
result = {"complete": True, "worker": "W076", "all_frozen_inputs_unchanged": True,
          "all_json_strict": True, "all_python_syntax_valid": True,
          "files": {str(p): {"sha256": sha(p), "bytes": p.stat().st_size} for p in paths},
          "frozen_inputs": plan["pins"], "no_candidate_audio_or_library_created": True}
with (R / "FINAL-PINS.json").open("x") as stream:
    stream.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
