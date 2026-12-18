"""W055 fixed full-wet Auto/Manual discriminator; never loads Waves."""
from pathlib import Path
import argparse, datetime, hashlib, importlib.util, json, math, sys
sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W = R.parent
M = W.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def module(p, name):
    spec = importlib.util.spec_from_file_location(name, p)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

E = module(W / 'W038-autogain-scalar-mechanism/experiment.py', '_w055_w038')
G = module(M / 'parallel20d/06-headroom-gain-oracle/common.py', '_w055_schema')

def builtin(x):
    if isinstance(x, dict):
        return {str(k): builtin(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [builtin(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x

def dump(p, obj):
    with Path(p).open('x') as f:
        f.write(json.dumps(builtin(obj), indent=2, allow_nan=False) + '\n')

def makeup_db(p):
    f = np.float32
    t = E.threshold(p['threshold'])
    if p['auto_gain'] == 'Manual ':
        return f(0)
    offset, divisor = (f(14.4), f(3.05)) if p['knee'] == 'Hard ' else (f(2.4), f(4.14))
    return f(max(f(0), f(f(-t - offset) / divisor)))

def cases():
    cs, pairs = [], []
    old = E.cases()
    for rate in [48000, 96000]:
        for knee in ['Hard ', 'Soft ']:
            template = next(c for c in old if c['rate'] == rate and c['controls'][0]['knee'] == knee)
            pa = template['controls'][0] | dict(mix=100., output=-18., auto_gain='Auto ')
            actual_auto = G.inverse(G.normalized(pa), pa)
            desired_manual_db = np.float32(np.float32(actual_auto['output']) + makeup_db(actual_auto))
            pm = pa | dict(auto_gain='Manual ', output=float(desired_manual_db))
            names = []
            for mode, p in [('manual', pm), ('auto', pa)]:
                n = G.normalized(p)
                actual = G.inverse(n, p)
                name = f'w055-{knee.strip().lower()}-{mode}-r{rate:06d}'
                names.append(name)
                cs.append(dict(name=name, rate=rate, frames=template['frames'], controls=[p],
                               bounds=list(template['bounds']), windows=dict(template['windows']),
                               expected_normalized_readbacks=[n], actual_exposed_core_controls=[actual],
                               input_formula_key=template['input_formula_key'],
                               input_generator='Pinned W038 experiment.generate(case), exact original sample indices'))
            cm, ca = cs[-2:]
            tm = E.target(cm['actual_exposed_core_controls'][0])
            ta = E.target(ca['actual_exposed_core_controls'][0])
            pairs.append(dict(name=f'{knee.strip().lower()}-r{rate:06d}', knee=knee.strip(), rate=rate,
                              manual=names[0], auto=names[1], desired_manual_output=float(desired_manual_db),
                              manual_actual_output=cm['actual_exposed_core_controls'][0]['output'],
                              auto_actual_output=ca['actual_exposed_core_controls'][0]['output'],
                              manual_table_target=tm, auto_table_target=ta, targets_float32_equal=tm == ta,
                              absolute_target_difference=abs(ta-tm), relative_target_difference=abs(ta/tm-1.)))
    return cs, pairs

def verify_pins():
    p = read(R / 'PLAN-FREEZE.json')
    for path, expected in p['pins'].items():
        assert sha(path) == expected, path
    return p

def generate(c):
    return E.generate(c)

def forward(manual, cm, ca):
    gm, bm = E.states(cm, cm['actual_exposed_core_controls'])
    ga, ba = E.states(ca, ca['actual_exposed_core_controls'])
    assert np.array_equal(bm, ba) and np.array_equal(bm, np.ones(len(bm)))
    # Known public-control encoding correction only, never estimated from audio.
    ratio = ga/gm
    raw = ratio[:, None]*manual.astype(np.float64)
    return np.clip(raw, -.99, .99).astype(np.float32), raw, ratio

def pair_score(manual, auto, cm, ca):
    pred, raw, ratio = forward(manual, cm, ca)
    rows, pair_raw = [], []
    for label, (a, z) in cm['windows'].items():
        for quantity in ['stereo', 'mid', 'side']:
            def project(x):
                q = x[a:z].astype(np.float64)
                return q if quantity == 'stereo' else .5*(q[:, 0] + (1 if quantity == 'mid' else -1)*q[:, 1])
            row = dict(label=label, bounds=[a, z], quantity=quantity)
            rows.append(row | E.metric(project(pred), project(auto)))
            pair_raw.append(row | E.metric(project(manual), project(auto)))
    prefix = next(q for q in rows if q['label'] == 'side_prefix' and q['quantity'] == 'stereo')
    # Float32 output arithmetic allowance, plus binary64 ratio/product arithmetic.
    u32, u64 = np.finfo(np.float32).eps*.5, np.finfo(np.float64).eps*.5
    budget = 16*u32*(np.abs(auto.astype(float))+np.abs(raw)) + 128*u64*np.maximum(np.abs(raw), 1e-30)
    excess = np.maximum(np.abs(pred.astype(float)-auto.astype(float))-budget, 0.)
    full = rows[0]
    return dict(records=rows, raw_pair_records=pair_raw,
                all_records_strict=all(q['strict'] for q in rows), full=full,
                prefix_guard_pass=prefix['relative_rms'] <= 1e-4 and prefix['peak_error'] <= 1e-6,
                headroom_pass=all(float(np.max(np.abs(q))) < .9 for q in [manual, auto, raw]),
                peaks={k: float(np.max(np.abs(q))) for k, q in [('manual', manual), ('auto', auto), ('prediction', pred), ('preclamp_prediction', raw)]},
                known_gain_ratio_range=[float(ratio.min()), float(ratio.max())],
                output_roundoff_budget_max=float(budget.max()), max_error_beyond_roundoff_budget=float(excess.max()),
                frames_beyond_roundoff_budget=int(np.count_nonzero(np.max(excess, axis=1) > 0)),
                clipping={str(t): {k: int(np.count_nonzero(np.abs(q.astype(float)) >= t))
                                  for k, q in [('manual', manual), ('auto', auto), ('prediction', pred)]}
                          for t in [.989999, .99]},
                reference_pair_diagnostic_only=True,
                prediction_raw_sha256=hashlib.sha256(pred.tobytes()).hexdigest())

def decision(rows, engineering=True):
    valid = engineering and len(rows) == 4 and all(q['prefix_guard_pass'] and q['headroom_pass'] for q in rows.values())
    strong = []
    if valid:
        for knee in ['hard', 'soft']:
            a, b = [rows[f'{knee}-r{rate:06d}'] for rate in [48000, 96000]]
            for row in a['records']:
                other = next(q for q in b['records'] if q['label'] == row['label'] and q['quantity'] == row['quantity'])
                if row['strong_disagreement'] and other['strong_disagreement']:
                    strong.append(dict(knee=knee, label=row['label'], quantity=row['quantity']))
    status = ('INCONCLUSIVE_GUARD_FAILURE' if not valid else
              'FALSIFIED_FULLWET_SHARED_WAVEFORM' if strong else
              'NOT_REJECTED_ON_REGISTERED_FULLWET_PANEL' if all(q['all_records_strict'] for q in rows.values()) else
              'UNRESOLVED_INTERMEDIATE_RESIDUAL')
    return dict(status=status, interpretation_guards_pass=valid, paired_two_rate_strong_records=strong,
                unique_vendor_architecture_identified=False, candidate_DSP_acceptance=False,
                passing_scope='Necessary relation on the fixed W038 source at Mix100 only; partial-Mix findings remain separate.')

def analyze(capture_manifest, output):
    verify_pins()
    m = read(capture_manifest)
    for k in ['root_serialized_capture', 'cached_validation_uint32_exact', 'component_pins_verified',
              'all_control_readbacks_exact', 'all_API_latencies_zero', 'once_only_no_retry']:
        assert m[k] is True, k
    cs, pairs = cases()
    by = {q['name']: q for q in m['cases']}
    assert len(by) == len(m['cases']) == 8 and set(by) == {q['name'] for q in cs}
    lookup = {q['name']: q for q in cs}
    rows = {}
    for pair in pairs:
        cm, ca = [lookup[pair[k]] for k in ['manual', 'auto']]
        ys = []
        for c in [cm, ca]:
            row = by[c['name']]
            assert sha(row['reference_raw']) == row['reference_raw_sha256']
            assert row['actual_process_controls'] == c['actual_exposed_core_controls']
            y = np.fromfile(row['reference_raw'], np.float32).reshape(-1, 2)
            assert y.shape == (c['frames'], 2) and np.isfinite(y).all()
            ys.append(y)
        rows[pair['name']] = pair_score(ys[0], ys[1], cm, ca)
        del ys
    result = dict(complete=True, worker='W055', manifest_sha256=sha(capture_manifest),
                  plan_sha256=sha(R/'PLAN-FREEZE.json'), reference_pairs=4, new_reference_streams=8,
                  pair_metadata=pairs, pairs=rows, decision=decision(rows),
                  corrected_records=108, raw_pair_records=108,
                  no_fitted_gain_delay_phase_or_alignment=True, candidate_audio_saved=0,
                  original_W038_W050_W053_unchanged=True)
    verify_pins()
    dump(output, result)
    print(result['decision']['status'], flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    analyze(args.manifest, args.output)
