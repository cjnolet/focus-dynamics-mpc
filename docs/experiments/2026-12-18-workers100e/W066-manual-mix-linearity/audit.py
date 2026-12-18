"""Minimal W066 closed-form/control-state and fsum reduction audit.

Uses no experiment, scorer, control inverse, DSP or generator helper. Inputs are
the exact existing readonly root-owned source. No vendor call or audio writer.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent


def main(result_path):
    meta = json.loads((R/'METADATA-PREFLIGHT.json').read_text())
    result = json.loads(Path(result_path).read_text())
    manifest = json.loads(Path(result['acquisition_manifest']).read_text())
    new_by = {v['name']:v for v in manifest['cases']}
    frozen = json.loads((R/'AUDIT-FREEZE.json').read_text())
    for path, digest in frozen['pins'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, path
    records = []
    for pair in meta['pairs']:
        c = pair['mix63_case']
        x = np.fromfile(c['input_f32'], np.float32).reshape(-1, 2).astype(float)
        a = np.fromfile(pair['reference63'], np.float32).reshape(-1, 2).astype(float)
        new = new_by[pair['mix100_case']['name']]
        assert hashlib.sha256(Path(new['reference_raw']).read_bytes()).hexdigest() == new['reference_raw_sha256']
        f = np.fromfile(new['reference_raw'], np.float32).reshape(-1, 2).astype(float)
        alpha = 1-math.exp(-1/(c['rate']*.020))
        target = .63
        b = target+(1-target)*np.exp((np.arange(len(x))+1)*math.log1p(-alpha))
        pred = x+b[:, None]*(f-x)
        uf, ud = 2.**-24, 2.**-53
        af, tf = float(np.float32(alpha)), float(np.float32(target))
        q = max(1-alpha, 1-af)
        local = 4*uf+abs(af-alpha)*abs(1-target)+af*abs(tf-target)
        db = local*(-np.expm1((np.arange(len(x))+1)*math.log(q)))/(1-q)
        ef = 16*uf*(abs(f)+abs(x))
        ep = 16*uf*(abs(a)+abs(x)+abs(b[:, None])*(abs(f)+abs(x)))
        budget = (ep+abs(b[:, None])*ef+db[:, None]*(abs(f-x)+ef)
                  +128*ud*(abs(pred)+abs(x)+abs(f)+1e-30))
        for label in ['full', 'side_prefix', 'active_all']:
            lo, hi = c['windows'][label]
            for quantity in ['stereo', 'mid', 'side']:
                pp, rr, bb = pred[lo:hi], a[lo:hi], budget[lo:hi]
                if quantity != 'stereo':
                    sign = 1 if quantity == 'mid' else -1
                    pp = .5*(pp[:, 0]+sign*pp[:, 1])
                    rr = .5*(rr[:, 0]+sign*rr[:, 1])
                    bb = .5*(bb[:, 0]+bb[:, 1])
                err = pp-rr
                ex = np.maximum(abs(err)-bb, 0.)
                perframe = ex.max(axis=1) if quantity == 'stereo' else ex
                sse = math.fsum(float(v)*float(v) for v in err.ravel())
                energy = math.fsum(float(v)*float(v) for v in rr.ravel())
                excess_energy = math.fsum(float(v)*float(v) for v in ex.ravel())
                rrms = math.sqrt(sse)/max(math.sqrt(energy), 1e-20)
                if energy == 0.:
                    rrms = 0. if sse == 0. else math.sqrt(sse)/1e-20
                calc = dict(relative_rms=rrms, absolute_rms=math.sqrt(sse/err.size),
                    peak_error=float(abs(err).max()), positive_excess_rms=math.sqrt(excess_energy/ex.size),
                    positive_excess_peak=float(ex.max()), above_budget_frames=int(np.count_nonzero(perframe > 0)),
                    above_budget_fraction=float(np.mean(perframe > 0)))
                row = next(r for r in result['pairs'][pair['name']]['records']
                           if r['label'] == label and r['quantity'] == quantity)
                diffs = {k: abs(calc[k]-row[k]) for k in calc}
                # Undefined MID prefix has exactly zero energy and exactly zero residual.
                assert all(v <= 2e-11 for v in diffs.values()), (pair['name'], label, quantity, diffs)
                assert (calc['positive_excess_rms'] > 1e-6 and calc['above_budget_fraction'] >= .01) == row['robust_active_rejection']
                assert (calc['relative_rms'] <= 1e-4 and calc['peak_error'] <= 1e-4) == row['strict']
                records.append(dict(pair=pair['name'], label=label, quantity=quantity, values=calc, absolute_differences=diffs))
        del x, a, f, pred, budget
    output = dict(complete=True, all_pass=True, records=records, audited_records=len(records),
        method='Closed-form20msreset blend and independently restated bound; fsum RMS reductions; only full/prefix/active stereo/MID/SIDE,36records.',
        all_strict_and_robust_flags_reproduced=True,
        max_numeric_difference=max(max(r['absolute_differences'].values()) for r in records),
        result_path=str(Path(result_path).resolve()),
        result_sha256=hashlib.sha256(Path(result_path).read_bytes()).hexdigest(),
        vendor_calls=0, audio_files_saved=0)
    with (R/'AUDIT.json').open('x') as f:
        f.write(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print('W066_AUDIT_PASS', len(records), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--result', type=Path, required=True)
    a = p.parse_args()
    main(a.result)
