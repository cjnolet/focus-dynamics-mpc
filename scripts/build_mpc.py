#!/usr/bin/env python3
"""Build Focus with its reviewed floating-point recipe and an external MPC SDK."""
import argparse
from pathlib import Path
import sys

FP_FLAGS = ("-fno-fast-math", "-ffp-contract=off", "-fdenormal-fp-math=ieee")

def build(sdk, project, sdk_args):
    from dsp_lab.cpp import run_mpc_build
    print("Focus native/ARM flags: " + " ".join(FP_FLAGS), flush=True)
    return run_mpc_build(sdk,[str(Path(project).resolve()),*sdk_args],extra_flags=FP_FLAGS)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1] / "mpc/plugins/Focus DX")
    args, remaining = parser.parse_known_args(argv)
    return build(args.sdk, args.project, remaining)

if __name__ == "__main__":
    raise SystemExit(main())
