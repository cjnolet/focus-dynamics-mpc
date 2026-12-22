#!/usr/bin/env python3
"""Build Focus with its reviewed floating-point recipe and an external MPC SDK."""
import argparse
import os
import json
import re
import subprocess
from pathlib import Path
import sys

FP_FLAGS = ("-fno-fast-math", "-ffp-contract=off", "-fdenormal-fp-math=ieee")

def build(sdk, project, sdk_args, *, cpu_profile=False, profile_tag="custom", optimization=None, approximate_cpu=False):
    from dsp_lab.cpp import run_mpc_build, get_include
    from dsp_lab import __version__ as shared_version
    from dsp_lab.provenance import sha256, write_json, bundle_hashes
    if cpu_profile and not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",profile_tag):
        raise ValueError("CPU profile tag must be 1..64 letters, digits, dot, underscore or dash")
    project=Path(project).resolve()
    extra=FP_FLAGS+(("-DFOCUS_CPU_PROFILE=1", "-DFOCUS_CPU_PROFILE_TAG="+json.dumps(profile_tag)) if cpu_profile else ())
    if approximate_cpu:extra += ("-DFOCUS_APPROXIMATE_CPU=1",)
    print("Focus native/ARM flags: " + " ".join(extra), flush=True)
    old=os.environ.get("MPC_PLUGIN_FOLDER")
    try:
        if cpu_profile:
            # SDK host-sim dump runs during build. Keep its diagnostic IO in
            # build/, rather than letting resource discovery find source Content.
            native_root=project/"build/cpu-profile-native-root"
            (native_root/"Content").mkdir(parents=True,exist_ok=True)
            os.environ["MPC_PLUGIN_FOLDER"]=str(native_root)
        result=run_mpc_build(sdk,[str(project),*sdk_args],extra_flags=extra,**({"optimization":optimization} if optimization is not None else {}))
    finally:
        if cpu_profile:
            if old is None:os.environ.pop("MPC_PLUGIN_FOLDER",None)
            else:os.environ["MPC_PLUGIN_FOLDER"]=old
    if result==0 and cpu_profile:
        meta=json.loads((project/"plugin.json").read_text())
        folder=project/"build"/(meta["manufacturer"]+" - VST - "+meta["name"])
        root=Path(__file__).resolve().parents[1]
        sources=list((root/"include/focus").glob("*.hpp"))+list((project/"src").glob("*.cpp"))
        source_hashes={str(p.relative_to(root)):sha256(p) for p in sources if p.is_relative_to(root)}
        try:head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
        except subprocess.CalledProcessError:head=None
        write_json(folder/"Content/CPU-PROFILE-BUILD.json",{
            "schema":1,"diagnostic_only":True,"build_tag":profile_tag,"git_head":head,
            "source_sha256":source_hashes,
            "profiling_header_sha256":sha256(get_include()/"dsp_lab/runtime_profile.hpp"),
            "shared_package_version":shared_version,"shared_runtime_headers_sha256":bundle_hashes(get_include()),
            "build_recipe_sha256":sha256(Path(__file__)),"compiler_extra_flags":extra,"shared_requirement":(root/"requirements-dsp-lab.txt").read_text().strip(),
            "approximate_cpu":approximate_cpu,"optimization_request":optimization,"debug_requested":"--debug" in sdk_args,
            "sdk_build_script_sha256":sha256(Path(sdk)/"tools/build.py"),
            "audio_clock_reads_per_full_callback":8,"report_interval_seconds":5,
            "retained_windows":64,"report_directory":"Content/CPU Profiles",
            "no_audio_recorded":True,"normal_ui_and_parameter_contract_preserved":True,
            "measurement":"raw thread CPU and monotonic wall time; no overhead subtraction",
            "install_note":"Install one baseline or optimized package at a time; UID and folder are identical."})
        guide=root/"docs/MPC_CPU_PROFILE.md"
        if guide.is_file():(folder/"Content/CPU-PROFILE-GUIDE.md").write_text(guide.read_text())
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1] / "mpc/plugins/Focus DX")
    parser.add_argument("--cpu-profile",action="store_true",help="Diagnostic-only callback/worker timing and bounded reports")
    parser.add_argument("--cpu-profile-tag",default="custom",help="Label reports from this diagnostic build")
    parser.add_argument("--optimization",choices=["O2","O3"],help="Explicit release optimization; normal SDK default and debug behavior preserved when omitted")
    parser.add_argument("--approximate-cpu",action="store_true",help="Opt in to the bounded-approximation CPU profile")
    args, remaining = parser.parse_known_args(argv)
    return build(args.sdk, args.project, remaining,cpu_profile=args.cpu_profile,profile_tag=args.cpu_profile_tag,optimization=args.optimization,approximate_cpu=args.approximate_cpu)

if __name__ == "__main__":
    raise SystemExit(main())
