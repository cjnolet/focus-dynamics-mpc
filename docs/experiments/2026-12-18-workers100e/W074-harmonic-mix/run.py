from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, hashlib, json, shutil, subprocess
import numpy as np

R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import *
import SCORER

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    q = subprocess.run([str(R / 'minimal')], capture_output=True, text=True)
    (R / 'minimal.stdout').write_text(q.stdout)
    (R / 'minimal.stderr').write_text(q.stderr)
    assert q.returncode == 0, q.stdout + q.stderr
    engineering = json.loads(q.stdout)
    assert engineering['all_pass']
    dump(R / 'MINIMAL-ENGINEERING.json', engineering)
    baseline = read(C / 'BASELINE.json')
    by = {c['name']: c for c in baseline['cases']}
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w074_host')
    reproduced=[]
    for name in plan['panel']:
        c=by[name];x=np.load(c['input'],allow_pickle=False);a=np.load(c['baseline_output'],allow_pickle=False)
        b,_=render(H.Core,Path(baseline['library']),c,x)
        assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),name
        assert score(b,np.load(c['reference'],allow_pickle=False),c)==c['baseline'],name
        reproduced.append(name);del x,a,b
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,bitexact_cases=reproduced,all_scalar_metadata_exact=True))
    fullwet = []
    for name in plan['panel']:
        c = by[name]
        for key in ['input', 'reference', 'baseline_output']:
            assert sha(c[key]) == c[key+'_sha256']
        if all(p.get('mix', 100.) == 100. for p in c['process_controls']):
            x = np.load(c['input'], allow_pickle=False)
            a = np.load(c['baseline_output'], allow_pickle=False)
            b, latency = render(H.Core, R / 'libcandidate.dylib', c, x)
            assert np.array_equal(a.view(np.uint32), b.view(np.uint32)), name
            fullwet.append(dict(case=name, channel_samples=int(b.size), bitexact=True,
                bypass_present=any(p.get('bypass', False) for p in c['process_controls']), latency=latency))
            del x, a, b
    assert any(c['bypass_present'] for c in fullwet)
    synthetic = []
    for rate in [8000, 44100, 48000, 88200, 96000, 192000]:
        for initial_bypass in [False, True]:
            n = np.arange(8192)
            x = np.stack([.125*np.sin(2*np.pi*997*n/rate), .19*np.cos(2*np.pi*301*n/rate)], axis=1).astype(np.float32)
            controls = [
                dict(threshold=-42., output=17., speed=1., knee='Hard ', auto_gain='Auto ', bypass=initial_bypass),
                dict(threshold=-12., output=-30., speed=337.7, knee='Soft ', priority=18., tilt=-12., bypass=True),
                dict(threshold=-48., output=24., speed=1.25, knee='Hard ', priority=-18., tilt=12.,
                    priority_type='Hi-Shelf ', priority_freq=20000., bypass=False),
                dict(threshold=0., output=0., speed=10., knee='Soft ', auto_gain='Manual ', bypass=True),
                dict(threshold=-42., output=-18., speed=2., knee='Hard ', auto_gain='Auto ', bypass=False),
                dict(threshold=-1., output=24., speed=400., knee='Soft ', priority=7., bypass=True),
                dict(threshold=-37., output=0., speed=10., knee='Hard ', priority=-7., bypass=False),
                dict(threshold=0., output=0., speed=10., knee='Soft ', auto_gain='Manual ', bypass=False)]
            c = dict(rate=rate, bounds=list(range(0, 8193, 1024)), process_controls=controls)
            a, _ = render(H.Core, Path(baseline['library']), c, x)
            b, _ = render(H.Core, R / 'libcandidate.dylib', c, x)
            assert np.array_equal(a.view(np.uint32), b.view(np.uint32)), (rate, initial_bypass)
            synthetic.append(dict(rate=rate, initial_bypass=initial_bypass, channel_samples=int(a.size), bitexact=True))
            del x, a, b
    dump(R / 'FULLWET-BYPASS-IDENTITY.json', dict(complete=True, all_pass=True,
        panel=fullwet, synthetic=synthetic, q2_included=any(c['case']=='speed-dev-soft-combined-r96000-q2p0' for c in fullwet),
        q2_actual_mix=63., candidate_audio_saved=0))
    print('ENGINEERING_AND_FULLWET_BYPASS_IDENTITY_PASS', len(fullwet), 'cached +', len(synthetic), 'procedural', flush=True)
    SCORER.execute(R / 'PLAN-FREEZE.json')
    diagnostics=[]
    for item in read(R/'DIAGNOSTIC-INVENTORY.json')['streams']:
        c=item['case'];permanent=Path(item['input']);reference=Path(item['reference'])
        assert sha(permanent)==item['input_sha256'] and sha(reference)==item['reference_sha256']
        x=np.fromfile(permanent,dtype=np.float32).reshape((-1,2));r=np.fromfile(reference,dtype=np.float32).reshape((-1,2))
        windows=[dict(label=k,kind='original_named',bounds=v,quantity='stereo') for k,v in c['windows'].items()]
        cc=dict(name=c['name'],rate=c['rate'],bounds=c['bounds'],windows=windows,process_controls=c['actual_exposed_core_controls'])
        a,la=render(H.Core,Path(baseline['library']),cc,x);b,lb=render(H.Core,R/'libcandidate.dylib',cc,x)
        assert np.isfinite(a).all() and np.isfinite(b).all()
        old,new=score(a,r,cc),score(b,r,cc);exact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32)))
        if item['mix']==100:assert exact
        diagnostics.append(dict(case=c['name'],mode=item['mode'],mix=item['mix'],rate=c['rate'],baseline=old,candidate=new,
            changes=compare(old,new,c['name']),candidate_baseline_bitexact=exact,baseline_raw_sha256=hashlib.sha256(a.tobytes()).hexdigest(),
            candidate_raw_sha256=hashlib.sha256(b.tobytes()).hexdigest(),baseline_latency=la,candidate_latency=lb))
        del x,r,a,b
    dump(R/'MIX-DIAGNOSTIC.json',dict(complete=True,diagnostic_only=True,no_fit_or_alignment=True,cases=diagnostics,
        known_permanent_identical_input_used=True,new_reference_calls=0,candidate_audio_saved=0))
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    print('W074_COMPLETE', flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
