#!/usr/bin/env python3
"""Collect raw Focus DX CPU reports from an exported folder ZIP; no extraction."""
import argparse
from dsp_lab.profiling import read_profile_zip
from dsp_lab.provenance import write_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', required=True, dest='archive')
    parser.add_argument('--output', required=True)
    parser.add_argument('--prefix', default='FreqHeads - VST - Focus DX/Content/CPU Profiles')
    args = parser.parse_args(argv)
    result = read_profile_zip(args.archive, prefix=args.prefix)
    result['plugin'] = 'FreqHeads Focus DX'
    result['interpretation'] = 'CPU/frame budget is one audio core; process CPU includes all host work; do not sum nested roles.'
    write_json(args.output, result)
    print(f"Collected {len(result['reports'])} raw reports into {args.output}")


if __name__ == '__main__':
    main()
