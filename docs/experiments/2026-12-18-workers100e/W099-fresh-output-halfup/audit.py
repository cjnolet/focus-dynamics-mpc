"""Same-worker independent saved-scalar audit; never loads audio or plugins."""
from pathlib import Path
import hashlib, importlib.util, json, math, sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(result):
    q=read(result);assert q['complete'] and q['worker']=='W099'
    expected_rates=[44100,48000,96000,192000]
    assert [c['rate'] for c in q['cases']]==expected_rates
    stereo=strong=allrows=0;primary=True;summaries=[]
    for c in q['cases']:
        p=c['models']['physical_halfup'];negative=c['models']['continuous_negative']
        for mode in c['models'].values():
            assert len(mode['records'])==75
            for x in mode['records']:
                assert all(math.isfinite(x[k]) and x[k]>=0. for k in ['absolute_rms','relative_rms','peak_error'])
                strict=x['relative_rms']<=.0001 and x['peak_error']<=.0001
                stronger=x['relative_rms']<=.0001 and x['peak_error']<=.000001
                assert strict==x['strict'] and stronger==x['historical_strong_peak1e6'];allrows+=1
            assert mode['all_stereo_strict']==all(x['strict'] for x in mode['records'] if x['quantity']=='stereo')
            assert mode['historical_strong_misses']==sum(not x['historical_strong_peak1e6'] for x in mode['records'] if x['quantity']=='stereo')
        negative_ok=negative['full']['relative_rms']>.0001 and negative['full']['relative_rms']>=10*p['full']['relative_rms']
        assert negative_ok==c['continuous_negative_detected']
        assert c['reference_onset']==0
        n=sum(x['quantity']=='stereo' for x in p['records']);st=p['historical_strong_misses']
        stereo+=n;strong+=st;primary=primary and p['all_stereo_strict'] and p['headroom_pass'] and negative_ok
        summaries.append(dict(rate=c['rate'],primary_stereo_records=n,common_misses=sum(not x['strict'] for x in p['records'] if x['quantity']=='stereo'),stronger_misses=st,
            full_relative_rms=p['full']['relative_rms'],full_peak=p['full']['peak_error'],continuous_full_relative_rms=negative['full']['relative_rms']))
    assert stereo==100 and allrows==900 and primary==q['fresh_common_gates_pass']
    expected='FRESH_COMMON_GATES_SUPPORT_FIXED_HALFUP' if primary else 'REJECT_FRESH_FIXED_HALFUP'
    assert q['verdict']==expected and q['production_acceptance'] is False and q['original_W062_stronger_rejection_unchanged'] is True
    return dict(complete=True,all_saved_scalar_classifications_exact=True,same_worker_independent_standard_library=True,not_second_reviewer=True,
        result_sha256=sha(result),primary_stereo_records=stereo,total_model_projection_records=allrows,original_stronger_misses=strong,cases=summaries,decision_reconstructed=expected)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('result',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    d=main(a.result)
    with a.output.open('x') as f:f.write(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print('SCALAR_AUDIT_PASS')
