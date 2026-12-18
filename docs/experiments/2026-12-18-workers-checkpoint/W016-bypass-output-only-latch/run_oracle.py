from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import shutil

R = Path(__file__).resolve().parent
O = R.parent / 'oracle01-bypass'
W10 = R.parent / 'W010-bypass-gain-clock'
assert shutil.disk_usage(R).free >= 4 * 1024**3
ast.parse(Path(__file__).read_text())
json.dumps(dict(test=True, finite=0.0), allow_nan=False)
for p, h in read(R / 'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p) == h, p
for n, h in read(R / 'CANDIDATE-BUILDS.json')['artifacts'].items():
    assert sha(R / n) == h, n
for p, h in read(R / 'PLAN-FREEZE.json')['pins'].items():
    assert sha(p) == h, p
H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w016_core')
payload = read(O / 'reference/capture-plan.json')
old = {c['name']: c for c in read(O / 'RESULTS.json')['cases']}
dump(R / 'ORACLE-EXECUTION-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    runner_sha256=sha(__file__), candidate_freeze_sha256=sha(R / 'CANDIDATE-FREEZE.json'),
    library_sha256=sha(R / 'libcandidate.dylib'),
    partition='All10 SEEN48/96k; one fixedcandidate; no fallback; sourceW010neutralhash compatibility.',
    target='MeanABS and RR >=1percent improvement vsE056 plus nonincreasingpeak, all usual gates.'))
rows = {}
rate_results = []
all_strict, all_material, all_clips = [], [], []
for rate in [48000, 96000]:
    out = R / f'oracle-r{rate:06d}'
    out.mkdir()
    names, strict, material, clips = [], [], [], []
    for c in payload['cases']:
        if c['rate'] != rate:
            continue
        x = np.load(c['input'], allow_pickle=False)
        raw = O / 'reference' / (c['name'] + '-reference.f32')
        r = np.fromfile(raw, np.float32).reshape(-1, 2)
        assert r.shape == x.shape == (c['frames'], 2)
        cc = dict(c, process_controls=c['actual_exposed_core_controls'],
            windows=[dict(kind='original_named', label=k, bounds=v, quantity='stereo') for k, v in c['windows'].items()])
        y, lat = render(H.Core, R / 'libcandidate.dylib', cc, x)
        assert np.isfinite(y).all()
        s = score(y, r, cc)
        checks = compare(old[c['name']]['currentmain'], s, c['name'])
        strict += checks['strict_losses']; material += checks['material_regressions']; clips += checks['clipping_count_increases']
        output_hash = hashlib.sha256(y.tobytes()).hexdigest()
        w10 = read(W10 / f'oracle-r{rate:06d}' / (c['name'] + '.json'))
        neutral_exact = output_hash == w10['output_raw_sha256']
        blocks = []
        for block in [1, 37]:
            other, _ = render(H.Core, R / 'libcandidate.dylib', cc, x, block)
            equal = bool(np.array_equal(y.view(np.uint32), other.view(np.uint32)))
            blocks.append(dict(block=block, bitexact=equal, max_error=float(np.max(abs(y.astype(float)-other.astype(float))))))
            del other
        row = dict(name=c['name'], baseline=old[c['name']]['currentmain'], candidate=s,
            checks=checks, blocks=blocks, latency=lat, input_sha256=sha(c['input']),
            reference_raw_sha256=sha(raw), output_raw_sha256=output_hash,
            W010_neutral_output_bitexact=neutral_exact, W010_output_raw_sha256=w10['output_raw_sha256'],
            candidate_audio_saved=False)
        rows[c['name']] = row; names.append(c['name'])
        dump(out / (c['name'] + '.json'), row)
        print('CASE', c['name'], s['records'][0]['relative_rms'], 'W010exact', neutral_exact, 'strict', len(checks['strict_losses']), 'material', len(checks['material_regressions']), flush=True)
        del x, r, y
    mm = means(rows, names)
    target = all(mm['candidate'][k] <= .99 * mm['baseline'][k] for k in ['absolute_rms', 'relative_rms'])
    passed = target and not (strict or material or clips) and means_pass(mm)
    result = dict(complete=True, rate=rate, cases=len(names), means=mm,
        target1percent=bool(target), strict_losses=strict, material_regressions=material,
        clip_count_increases=clips, pass_gate=bool(passed),
        records=sum(len(rows[n]['candidate']['records']) for n in names),
        rows={n: dict(path=str(out / (n + '.json')), sha256=sha(out / (n + '.json'))) for n in names})
    dump(out / 'RESULT.json', result)
    rate_results.append(result)
    all_strict += strict; all_material += material; all_clips += clips
    print('RATE', rate, passed, mm, flush=True)
mm = means(rows, list(rows))
target = all(mm['candidate'][k] <= .99 * mm['baseline'][k] for k in ['absolute_rms', 'relative_rms'])
compatibility = all(v['W010_neutral_output_bitexact'] and all(b['bitexact'] for b in v['blocks']) for v in rows.values())
passed = target and not (all_strict or all_material or all_clips) and means_pass(mm) and compatibility and all(v['pass_gate'] for v in rate_results)
dump(R / 'ORACLE-RESULT.json', dict(complete=True, cases=len(rows), records=sum(len(v['candidate']['records']) for v in rows.values()),
    seen_development=True, means=mm, target1percent=bool(target),
    strict_losses=all_strict, material_regressions=all_material, clip_count_increases=all_clips,
    W010_neutral_and_block_compatibility=bool(compatibility), pass_gate=bool(passed),
    new_reference_calls=0, candidate_audio_arrays_saved=0))
