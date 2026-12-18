from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast

R = Path(__file__).resolve().parent
ast.parse(Path(__file__).read_text())
baseline = read(R.parent / 'BASELINE.json')
H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w013_compat')
dump(R / 'COMPATIBILITY-EXECUTION-FREEZE.json', dict(complete=True,
    runner_sha256=sha(__file__), candidate_sha256=sha(R / 'libcandidate.dylib'),
    baseline_sha256=sha(baseline['library']),
    cases='All default19 cases without any requestedBypass plus8 procedural rate/mode programs; compare every output bit.'))
rows = []
for c in baseline['cases']:
    if c['name'] not in baseline['default_panel'] or any(p.get('bypass',False) for p in c['process_controls']):
        continue
    x = np.load(c['input'], allow_pickle=False)
    a, _ = render(H.Core, baseline['library'], c, x)
    b, _ = render(H.Core, R / 'libcandidate.dylib', c, x)
    rows.append(dict(name=c['name'], channel_samples=int(a.size), bitexact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32))),
        max_error=float(np.max(abs(a.astype(float)-b.astype(float))))))
    del x,a,b
for rate in [44100,48000,96000,192000]:
    for mode in [0,1]:
        n=4096;t=np.arange(n,dtype=np.float64)
        x=np.column_stack([.57*np.sin(.073*t)+.19*np.cos(.511*t),.41*np.sin(.073*t)-.19*np.cos(.511*t)]).astype(np.float32)
        ps=[]
        for i in range(4):
            ps.append(dict(bypass=False,threshold=[-45.,0.,-17.3,-31.][i],auto_gain=['Auto ','Manual '][(i+mode)%2],
                output=[-13.,23.,-29.,7.][i],speed=[1.1,399.7,17.3,91.5][i],knee=['Hard ','Soft '][(i+mode)%2],
                priority=[-17.,18.,-3.,9.][i],tilt=[11.,-12.,1.1,-3.7][i],mix=[0.,17.,63.,100.][i],
                priority_freq=[21.,19999.,301.,7891.][i],priority_type=['Bell ','Lo-Shelf ','Hi-Shelf ','Bell '][i],
                priority_on_off=['On ','Off '][(i+mode)%2]))
        c=dict(rate=rate,bounds=[0,1024,2048,3072,4096],process_controls=ps)
        a,_=render(H.Core,baseline['library'],c,x);b,_=render(H.Core,R/'libcandidate.dylib',c,x,37)
        rows.append(dict(name=f'procedural-r{rate}-mode{mode}',channel_samples=int(a.size),
            bitexact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32))),max_error=float(np.max(abs(a.astype(float)-b.astype(float))))))
        del x,a,b
dump(R / 'COMPATIBILITY-RESULT.json', dict(complete=True, rows=rows, cases=len(rows),
    channel_samples=sum(v['channel_samples'] for v in rows), pass_gate=all(v['bitexact'] for v in rows),
    arrays_saved=0,new_reference_calls=0))
