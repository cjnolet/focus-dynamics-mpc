"""Independent standard-library full/prefix reduction; no DSP/scorer imports."""
from pathlib import Path
from array import array
import hashlib, json, math, struct

R = Path(__file__).resolve().parent
C = R.parent/'oracle08-fullwet-equal-target-attempt2'
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
f32 = lambda x: struct.unpack('f', struct.pack('f', x))[0]

def metric(y, z):
    ep = math.fsum((a-b)*(a-b) for a,b in zip(y,z))
    rp = math.fsum(b*b for b in z)
    peak = max(abs(a-b) for a,b in zip(y,z))
    return dict(relative_rms=math.sqrt(ep)/max(math.sqrt(rp),1e-20),
                absolute_rms=math.sqrt(ep/len(y)), peak_error=peak)

def main():
    result = read(C/'REFERENCE-RESULT.json')
    manifest = read(C/'ACQUISITION-RESULT.json')
    proposal = read(R/'CAPTURE-PROPOSAL.json')
    rows = {c['name']: c for c in manifest['cases']}
    out = []
    for pair in proposal['pairs']:
        ys = []
        for mode in ['manual','auto']:
            row = rows[pair[mode]]
            assert sha(row['reference_raw']) == row['reference_raw_sha256']
            raw = array('f')
            raw.frombytes(Path(row['reference_raw']).read_bytes())
            assert len(raw) == 8*pair['rate'] and all(math.isfinite(x) for x in raw)
            ys.append(raw)
        tm, ta = pair['manual_table_target'], pair['auto_table_target']
        q = math.exp(-1/(pair['rate']*.020))
        predicted = array('f')
        for i in range(len(ys[0])//2):
            power = q**(i+1)
            ratio = (ta+(1-ta)*power)/(tm+(1-tm)*power)
            predicted.append(f32(max(-.99,min(.99,ratio*ys[0][2*i]))))
            predicted.append(f32(max(-.99,min(.99,ratio*ys[0][2*i+1]))))
        for label, end in [('full', len(predicted)), ('side_prefix', 4*pair['rate'])]:
            values = metric(predicted[:end],ys[1][:end])
            original = next(x for x in result['pairs'][pair['name']]['records'] if x['label']==label and x['quantity']=='stereo')
            delta = {k: abs(values[k]-original[k]) for k in values}
            assert delta['relative_rms'] <= 1e-10 and delta['absolute_rms'] <= 1e-12 and delta['peak_error'] <= 1e-8,delta
            out.append(dict(pair=pair['name'], label=label, recomputed=values, absolute_differences=delta))
    prefix = [x for x in out if x['label']=='side_prefix']
    guards = [x['recomputed']['relative_rms']<=1e-4 and x['recomputed']['peak_error']<=1e-6 for x in prefix]
    assert not all(guards) and result['decision']['status']=='INCONCLUSIVE_GUARD_FAILURE'
    audit = dict(complete=True, worker='W055', all_pass=True,
                 scope='Independent full/prefix stereo reductions using closed-form known control states, float32 product rounding and math.fsum; no experiment/DSP/NumPy helper imported.',
                 reductions=out, independently_confirmed_prefix_guards=guards,
                 original_formal_verdict=result['decision']['status'],
                 audited_manifest_sha256=sha(C/'ACQUISITION-RESULT.json'),
                 audited_result_sha256=sha(C/'REFERENCE-RESULT.json'),
                 no_model_or_gate_change=True, no_new_reference_calls=True)
    with (R/'REFERENCE-INDEPENDENT-AUDIT.json').open('x') as f:
        f.write(json.dumps(audit,indent=2,allow_nan=False)+'\n')
    print('W055_AUDIT_PASS', len(out), 'prefixguards',guards)

if __name__=='__main__':
    main()
