"""Independent whole-array rescoring for six fixed, ephemeral single-case outputs."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ctypes as ct
import hashlib
import importlib.util
import json
import numpy as np

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    plan = read(R/'AUDIT-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    spec = importlib.util.spec_from_file_location('_w005_frozen_runner', R/'run.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    original = read(R/'PLAN-FREEZE.json')
    cases = {c['id']: c for c in original['cases']}
    results = []
    for name in plan['cases']:
        case = cases[name]
        x = np.load(case['input'], mmap_mode='r', allow_pickle=False)
        cached = read(R/'functional-cases'/(name+'.json'))
        for model in plan['models']:
            initial = case['controls']
            host = runner.Host(original['models'][model]['library'], case['rate'], initial)
            y = np.empty_like(x)
            actions = []
            try:
                rate = case['rate']
                clicks = [5*rate, 7*rate, 9*rate]
                events = {e['frame']: e['changes'] for e in case['parameter_events']}
                bounds = sorted(set([0, len(x)] + clicks + list(events)))
                for a, z in zip(bounds, bounds[1:]):
                    if a in events:
                        p = host.controls()
                        for k, v in events[a].items():
                            p[int(k)] = v
                        host.set(p)
                    if a in clicks:
                        actions.append(float(host.lib.review_click(host.h)))
                    for at in range(a, z, 128):
                        end = min(at+128, z)
                        left = np.array(x[at:end, 0], dtype=np.float32, order='C', copy=True)
                        right = np.array(x[at:end, 1], dtype=np.float32, order='C', copy=True)
                        host.lib.review_process(host.h, left.ctypes.data_as(runner.F), right.ctypes.data_as(runner.F), end-at)
                        y[at:end, 0], y[at:end, 1] = left, right
                windows = []
                for j, (a, z) in enumerate([(4, 5), (6, 7), (8, 9), (10, 11)]):
                    xx = np.asarray(x[a*rate:z*rate], np.float64)
                    yy = np.asarray(y[a*rate:z*rate], np.float64)
                    pi = float(np.einsum('ij,ij->', xx, xx) / xx.size)
                    po = float(np.einsum('ij,ij->', yy, yy) / yy.size)
                    db = 10.*float(np.log10(po/pi))
                    old = ([cached['models'][model]['warm_window']] + cached['models'][model]['windows'])[j]
                    row = dict(bounds=[a*rate, z*rate], input_power_difference=abs(pi-old['input_power']),
                        output_power_difference=abs(po-old['output_power']),
                        db_difference=abs(db-old['output_minus_input_db']),
                        clipping_count_matches=int(np.count_nonzero(np.abs(yy) >= .989999)) == old['ceiling_channel_samples'])
                    row['pass'] = row['input_power_difference'] <= 1e-12 and row['output_power_difference'] <= 1e-12 and row['db_difference'] <= 1e-9 and row['clipping_count_matches']
                    windows.append(row)
                raw_hash = hashlib.sha256(y.tobytes()).hexdigest()
                prefix_hash = hashlib.sha256(y[:5*rate].tobytes()).hexdigest()
                click_bits_match = np.array_equal(np.asarray(actions, np.float32).view(np.uint32), np.asarray([a['controls_after'][3] for a in cached['models'][model]['clicks']], np.float32).view(np.uint32))
                results.append(dict(case=name, model=model,
                    full_audio_hash_matches=raw_hash == cached['models'][model]['output_raw_sha256'],
                    preclick_audio_hash_matches=prefix_hash == cached['models'][model]['preclick_raw_sha256'],
                    click_output_bits_match=bool(click_bits_match), windows=windows))
            finally:
                host.close()
            del y
        del x
    value = dict(complete=True, streams=len(results), windows=sum(len(r['windows']) for r in results),
        all_pass=all(r['full_audio_hash_matches'] and r['preclick_audio_hash_matches'] and r['click_output_bits_match'] and all(w['pass'] for w in r['windows']) for r in results),
        candidate_audio_arrays_saved=0, method='Independent full ephemeral array and einsum sums; same frozen input/events/raw128, no alignment or gain fit.', results=results)
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    with (R/'INDEPENDENT-SCALAR-AUDIT.json').open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')
    print('AUDIT', value['all_pass'], value['streams'], value['windows'])


if __name__ == '__main__':
    main()
