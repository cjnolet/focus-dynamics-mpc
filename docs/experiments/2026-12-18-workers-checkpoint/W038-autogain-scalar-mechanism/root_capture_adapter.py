"""Prepare the frozen W038 eight-stream plan; never starts a capture host.

Usage: .venv/bin/python root_capture_adapter.py --destination NEW_DIRECTORY
The root coordinator owns this new directory and subsequent once-only capture.
"""
from pathlib import Path
import argparse, ast, importlib.util, json, shutil, sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w038_root_protocol',R/'root_protocol.py')
P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
E=P.E

def verify_original():
    E.verify_pins()
    for f,h in E.read(R/'FINAL-PINS.json')['pins'].items():assert E.sha(f)==h,f
    freeze=E.read(R/'ROOT-CAPTURE-ADAPTER-FREEZE.json')
    for f,h in freeze['pins'].items():assert E.sha(f)==h,f

def prepare(destination):
    verify_original();destination=Path(destination).resolve()
    assert not destination.exists(),'Destination must be NEW; no overwrite/retry.'
    assert shutil.disk_usage(destination.parent).free>4*1024**3
    G=E.module(E.M/'parallel20d/06-headroom-gain-oracle/common.py','_w038_adapter_schema')
    proposal=E.read(R/'CAPTURE-PROPOSAL.json');known=E.read(E.W/'oracle05-bypass-history/validation/capture-plan.json')
    destination.mkdir();inputs=destination/'inputs';inputs.mkdir();rows=[];shared={}
    for case in proposal['cases']:
        rate=case['rate']
        if rate not in shared:
            first=P.materialize(case,inputs)
            shared[rate]={k:first[k] for k in ['input','input_f32','input_sha256','input_f32_sha256']}
        row=dict(case,**shared[rate])
        row['expected_normalized_readbacks']=[G.normalized(p) for p in case['controls']]
        row['actual_exposed_core_controls']=[G.inverse(n,p) for n,p in zip(row['expected_normalized_readbacks'],case['controls'])]
        rows.append(row)
    payload=dict(reference_component=proposal['reference_component'],reference_bundle=proposal['reference_bundle'],
        reviewer_plan_sha256=E.sha(R/'PLAN-FREEZE.json'),cases=rows)
    schema=G.validate(payload,known);assert schema['all_cases_valid'] and schema['cases']==8
    # All eight descriptors and actual controls must match the prior E056 study.
    expected={}
    for pair in E.read(R/'E056-PARITY.json')['proposed_pairs']:
        knee,rate=pair['pair'].split('-r')
        for mode,p in zip(['manual','auto'],pair['expected_actual_process_controls']):expected[f'w038-{knee}-{mode}-r{rate}']=p
    assert all(c['actual_exposed_core_controls']==expected[c['name']] for c in rows)
    E.dump(destination/'capture-plan.json',payload);E.dump(destination/'SCHEMA.json',schema)
    pins={str(p):E.sha(p) for p in [destination/'capture-plan.json',destination/'SCHEMA.json']}
    for f in shared.values():
        for k in ['input','input_f32']:pins[f[k]]=E.sha(f[k])
    verify_original()
    E.dump(destination/'ADAPTER-RESULT.json',dict(complete=True,cases=8,unique_input_pairs=2,
        original_case_order_preserved=True,exact_generator_and_controls_preserved=True,
        no_capture_host_or_vendor_load=True,reference_streams_called=0,
        original_final_pins_sha256=E.sha(R/'FINAL-PINS.json'),adapter_freeze_sha256=E.sha(R/'ROOT-CAPTURE-ADAPTER-FREEZE.json'),pins=pins))
    print(str(destination/'capture-plan.json'),flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text());p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination',type=Path,required=True);a=p.parse_args();prepare(a.destination)
