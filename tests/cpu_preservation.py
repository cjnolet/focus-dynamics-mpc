"""Exact installed-baseline audio/observer checks for Focus CPU changes; no vendor calls."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
from dsp_lab.cpp import compare_git_revision,get_include
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference',default='d865fd360bd5e79377f762b05ccb7e9e8a86914b')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--fp-contract',choices=['off','on'],default='off')
    p.add_argument('--compiler',default='c++')
    args=p.parse_args();flags=['-std=c++17','-O3','-fno-fast-math','-ffp-contract='+args.fp_contract]
    if 'clang' in subprocess.check_output([args.compiler,'--version'],text=True).lower():
        flags+=['-fdenormal-fp-math=ieee']
    if platform.system()=='Darwin':
        sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip();flags+=['-isystem',sdk+'/usr/include/c++/v1']
    reports=[]
    for rate in [44100,48000,96000,192000]:
        for block in [1,128,511]:
            r=compare_git_revision(ROOT/'tests/cpu_preservation_probe.cpp',ROOT,args.reference,
                source_paths=['include'],include_subdirs=['include'],extra_includes=[get_include()],
                compiler=args.compiler,flags=flags,arguments=[str(rate),str(block)],timeout=180)
            r.update({'rate':rate,'block':block});reports.append(r)
            print(rate,block,'PASS' if r['equal'] else 'FAIL',flush=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps({'reference':args.reference,'comparisons':reports},indent=2)+'\n')
    return 0 if all(r['equal'] for r in reports) else 1
if __name__=='__main__':raise SystemExit(main())
