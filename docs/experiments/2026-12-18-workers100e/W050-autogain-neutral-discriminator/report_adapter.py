"""Reporting-only recovery; original experiment.py and empty report retained."""
from pathlib import Path
import importlib.util, json, sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w050_immutable_experiment',R/'experiment.py')
E=importlib.util.module_from_spec(s);s.loader.exec_module(E)

def native(v):
    if isinstance(v,dict):return {k:native(x) for k,x in v.items()}
    if isinstance(v,list):return [native(x) for x in v]
    if isinstance(v,E.np.generic):return v.item()
    return v

def dump(p,v):
    p=Path(p)
    if p.name=='BLEND-TEST.json':p=p.with_name('BLEND-TEST-v2.json')
    text=json.dumps(native(v),indent=2,allow_nan=False)+'\n'
    with p.open('x') as f:f.write(text)

if __name__=='__main__':
    E.verify()
    f=E.read(R/'REPORTING-CORRECTION-FREEZE.json')
    assert E.sha(__file__)==f['adapter_sha256']
    assert (R/'BLEND-TEST.json').read_bytes()==b''
    E.dump=dump
    E.blend_test()
