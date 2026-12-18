from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import ast, shutil
R=Path(__file__).resolve().parent
O=R.parent/'oracle01-bypass'
assert shutil.disk_usage(R).free >= 4*1024**3
plan=read(O/'reference/capture-plan.json')
rows=[]
for c in plan['cases']:
    if c['rate']!=48000:continue
    raw=O/'reference'/(c['name']+'-reference.f32')
    y=np.fromfile(raw,np.float32).reshape(-1,2).astype(float)
    assert y.shape==(c['frames'],2)
    h=y[:,0]*64.-1.
    sr=c['rate'];q=np.exp(-1/(sr*.020))
    seg=[]
    for j,(a,z) in enumerate(zip(c['bounds'],c['bounds'][1:])):
        offsets=sorted(set([0,1,2,10,100]+[round(sr*t) for t in [.001,.005,.010,.020,.040]]))
        vals=[dict(offset=k,transfer=float(h[a+k])) for k in offsets if a+k<z]
        d=np.diff(h[a:z]); rec={}
        for order in [1,2,3]:
            roots=np.array([q**k for k in range(1,order+1)])
            p=np.poly(roots);v=sum(p[k]*d[order-k:len(d)-k] for k in range(order+1))
            rec[str(order)]=dict(max=float(np.max(abs(v))),rms=float(np.sqrt(np.mean(v*v))))
        seg.append(dict(segment=j,bounds=[a,z],control=c['actual_exposed_core_controls'][j],samples=vals,prescribed_increment_recurrence=rec))
    rows.append(dict(name=c['name'],raw_sha256=sha(raw),reference_mid_peak=float(np.max(abs(.5*(y[:,0]+y[:,1])))),segments=seg))
dump(R/'TRAINING-TRAJECTORY.json',dict(complete=True,train_rate=48000,reserved_untouched=True,rows=rows))
for r in rows:
    print(r['name'])
    for s in r['segments']:
        print(s['segment'], [(x['offset'],round(x['transfer'],9)) for x in s['samples']],s['prescribed_increment_recurrence']['2']['max'])
