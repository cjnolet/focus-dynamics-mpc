"""Independent W068 geometric floor audit; stdlib only, no runner/DSP imports."""
from pathlib import Path
from array import array
from decimal import Decimal, localcontext
import datetime, hashlib, json, math

R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    result=read(R/'RESULT.json')
    freeze=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(R/'PLAN-FREEZE.json'),result_sha256=sha(R/'RESULT.json'),
        source_sha256=sha(__file__),
        scope='Reconstruct raw common-dry/whole-output scalar floor from normalized perpendicular dot product, full/prefix/active reductions all8 pair-panel entries. math.fsum and80digit selected-frame Decimal. No fitted scalar or corrected signal.',
        tolerance='1e-11V/RR,1e-9fraction; frozen in original plan. All frames in named windows, no mask.')
    with (R/'AUDIT-FREEZE.json').open('x') as f:f.write(json.dumps(freeze,indent=2,allow_nan=False)+'\n')
    audits=[];largest=0.;decimalchecks=0
    for p in read(R/'METADATA-PREFLIGHT.json')['pairs']:
        ys=[]
        for key in ['manual_reference','auto_reference','fullwet_reference']:
            a=array('f');a.frombytes(Path(p[key]).read_bytes());ys.append(a)
        c=p['auto_case'];rate=p['rate'];frames=c['frames']
        for panel,source,target in [('W038-AutoGain',ys[0],ys[1]),('W060-Mix',ys[2],ys[1])]:
            common=array('d');whole=array('d');re=array('d')
            alpha=1-math.exp(-1/(rate*.020));q=1-alpha
            selected={}
            for label in ['full','side_prefix','active_all']:
                lo,hi=c['windows'][label]
                for n in [lo,lo+(hi-lo)//4,lo+(hi-lo)//2,hi-1]:selected[n]=True
            decimals=[]
            for n in range(frames):
                # Closed form, no imported generator/control/state helper.
                b=.63+.37*q**(n+1)
                amp=(0. if n<2*rate or n>=15*rate//4 else
                    .125 if n<5*rate//2 else .25 if n<3*rate else
                    .0625 if n<7*rate//2 else .1875)
                period=128*(rate//48000)
                mid=amp*(1 if n%period<period//2 else -1)
                side=(1 if n%2==0 else -1)/64
                xl,xr=mid+side,mid-side
                dl,dr=(1-b)*xl,(1-b)*xr
                sl,sr=source[2*n],source[2*n+1];tl,tr=target[2*n],target[2*n+1]
                ul,ur=(sl-dl,sr-dr) if panel=='W038-AutoGain' else (sl,sr)
                vl,vr=tl-dl,tr-dr
                norm=math.hypot(ul,ur)
                # Unit perpendicular dot, not determinant divided after products.
                d=abs(math.fsum([(ur/norm)*vl,-(ul/norm)*vr])) if norm else math.hypot(vl,vr)
                hn=math.hypot(sl,sr)
                dw=abs(math.fsum([(sr/hn)*tl,-(sl/hn)*tr])) if hn else math.hypot(tl,tr)
                common.append(d*d);whole.append(dw*dw);re.append(tl*tl+tr*tr)
                if n in selected:
                    with localcontext() as ctx:
                        ctx.prec=80
                        U=[Decimal.from_float(z) for z in [ul,ur]];V=[Decimal.from_float(z) for z in [vl,vr]]
                        normd=(U[0]*U[0]+U[1]*U[1]).sqrt()
                        dd=abs(U[0]*V[1]-U[1]*V[0])/normd if normd else (V[0]*V[0]+V[1]*V[1]).sqrt()
                        diff=abs(float(dd)-d)
                        assert diff<1e-11
                        decimals.append(dict(frame=n,distance_difference_V=diff));decimalchecks+=1
            rows=[]
            for label in ['full','side_prefix','active_all']:
                lo,hi=c['windows'][label];N=hi-lo
                saved=next(t for t in result['panels'][panel][p['name']]['records'] if t['label']==label)
                ref=math.fsum(re[lo:hi]);norm=math.sqrt(ref)
                one={}
                for name,energies in [('common_dry',common),('whole_output',whole)]:
                    en=math.fsum(energies[lo:hi]);absr=math.sqrt(en/(2*N));rr=math.sqrt(en)/max(norm,1e-20)
                    frac=en/saved['fixed_error_energy_V2'] if saved['fixed_error_energy_V2'] else None
                    sv=saved['floors'][name]['raw']
                    diffs=dict(channel_rms_floor_V=abs(absr-sv['channel_rms_floor_V']),relative_rms_floor=abs(rr-sv['relative_rms_floor']))
                    assert all(v<=1e-11 for v in diffs.values())
                    if frac is not None:
                        diffs['energy_fraction']=abs(frac-sv['fraction_of_fixed_error_energy']['value'])
                        assert diffs['energy_fraction']<=1e-9
                    largest=max(largest,*diffs.values())
                    one[name]=dict(differences=diffs,channel_rms_floor_V=absr,relative_rms_floor=rr,all_frames=N)
                rows.append(dict(label=label,floors=one))
            audits.append(dict(panel=panel,pair=p['name'],rows=rows,decimal_checks=decimals))
            del common,whole,re
        del ys
    for p,h in plan['pins'].items():assert sha(p)==h,p
    with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(dict(complete=True,all_pass=True,
        audits=audits,pair_panel_entries=len(audits),floor_window_reductions=48,
        decimal_checks=decimalchecks,maximum_scalar_difference=largest,
        limited_scope='Raw geometric floor only. Does not independently reconstruct conservative perturbation budget or every nine-window fixed waveform score.',
        imports_runner_or_numpy_or_DSP=False,retained_audio=0,new_reference_calls=0),indent=2,allow_nan=False)+'\n')
    print('W068_AUDIT_PASS',len(audits),'entries',flush=True)

if __name__=='__main__':main()
