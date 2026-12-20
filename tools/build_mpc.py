#!/usr/bin/env python3
"""Build FOCUS with its reviewed floating-point recipe and an external MPC SDK."""
import argparse
import importlib.util
from pathlib import Path
import sys

FP_FLAGS = ("-fno-fast-math", "-ffp-contract=off", "-fdenormal-fp-math=ieee")

def build(sdk, project, sdk_args):
    source = Path(sdk).resolve() / "tools/build.py"
    spec = importlib.util.spec_from_file_location("focus_external_mpc_builder", source)
    if spec is None or spec.loader is None:
        raise ValueError("external MPC SDK build.py is unavailable")
    module = importlib.util.module_from_spec(spec)
    previous_bytecode_policy = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_bytecode_policy
    flags = getattr(module, "COMMON_FLAGS", None)
    if not isinstance(flags, list) or not all(isinstance(f, str) for f in flags) or not callable(getattr(module, "main", None)):
        raise ValueError("MPC SDK build interface changed; review the FOCUS build recipe")
    if "-ffast-math" in flags or "-Ofast" in flags:
        raise ValueError("SDK flags conflict with the reviewed FOCUS floating-point recipe")
    # Only this loaded module changes. The SDK checkout and environment stay intact.
    module.COMMON_FLAGS = flags + list(FP_FLAGS)
    print("FOCUS native/ARM flags: " + " ".join(FP_FLAGS), flush=True)
    return module.main([str(Path(project).resolve()), *sdk_args])

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1] / "mpc/plugins/FOCUS Dynamics")
    args, remaining = parser.parse_known_args(argv)
    return build(args.sdk, args.project, remaining)

if __name__ == "__main__":
    raise SystemExit(main())
