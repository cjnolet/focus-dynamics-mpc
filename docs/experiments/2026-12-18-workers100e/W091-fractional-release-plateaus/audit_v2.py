"""Independent scalar/fSUM W091 reducer; no protocol/reducer imports or vendor loads."""
from pathlib import Path
import argparse, ast, hashlib, json, math, struct, sys
from array import array
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def scalar(a,b,start,end,q):
    es,rs,xs=array('d'),array('d'),array('d')
    peak=expeak=maxbudget=0.
    above=0
    for i in range(start,end):
        al,ar,bl,br=map(float,(a[2*i],a[2*i+1],b[2*i],b[2*i+1]))
        el=32*2.**-24*(abs(al)+abs(bl))+1e-12
        er=32*2.**-24*(abs(ar)+abs(br))+1e-12
        if q=='stereo': vals=((al,bl,el),(ar,br,er))
        elif q=='MID': vals=(((al+ar)*.5,(bl+br)*.5,(el+er)*.5),)
        else: vals=(((al-ar)*.5,(bl-br)*.5,(el+er)*.5),)
        for left,right,budget in vals:
            e=left-right
            x=max(abs(e)-budget,0.)
            es.append(e*e);rs.append(right*right);xs.append(x*x)
            peak=max(peak,abs(e));expeak=max(expeak,x);maxbudget=max(maxbudget,budget)
            above+=int(x>0.)
    norm=math.sqrt(math.fsum(rs))
    erms=math.sqrt(math.fsum(xs)/len(xs))
    fraction=above/len(xs)
    rr=math.sqrt(math.fsum(es))/max(norm,1e-20)
    return dict(absolute_rms=math.sqrt(math.fsum(es)/len(es)),relative_rms=rr,peak_error=peak,
        reference_rms=math.sqrt(math.fsum(rs)/len(rs)),reference_zero_energy=norm==0.,
        relative_rms_defined=norm>0.,denominator_floored=norm<1e-20,strict=rr<=1e-4 and peak<=1e-4,
        excess_rms=erms,excess_peak=expeak,above_budget_channel_samples=above,total_channel_samples=len(es),
        above_budget_fraction=fraction,plateau=above==0,resolved=erms>1e-8 and expeak>1e-7 and fraction>.001,
        maximum_numerical_budget=maxbudget)

def main(manifest,result):
    assert sys.byteorder=='little'
    acquisition,answer=read(manifest),read(result)
    proposal=read(R/'CAPTURE-PROPOSAL.json')
    cases={c['name']:c for c in proposal['cases']}
    entries={c['name']:c for c in acquisition['cases']}
    families={}
    for c in proposal['cases']:
        key=c['controls'][0]['knee'].strip().lower()+f'-r{c["rate"]:06d}'
        families.setdefault(key,{})[c['controls'][0]['speed']]=c['name']
    checked,parity=[],[]
    controls_checked=0
    for name,c in cases.items():
        h=read(entries[name]['host_report'])
        assert h['component']=='IDX LIVE Intelligent Dynamics Stereo' and h['complete']
        event=h['cases'][0]['events'][0]
        pre=h['preflight'][0]['readbacks'][0]
        assert event['frame']==0
        for source in (pre,event['readbacks']):
            for key,value in c['expected_normalized_readbacks'][0].items():
                row=source[key]
                assert row['physical_request']==c['controls'][0][key]
                assert struct.pack('<f',row['normalized_requested'])==struct.pack('<f',value)
                assert struct.pack('<f',row['normalized_readback'])==struct.pack('<f',value)
                controls_checked+=1
        public=event['readbacks']['speed']['inverse_physical_readback']
        assert abs(public-math.exp(c['expected_normalized_readbacks'][0]['speed']*math.log(400.)))<1e-12
        assert abs(public-c['public_inverse_speed'])<1e-12
        assert sha(entries[name]['reference_raw'])==entries[name]['reference_raw_sha256']
    for family,by in families.items():
        original=answer['families'][family]
        for kind,left,right in (('within_low',10.,10.49),('within_high',10.51,11.),('cross_half',10.49,10.51)):
            ca,cb=cases[by[left]],cases[by[right]]
            assert ca['input_f32_sha256']==cb['input_f32_sha256']
            ra,rb=Path(entries[by[left]]['reference_raw']).read_bytes(),Path(entries[by[right]]['reference_raw']).read_bytes()
            a,b=memoryview(ra).cast('f'),memoryview(rb).cast('f')
            pair=next(v for v in original['pairs'] if v['kind']==kind)
            parity.append(dict(family=family,kind=kind,uint32_exact=ra==rb))
            assert (ra==rb)==pair['uint32_equal']
            for label,bounds in ca['windows'].items():
                for q in ('stereo','MID','SIDE'):
                    value=scalar(a,b,*bounds,q)
                    prior=next(v for v in pair['records'] if v['label']==label and v['quantity']==q)
                    deltas={}
                    for key,v in value.items():
                        old=prior[key]
                        if isinstance(v,(bool,int)):
                            assert old==v,(family,kind,label,q,key,old,v)
                        else:
                            tolerance=1e-12+abs(v)*2e-12
                            assert abs(old-v)<=tolerance,(family,kind,label,q,key,old,v,tolerance)
                            deltas[key]=abs(old-v)
                    checked.append(dict(family=family,kind=kind,label=label,quantity=q,
                        metrics=value,maximum_float_delta=max(deltas.values())))
            del a,b,ra,rb
    assert len(checked)==252 and controls_checked==384
    out=dict(complete=True,all_pass=True,worker='W091',independent_implementation='Plain binary32 memoryview samples, scalar equations, array(d) and math.fsum; imports no original protocol/reducer.',
        scalar_records=checked,records=252,pair_uint32_checks=parity,control_readback_rows_checked=controls_checked,
        normalized_and_physical_requests_exact=True,public_inverse_speed_checked=True,
        maximum_float_delta=max(v['maximum_float_delta'] for v in checked),manifest_sha256=sha(manifest),
        result_sha256=sha(result),auditor_source_sha256=sha(__file__),vendor_loads=0,saved_candidate_audio=0,
        not_independent_human_review=True)
    with (R/'INDEPENDENT-SCALAR-AUDIT.json').open('x') as f: f.write(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print('AUDIT_PASS',len(checked),out['maximum_float_delta'],flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--result',type=Path,required=True)
    a=p.parse_args()
    main(a.manifest,a.result)
