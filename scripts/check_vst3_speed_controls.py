#!/usr/bin/env python3
"""Check actual Focus VST3 Speed state at legal grid and off-grid requests.

Uses public parameter setters and the existing own-Focus state decoder. No
audio arrays, device, reference plugin or DSP render is needed. Run from a
repository checkout, or pass --source-root when running a standalone copy.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

def load_controls(root):
    path=root/'scripts/vst3_controls.py'
    spec=importlib.util.spec_from_file_location('_focus_public_controls',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def existing_state_reader(root,keys):
    # validate_vst3.py has module-scope rendering. Reuse only its pure existing
    # decoder functions, so importing its main validation is unnecessary.
    path=root/'scripts/validate_vst3.py'
    names={'require','juce_xml','component_bytes','physical_state'}
    definitions=[n for n in ast.parse(path.read_text()).body
                 if isinstance(n,ast.FunctionDef)and n.name in names]
    if {n.name for n in definitions}!=names:
        raise ValueError('Existing own-Focus state decoder functions changed')
    namespace={'struct':struct,'ET':ET,'AUDIO_KEYS':set(keys)}
    exec(compile(ast.Module(body=definitions,type_ignores=[]),str(path),'exec'),namespace)
    return namespace['physical_state']

def binary32(value):
    return struct.unpack('<f',struct.pack('<f',value))[0]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--all-grid',action='store_true',help='Check all39901 established0.01ms positions')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    controls=load_controls(args.source_root)
    physical_state=existing_state_reader(args.source_root,controls.PARAMETER_KEYS)
    from dsp_lab.hosts import load_plugin
    plugin=load_plugin(str(args.plugin.resolve()))
    if set(plugin.parameters)!=controls.PARAMETER_KEYS:
        raise ValueError('Expected the twelve public Focus desktop audio controls')
    grid=[k/100 for k in range(100,40001)]if args.all_grid else [1.,1.49,1.5,2.5,3.5,7.,10.,17.3,233.,399.99,400.]
    offgrid=[1.499,1.501,2.499,2.501,3.499,3.501]
    rows=[];failures=[];exposed_offgrid=[]
    for kind,requests in [('established_grid',grid),('offgrid',offgrid)]:
        for requested in requests:
            raw=controls.normalized_from_physical('speed',requested)
            plugin.parameters['speed'].raw_value=raw
            actual=physical_state(plugin)['speed']
            tolerance=max(2e-6,abs(requested)*5e-7)
            passed=binary32(actual)==binary32(requested)if kind=='established_grid'else abs(actual-requested)<=tolerance
            row={'kind':kind,'requested_ms':requested,'actual_state_ms':actual,'actual_state_binary32_ms':binary32(actual),'requested_raw':raw,'pass':passed}
            rows.append(row)
            if not passed:failures.append(row)
            if kind=='offgrid':exposed_offgrid.append(actual)
    distinct=len(set(exposed_offgrid))==len(offgrid)
    report={'pass':not failures and distinct,'grid_requests':len(grid),'offgrid_requests':len(offgrid),
            'offgrid_states_all_distinct':distinct,'failures':failures,
            'all_original_parameter_keys_preserved':True,'audio_or_reference_or_device_used':False,
            'helper_sha256':hashlib.sha256((args.source_root/'scripts/vst3_controls.py').read_bytes()).hexdigest(),
            'existing_state_decoder_sha256':hashlib.sha256((args.source_root/'scripts/validate_vst3.py').read_bytes()).hexdigest(),
            'rows':rows}
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ['rows','failures']},indent=2))
    return 0 if report['pass']else 1

if __name__=='__main__':
    raise SystemExit(main())
