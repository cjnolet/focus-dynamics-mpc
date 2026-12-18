"""Exercise registered zero-span/undefined branches on synthetic scratch data."""
from pathlib import Path
import datetime, hashlib, importlib.util, json, math, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    spec=importlib.util.spec_from_file_location('_w068_guards',R/'experiment.py')
    e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
    e.verify()
    freeze=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        plan_sha256=sha(R/'PLAN-FREEZE.json'),source_sha256=sha(__file__),
        purpose='Exercise already registered exact-zero source span, zero/undefined ratios, orthogonal and parallel raw geometry branches on scratch synthetic data. No new equations, data windows, gates or reference analysis.',
        checks='All-zero scores retain undefined zero-reference/fraction flags; zero source/nonzero target returns target norm; target-zero returns0; collinear returns0; orthogonal returns vector norm. Test common-dry and whole-output paths for both panel kinds. No fitted scalar or corrected waveform.')
    e.dump(R/'GUARD-TESTS-FREEZE.json',freeze)
    pair=e.read(R/'METADATA-PREFLIGHT.json')['pairs'][0]
    c=pair['auto_case'];N=c['frames'];x=np.zeros((N,2),np.float32)
    checks=[]
    for kind in ['autogain','mix','whole']:
        for name,uv,vv,expect in [
            ('bothzero',[0.,0.],[0.,0.],0.),
            ('sourcezero',[0.,0.],[.03,.04],.05),
            ('targetzero',[.03,.04],[0.,0.],0.),
            ('parallel',[.03,.04],[.06,.08],0.),
            ('orthogonal',[.03,.04],[-.04,.03],.05)]:
            u=np.broadcast_to(np.array(uv,np.float32),(N,2)).copy()
            v=np.broadcast_to(np.array(vv,np.float32),(N,2)).copy()
            g=e.geometry(u,v,x,c,kind)
            if name in ['sourcezero','orthogonal']:
                exact=math.hypot(*[float(a) for a in v[0]])
                assert np.max(abs(g['raw']-exact))<1e-16
            else:assert np.max(abs(g['raw']))<1e-16
            assert bool(np.all(g['source_exact_zero'])) == (uv==[0.,0.])
            assert bool(np.all(g['target_exact_zero'])) == (vv==[0.,0.])
            assert np.count_nonzero(g['determinant_product_underflow'])==0
            checks.append(dict(kind=kind,case=name,frames=N,raw_distance_V=float(g['raw'][0]),
                zero_source_frames=int(g['source_exact_zero'].sum()),
                zero_target_frames=int(g['target_exact_zero'].sum()),passed=True))
    fixed=e.fixed_scores('W038-AutoGain',x,x,x,pair)
    rows=e.records(x,x,x,c,'autogain',fixed)['records']
    for q in rows:
        assert q['reference_zero_energy'] and not q['relative_rms_defined'] and q['relative_rms_denominator_floored']
        for title in ['common_dry','whole_output']:
            for tag in ['raw','compute','budgeted']:
                f=q['floors'][title][tag]
                assert f['channel_rms_floor_V']==f['relative_rms_floor']==0
                assert not f['fraction_of_fixed_error_energy']['defined']
                assert f['fraction_of_fixed_error_energy']['value'] is None
                assert f['fraction_of_fixed_error_energy']['zero_denominator']
                assert not f['rms_dBFS_defined'] and f['rms_dBFS'] is None
    e.verify()
    e.dump(R/'GUARD-TESTS.json',dict(complete=True,all_pass=True,checks=checks,
        zero_full_records=len(rows),undefined_fraction_and_dBFS_flags_preserved=True,
        equations_changed=False,reference_audio_read=False,retained_audio=0))
    print('W068_ZERO_GUARDS_PASS',flush=True)

if __name__=='__main__':main()
