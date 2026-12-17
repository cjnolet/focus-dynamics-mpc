"""Compatibility command for the current one-page MPC generator."""
from pathlib import Path
import argparse
from build_onepage_skin import build
if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--sdk',type=Path,required=True);p.add_argument('--base-skins',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1]
    expected=root/'mpc/plugins/FOCUS Dynamics/skins'
    if a.out and a.out.resolve()!=expected.resolve():p.error('Generate into this checkout’s native skin folder; use an isolated checkout for alternative previews.')
    build(a.sdk,root)
