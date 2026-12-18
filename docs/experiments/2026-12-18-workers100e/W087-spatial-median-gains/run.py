from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, json, shutil, subprocess
R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import *
import SCORER

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    p = subprocess.run([str(R / 'minimal')], capture_output=True, text=True)
    (R / 'minimal.stdout').write_text(p.stdout)
    (R / 'minimal.stderr').write_text(p.stderr)
    assert p.returncode == 0, p.stdout + p.stderr
    engineering = json.loads(p.stdout);assert engineering['all_pass']
    dump(R / 'MINIMAL-ENGINEERING.json', engineering)
    baseline = read(C / 'BASELINE.json');by = {c['name']: c for c in baseline['cases']}
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w087_baseline_host')
    verified = []
    for name in plan['panel']:
        c = by[name]
        for key in ['input', 'reference', 'baseline_output']:
            assert sha(c[key]) == c[key + '_sha256']
        x = np.load(c['input'], allow_pickle=False);reference = np.load(c['reference'], allow_pickle=False)
        saved = np.load(c['baseline_output'], allow_pickle=False)
        y, latency = render(H.Core, Path(baseline['library']), c, x)
        assert np.array_equal(y.view(np.uint32), saved.view(np.uint32)), name
        actual = score(y, reference, c);assert actual == c['baseline'], name
        verified.append(dict(case=name, bitexact=True, all_scalar_metadata_exact=True,
            records=len(actual['records']), latency_readbacks=latency))
        del x, reference, saved, y
    dump(R / 'BASELINE-IDENTITY.json', dict(complete=True, all_pass=True, cases=verified,
        library_sha256=sha(baseline['library']), candidate_reference_outputs_not_yet_rendered=True))
    SCORER.execute(R / 'PLAN-FREEZE.json')

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text());main()
