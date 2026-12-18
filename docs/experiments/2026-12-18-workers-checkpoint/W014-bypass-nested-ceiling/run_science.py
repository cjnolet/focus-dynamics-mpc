from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import ctypes
import shutil
import subprocess

R = Path(__file__).resolve().parent
O = R.parent / 'oracle01-bypass'
assert shutil.disk_usage(R).free >= 4 * 1024**3
ast.parse(Path(__file__).read_text())
for p, h in read(R / 'PLAN-FREEZE.json')['pins'].items():
    assert sha(p) == h, p
for p, h in read(R / 'CANDIDATE-FREEZE.json')['source_pins'].items():
    assert sha(p) == h, p
for n, h in read(R / 'CANDIDATE-BUILDS.json')['artifacts'].items():
    assert sha(R / n) == h, n
H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w014_host')
payload = read(O / 'reference/capture-plan.json')
old = {c['name']: c for c in read(O / 'RESULTS.json')['cases']}
dump(R / 'SCIENTIFIC-EXECUTION-FREEZE.json', dict(complete=True, before_first_candidate_output=True,
    runner_sha256=sha(__file__), plan_sha256=sha(R / 'PLAN-FREEZE.json'),
    library_sha256=sha(R / 'libcandidate.dylib'), scorer_plan_sha256=sha(R / 'SCORER-PLAN.json'),
    oracle_order=[c['name'] for c in payload['cases']],
    all10_seen=True, no_conditional_rate_split=True))
out = R / 'oracle10'
out.mkdir()
rows = {}
strict, material, clips = [], [], []
for c in payload['cases']:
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
    blocks = []
    for block in [1, 37]:
        other, _ = render(H.Core, R / 'libcandidate.dylib', cc, x, block)
        equal = bool(np.array_equal(y.view(np.uint32), other.view(np.uint32)))
        blocks.append(dict(block=block, bitexact=equal, max_error=float(np.max(abs(y.astype(float)-other.astype(float))))))
        del other
    with H.Core(R / 'libcandidate.dylib', c['rate']) as core:
        core.process(x[:min(377,len(x))], cc['process_controls'][0])
        core.lib.focus_core_reset.argtypes = [ctypes.c_void_p]
        core.lib.focus_core_reset.restype = None
        core.lib.focus_core_reset(core.handle)
        pieces = []
        for a, z, p in zip(cc['bounds'], cc['bounds'][1:], cc['process_controls']):
            for at in range(a, z, 128):pieces.append(core.process(x[at:min(at+128,z)], p))
        reset_output = np.concatenate(pieces)
        reset_exact = bool(np.array_equal(y.view(np.uint32), reset_output.view(np.uint32)))
        del reset_output, pieces
    assert all(b['bitexact'] for b in blocks) and reset_exact
    row = dict(name=c['name'], baseline=old[c['name']]['currentmain'], candidate=s,
        checks=checks, blocks=blocks, reset_bitexact=reset_exact, latency=lat,
        input_sha256=sha(c['input']), reference_raw_sha256=sha(raw),
        output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(), candidate_audio_saved=False)
    rows[c['name']] = row
    dump(out / (c['name'] + '.json'), row)
    print('ORACLE', c['name'], s['records'][0]['relative_rms'], 'strict', len(checks['strict_losses']), 'material', len(checks['material_regressions']), flush=True)
    del x, r, y
mm = means(rows, list(rows))
target_pass = all(mm['candidate'][k] <= .99 * mm['baseline'][k] for k in ['absolute_rms', 'relative_rms'])
oracle_gate = target_pass and not (strict or material or clips) and means_pass(mm)
dump(R / 'ORACLE-RESULT.json', dict(complete=True, cases=len(rows), means=mm,
    target1percent=bool(target_pass), strict_losses=strict, material_regressions=material,
    clip_count_increases=clips, pass_gate=bool(oracle_gate),
    records=sum(len(x['candidate']['records']) for x in rows.values()),
    rows={n:dict(path=str(out / (n + '.json')),sha256=sha(out / (n + '.json'))) for n in rows}))
print('ORACLE GATE', bool(oracle_gate), mm, flush=True)
if oracle_gate:
    result = subprocess.run([sys.executable, str(R.parent / 'SCORER.py'), '--plan', str(R / 'SCORER-PLAN.json')],
        capture_output=True, text=True, timeout=1200)
    (R / 'canonical.stdout').write_text(result.stdout)
    (R / 'canonical.stderr').write_text(result.stderr)
    assert result.returncode == 0
else:
    # Frozen failure path: retain the required default19 without releasing248.
    # Numerical scoring and gates are the shared common.py definitions.
    baseline = read(R.parent / 'BASELINE.json')
    out = R / 'currentmain-panel-only'
    out.mkdir()
    canonical, sl, mr, ci = {}, [], [], []
    for c in baseline['cases']:
        if c['name'] not in baseline['default_panel']:continue
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        y,lat=render(H.Core,R/'libcandidate.dylib',c,x)
        assert np.isfinite(y).all()
        new=score(y,r,c);checks=compare(c['baseline'],new,c['name'])
        sl+=checks['strict_losses'];mr+=checks['material_regressions'];ci+=checks['clipping_count_increases']
        row=dict(case=c['name'],baseline=c['baseline'],candidate=new,checks=checks,latency_readbacks=lat,
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        canonical[c['name']]=row;dump(out/(c['name']+'.json'),row)
        del x,r,y
    pm=means(canonical,baseline['default_panel'])
    dump(out/'RESULT.json',dict(complete=True,coverage=dict(full=len(canonical)),full248_evaluated=False,
        development_eligible=False,panel_means=pm,strict_losses=sl,material_regressions=mr,
        clipping_count_increases=ci,panel_regression_gates_pass=not(sl or mr or ci) and means_pass(pm),
        conditional_full248_blocked_by_oracle_gate=True))
