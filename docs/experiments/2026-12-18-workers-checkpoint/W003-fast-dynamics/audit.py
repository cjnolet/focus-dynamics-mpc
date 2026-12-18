"""Separate scalar reduction/oracle, with no new audio processing or stored vectors."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json,math,cmath
import numpy as np
R=Path(__file__).resolve().parent;M=R.parent.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def measure(y,r):
    y=np.asarray(y,float).ravel();r=np.asarray(r,float).ravel()
    ep=math.fsum((float(a)-float(b))**2 for a,b in zip(y,r))
    rp=math.fsum(float(v)**2 for v in r)
    rr=math.sqrt(ep)/max(math.sqrt(rp),1e-20)
    peak=max(abs(float(a)-float(b)) for a,b in zip(y,r))
    return dict(error_energy=ep,reference_energy=rp,absolute_rms=math.sqrt(ep/len(y)),relative_rms=rr,
                peak_error=peak,strict=rr<=1e-4 and peak<=1e-4)

def coefficient(y,rate,start,freq):
    factor=2.*math.pi*freq/rate
    real=math.fsum(float(v)*math.cos(factor*(start+i)) for i,v in enumerate(y))
    imag=-math.fsum(float(v)*math.sin(factor*(start+i)) for i,v in enumerate(y))
    return complex(real,imag)*2./len(y)

def main():
    plan=read(R/'PLAN-FREEZE.json');result=read(R/'RESULT.json')
    inv=read(M/'currentmain224-20261217/CANONICAL224-INVENTORY.json')
    by={c['name']:c for c in inv['cases']}
    source={c['name']:c for c in read(M/'parallel20d/12-bootstrap-history/E056/RUN.json')['candidate_cases']}
    checked=0;maximum=0.;carrier_delta=0.;derived=[]
    def compare(actual,saved):
        nonlocal checked,maximum
        for k,v in actual.items():
            if isinstance(v,bool):assert v==saved[k],k
            else:
                d=abs(v-saved[k]);maximum=max(maximum,d)
                assert d<=max(1e-12,abs(saved[k])*1e-10),(k,v,saved[k],d)
        checked+=1
    for row in result['temporal_cases']+result['carrier_cases']:
        c=by[row['case']];y=np.load(source[row['case']]['output']);ref=np.load(c['reference'])
        compare(measure(y,ref),row['full'])
        if 'windows' in row:
            for label,entry in row['windows'].items():
                yy=np.concatenate([y[a:z] for a,z in entry['bounds']]);rr=np.concatenate([ref[a:z] for a,z in entry['bounds']])
                compare(measure(yy,rr),entry)
            tr=row['windows']['transition100ms'];st=row['windows']['interior']
            ratio=tr['relative_rms']/st['relative_rms'];share=tr['error_energy']/row['full']['error_energy']
            assert (ratio>=2 and share>=.5)==row['supports_transition_dominance']
            derived.append(dict(case=row['case'],transition_reference_energy_fraction=tr['reference_energy']/row['full']['reference_energy'],
                                transition_frame_fraction=sum(z-a for a,z in tr['bounds'])/c['frames']))
        else:
            a,z=row['bounds'];compare(measure(y[a:z],ref[a:z]),row['late_active'])
            for ch,label in enumerate(['L','R']):
                radial=angular=power=0.
                for entry in row['channels'][label]['per_frequency']:
                    f=coefficient(y[a:z,ch],c['rate'],a,entry['frequency_hz'])
                    r=coefficient(ref[a:z,ch],c['rate'],a,entry['frequency_hz'])
                    vals=dict(focus_amplitude=abs(f),reference_amplitude=abs(r),
                              radial_error_power=.5*(abs(f)-abs(r))**2,
                              angular_error_power=2.*abs(f)*abs(r)*math.sin(.5*cmath.phase(f*r.conjugate()))**2,
                              complex_coefficient_error_power=.5*abs(f-r)**2)
                    for k,v in vals.items():
                        delta=abs(v-entry[k]);carrier_delta=max(carrier_delta,delta)
                        assert delta<=max(1e-12,abs(entry[k])*1e-9),(row['case'],label,k,delta)
                    radial+=vals['radial_error_power'];angular+=vals['angular_error_power'];power+=vals['complex_coefficient_error_power']
                assert abs(radial+angular-power)<=1e-12
    for p,h in plan['pins'].items():assert sha(p)==h,p
    out=dict(complete=True,all_pass=True,independent_metric_records=checked,maximum_scalar_delta=maximum,
             maximum_carrier_scalar_delta=carrier_delta,source_current_E056=True,
             same_worker_separate_math_fsum_and_scalar_trigonometry_implementation=True,
             temporal_context=derived,no_new_render_or_reference_call_or_audio_file=True)
    (R/'AUDIT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(json.dumps(out,allow_nan=False))

if __name__=='__main__':main()
