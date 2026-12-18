"""Independent scalar curvature audit; no experiment imports or plugin loads."""
from pathlib import Path
import argparse, hashlib, json, math
import numpy as np
R=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text())
def dump(p,x):
 with Path(p).open('x') as f:f.write(json.dumps(x,indent=2,allow_nan=False)+'\n')
def synthetic():
 n=np.arange(4096,dtype=float);x=np.column_stack(((n%17-8)/32,(n%13-6)/32));wet=x*x*x-.125*x
 decay=np.exp(-(n+1)/(48000*.020))[:,None]
 ys=[x+(v+(1-v)*decay)*(wet-x) for v in [0,.25,.5,.75,1]]
 rows=[]
 for i in range(3):
  d=ys[i]-2*ys[i+1]+ys[i+2]
  # Exact affine cancellation with binary64 arithmetic, absolute machine bound.
  bound=16*2.**-53*(abs(ys[i])+2*abs(ys[i+1])+abs(ys[i+2]))+1e-16
  rows.append(dict(affine_max_error=float(np.max(abs(d))),affine_within_bound=bool(np.all(abs(d)<=bound))))
 v=np.array([0,.25,.5,.75,1]);values=[x+q*wet+q*q*x for q in v]
 quadratic=max(float(np.max(abs(values[i]-2*values[i+1]+values[i+2]-.125*x))) for i in range(3))
 assert all(z['affine_within_bound'] for z in rows) and quadratic<1e-15
 return dict(complete=True,all_pass=True,affine=rows,quadratic_identity_max_error=quadratic,checked_samples=4096*2*6)
def audit(acquisition,result):
 a=read(acquisition);r=read(result);records={v['name']:v for v in a['cases']};ys=[]
 for mix in [0,25,50,75,100]:
  key=f'w097-mix{mix}-hard-manual-r048000';v=records[key];p=Path(v['reference_raw']);assert hashlib.sha256(p.read_bytes()).hexdigest()==v['reference_raw_sha256'];ys.append(np.fromfile(p,np.float32).astype(float).reshape(-1,2))
 frames=len(ys[0]);n=np.arange(frames,dtype=np.int64);amp=np.zeros(frames)
 for lo,hi,v in [(96000,120000,1/8),(120000,144000,1/4),(144000,168000,1/16),(168000,180000,3/16)]:amp[lo:hi]=v
 mid=np.where(n%128<64,1.,-1.)*amp;side=np.where(n%2==0,1/64,-1/64);x=np.column_stack((mid+side,mid-side));checked=[]
 for i,k in enumerate(['C25','C50','C75']):
  d=ys[i]-2*ys[i+1]+ys[i+2];budget=128*2.**-24*(abs(ys[i])+2*abs(ys[i+1])+abs(ys[i+2])+4*abs(x))+1e-10
  for label,lo,hi in [('full',0,192000),('neutral_prefix',0,96000),('active',96000,180000)]:
   error=d[lo:hi].ravel();bound=budget[lo:hi].ravel();excess=np.maximum(abs(error)-bound,0)
   rr=next(v for v in r['zero_witnesses'][k] if v['label']==label and v['quantity']=='stereo')
   rms=math.sqrt(math.fsum(float(v)*float(v) for v in error)/len(error));erms=math.sqrt(math.fsum(float(v)*float(v) for v in excess)/len(excess));peak=float(max(abs(error)));count=int(np.count_nonzero(excess))
   assert abs(rms-rr['absolute_rms'])<1e-12 and abs(erms-rr['excess_rms'])<1e-12 and peak==rr['peak_error'] and count==rr['above_budget_channel_samples']
   checked.append(dict(witness=k,label=label,absolute_rms=rms,excess_rms=erms,peak=peak,above_budget=count,passed=True))
 return dict(complete=True,all_pass=True,records=checked,independent_records=9,scope='Curvature full/prefix/active stereo reducer, not transition/model/VST replay.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('command',choices=['synthetic','reference']);p.add_argument('--acquisition',type=Path);p.add_argument('--result',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();dump(a.output,synthetic() if a.command=='synthetic' else audit(a.acquisition,a.result))
