"""Hash one procedural input case blockwise without writing or retaining audio."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from procedural import generate, canonical_bytes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('--block-size', type=int, default=512)
    args=parser.parse_args()
    if args.block_size < 1 or args.block_size > 4096:
        parser.error('--block-size must be between1 and4096')
    case=json.loads(args.case.read_text())
    if case.get('source') != 'procedural' or type(case.get('frames')) is not int or case['frames'] <= 0:
        parser.error('A positive-length procedural case is required')
    digest=hashlib.sha256()
    for start in range(0, case['frames'], args.block_size):
        block=generate(case,start,min(args.block_size,case['frames']-start))
        digest.update(canonical_bytes(block))
    print(json.dumps(dict(name=case['name'], frames=case['frames'], input_sha256=digest.hexdigest(),
                          audio_files=0, block_size=args.block_size)))


if __name__=='__main__':main()
