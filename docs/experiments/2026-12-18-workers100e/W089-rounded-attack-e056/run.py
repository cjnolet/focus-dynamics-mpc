from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import hashlib
import json
import math
import shutil
import struct
import subprocess
import traceback

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0,str(ROOT))
from common import compare, dump, means, metric, module, np, read, render, score, sha

def main():
    plan = read(R/'PLAN-FREEZE.json')
    for path,digest in plan['pins'].items():
        assert sha(path) == digest,path
    assert shutil.disk_usage(R).free >= 4*1024**3
    process = subprocess.run([str(R/'minimal')],text=True,capture_output=True,timeout=180)
    (R/'minimal.stdout').write_text(process.stdout)
    (R/'minimal.stderr').write_text(process.stderr)
    engineering = json.loads(process.stdout)
    engineering['returncode'] = process.returncode
    engineering['plan_sha256'] = sha(R/'PLAN-FREEZE.json')
    engineering['mapping_examples_independent_python'] = []
    for row in engineering['public_mapping_examples']:
        v = row['physical_float']
        normalized = struct.unpack('f',struct.pack('f',math.log(v)/math.log(400.)))[0]
        physical = math.exp(normalized*math.log(400.))
        selected = max(1,min(400,math.floor(physical+.5)))
        checked = normalized==row['normalized_float'] and physical==row['public_reconstructed_double'] and selected==row['selected_ms']
        engineering['mapping_examples_independent_python'].append(dict(physical_float=v,selected_ms=selected,exact_match=checked))
    engineering['all_pass'] = bool(engineering['all_pass'] and process.returncode==0 and
        all(v['exact_match'] for v in engineering['mapping_examples_independent_python']))
    dump(R/'ENGINEERING.json',engineering)
    assert engineering['all_pass'],'ENGINEERING_VETO, no candidate scientific outputs'

    baseline = read(ROOT/'BASELINE.json')
    cases = {c['name']:c for c in baseline['cases']}
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w089_identity_host')
    identity = []
    for name in plan['primary26']:
        c = cases[name]
        assert shutil.disk_usage(R).free >= 4*1024**3
        for key in ['input','reference','baseline_output']:
            assert sha(c[key]) == c[key+'_sha256'],(name,key)
        x = np.load(c['input'],allow_pickle=False)
        reference = np.load(c['reference'],allow_pickle=False)
        expected = np.load(c['baseline_output'],allow_pickle=False)
        y,latency = render(H.Core,plan['baseline_library'],c,x)
        exact = np.array_equal(y.view(np.uint32),expected.view(np.uint32))
        scalars = score(y,reference,c)
        identical = scalars==c['baseline']
        identity.append(dict(case=name,uint32_exact=bool(exact),scalar_metadata_exact=bool(identical),
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),
            maximum_baseline_difference=float(np.max(np.abs(y.astype(float)-expected.astype(float)))),
            records=len(scalars['records']),latency_readbacks=latency,candidate_audio_saved=False))
        del x,reference,expected,y
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,all_pass=all(v['uint32_exact'] and v['scalar_metadata_exact'] for v in identity),
         coverage=len(identity),cases=identity,nonbaseline_candidate_scientific_outputs_so_far=0))
    assert all(v['uint32_exact'] and v['scalar_metadata_exact'] for v in identity),'BASELINE_IDENTITY_SETUP_VETO'
    scorer = module(ROOT/'SCORER.py','_w089_scorer')
    scorer.execute(R/'PLAN-FREEZE.json')
    result = read(R/'run/RESULT.json')
    panel = read(R/'run/PANEL.json')
    rows = {name:read(value['path']) for name,value in result['cases'].items()}
    checks = []
    for subset_name,names in [('primary26',plan['primary26']),('panel',plan['panel'])]:
        for version in ['baseline','candidate']:
            for key in ['absolute_rms','relative_rms','peak_error']:
                independent = math.fsum(rows[n][version]['records'][0][key] for n in names)/len(names)
                reported = panel['target_means' if subset_name=='primary26' else 'panel_means'][version][key]
                allowance = 8*sys.float_info.epsilon*max(abs(independent),abs(reported),1e-30)
                checks.append(dict(subset=subset_name,version=version,metric=key,fsum=independent,
                                   reported=reported,absolute_delta=abs(independent-reported),
                                   bound=allowance,pass_gate=abs(independent-reported)<=allowance))
    assert all(v['pass_gate'] for v in checks)
    dump(R/'SCALAR-AGGREGATE-AUDIT.json',dict(complete=True,all_pass=True,checks=checks,
        no_audio_rerender_or_array_reducer=True))
    for path,digest in plan['pins'].items():
        assert sha(path)==digest,path
    summary = dict(complete=True,worker='W089',verdict=result['verdict'],
        development_eligible=result['development_eligible'],production_accepted=False,
        source_epoch=plan['source_epoch'],engineering_pass=True,baseline26_uint32_and_scalars_exact=True,
        law='Attack-only exact old nearest_public_normalized; original release interpolation and physical Speed/cache unchanged.',
        primary_target_pass=result['primary_target_pass'],panel_regression_gates_pass=result['panel_regression_gates_pass'],
        target26_means=panel['target_means'],panel_means=panel['panel_means'],
        coverage=result['coverage'],full248_evaluated=result['full248_evaluated'],
        strict_losses=result['strict_losses'],material_regressions=result['material_regressions'],
        clipping_count_increases=result['clipping_count_increases'],invalid_cases=result['invalid_cases'],
        nested_means=result['nested_means'],unevaluated_groups=result['unevaluated_groups'],
        positive_delta_records=sum(any(b[k]>a[k] for k in ['absolute_rms','relative_rms','peak_error'])
            for row in rows.values() for a,b in zip(row['baseline']['records'],row['candidate']['records'])),
        finite_all_tested=not result['invalid_cases'],API_latency_zero_all_tested=True,
        original_controls_scope='Original canonical nominal physical26; seen24 actualreadback processcontrols retained. No publicreadback substitution.',
        all_primary_and_default_panel_completed=set(plan['panel'])<=set(rows),
        conditional_full248_skipped_reason=None if result['full248_evaluated'] else 'Frozen panel primary/regression qualifier failed; no wider promotion coverage claimed.',
        candidate_audio_arrays_saved=0,new_reference_calls=0,no_production_git_device_edits=True,
        integration_warning=plan['current_main_integration_requirement'],
        pins=dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),patch_sha256=sha(R/'candidate.patch'),
                  underlying_result_sha256=sha(R/'run/RESULT.json')))
    dump(R/'RESULT.json',summary)
    print('W089_DONE',summary['verdict'],'full',result['coverage']['full'],
          'strict',len(result['strict_losses']),'material',len(result['material_regressions']),
          'clips',len(result['clipping_count_increases']),flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    try:
        main()
    except BaseException as error:
        if not (R/'EXECUTION-ERROR.json').exists():
            dump(R/'EXECUTION-ERROR.json',dict(error=repr(error),traceback=traceback.format_exc()))
        raise
