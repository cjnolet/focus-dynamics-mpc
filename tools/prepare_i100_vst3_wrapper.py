#!/usr/bin/env python3
"""Recreate the tested I100 wrapper outside JUCE; retain the hardened default path."""
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
CAPSULE = ROOT / "docs/experiments/idx-live-i100"
GENERATOR_SHA = "1d7b26d7ad07254faad2ac71b7afc8a86eb1a4edb068b1c7962833b38d398579"
WRAPPER_LF_SHA = "60d39cf4ce12e4b63150ffdc6e221386efce8bd2ccd804b32243d287afee0f3f"

def generate(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source.parent.name != "juce_audio_plugin_client" or source.parent.parent.name != "modules":
        raise ValueError("unexpected JUCE wrapper layout")
    sdk_root = source.parents[2]
    if destination == sdk_root or sdk_root in destination.parents:
        raise ValueError("output must be outside the entire JUCE checkout")
    script = CAPSULE / "prepare_private_integration.py"
    if hashlib.sha256(script.read_bytes()).hexdigest() != GENERATOR_SHA:
        raise ValueError("unreviewed I100 generator")
    previous = os.environ.get("FOCUS_I100_BASE_SOURCE")
    os.environ["FOCUS_I100_BASE_SOURCE"] = str(ROOT)
    try:
        spec = importlib.util.spec_from_file_location("focus_i100_pinned_generator", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            os.environ.pop("FOCUS_I100_BASE_SOURCE", None)
        else:
            os.environ["FOCUS_I100_BASE_SOURCE"] = previous
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="focus-i100-", dir=destination.parent) as scratch:
        staged = Path(scratch) / "wrapper.cpp"
        module.generate(source, staged, True)
        encoded = staged.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(encoded).hexdigest() != WRAPPER_LF_SHA:
        raise ValueError("generated I100 C++ differs from the tested wrapper")
    if destination.exists():
        if destination.read_bytes() != encoded:
            raise ValueError("refuse to overwrite a different existing wrapper")
        return
    with destination.open("xb") as output:
        output.write(encoded)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--destination", required=True)
    args = parser.parse_args()
    generate(args.source, args.destination)
