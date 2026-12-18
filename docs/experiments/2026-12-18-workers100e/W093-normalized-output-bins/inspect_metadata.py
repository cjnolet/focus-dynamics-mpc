"""Metadata only: no audio arrays or candidate prediction imports/reads."""
from pathlib import Path
import hashlib,json,struct,datetime
R=Path(__file__).resolve().parent
W=R.parent
S=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
f32=lambda v:struct.unpack('<f',struct.pack('<f',v))[0]
bits=lambda v:hex(struct.unpack('<I',struct.pack('<f',v))[0])
paths=[W/'W059-output-quantization/HOLDOUT-PROPOSAL.json',W/'oracle09-output-quantization-holdout/ACQUISITION-RESULT.json',W/'W062-output-quantization-holdout/RESULT.json',W/'W062-output-quantization-holdout/SUMMARY.json',W.parent/'parallel20d/06-headroom-gain-oracle/common.py',S/'plugin/processor.cpp',S/'mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp']
proposal=read(paths[0]); capture=read(paths[1]); rows=[]
for c,rec in zip(proposal['cases'],capture['cases']):
    hostpath=W/'oracle09-output-quantization-holdout/reference'/f"{c['name']}-HOST-REPORT.json"
    paths.append(hostpath)
    host=read(hostpath)
    assert len(host['cases'])==1
    h=host['cases'][0]
    for i,(p,act,evt) in enumerate(zip(c['controls'],rec['actual_process_controls'],h['events'])):
        r=evt['readbacks']['output']; n=f32(.5+p['output']/(60. if p['output']<=0 else 48.))
        inv64=(n-.5)*(60. if n<=.5 else 48.)
        actual=f32(inv64)
        assert n==c['expected_normalized_readbacks'][i]['output']==f32(r['normalized_requested'])==f32(r['normalized_readback'])
        assert actual==act['output']==c['actual_exposed_core_controls'][i]['output']
        assert actual==f32(r['inverse_physical_readback'])
        rows.append(dict(case=c['name'],segment=i,nominal=p['output'],public_normalized=n,public_normalized_hex=bits(n),inverse64=inv64,actual_plain32=actual,plain32_hex=bits(actual),nominal_equals_actual=p['output']==actual,physical_decimal_half_exact=abs(actual)*10.%1.==.5,public_display=r['display_readback']))
result=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),metadata_only_before_scientific_freeze=True,audio_arrays_read=0,rows=rows,public_mapping='oracle Waves Output: n=f32(.5+p/(60 if p<=0 else48)); public inverse64=(n-.5)*(60 if n<=.5 else48); core p=f32(inverse64).',mapping_distinction='The proposed positive linear bin coordinate (p+30)/54 is not the oracle public normalized readback. Desktop factory also sets a JUCE skew centre0; MPC declares floatParam bounds[-30,24]. An origin-based linear ordinal is a new hypothesis, not a measured identity of these public maps.',exact_physical_tie_values=sorted({r['actual_plain32'] for r in rows if r['physical_decimal_half_exact']}),pins={str(p):sha(p) for p in paths})
with (R/'METADATA-AUDIT.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'mapping':result['public_mapping'],'exact_ties':result['exact_physical_tie_values'],'rows':rows[:23]},indent=2))
