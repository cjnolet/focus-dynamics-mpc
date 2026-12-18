from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,collections,datetime,json,shutil,subprocess
import numpy as np
R=Path(__file__).resolve().parent
ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump
ORIGINAL='static constexpr float detectorScale=1.00953175f;'

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    baseline=read(ROOT/'BASELINE.json')
    prior=read(ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    assert sha(baseline['library'])==baseline['library_sha256']
    original=(C.SOURCE/'include/focus/dynamics.hpp').read_text();assert original.count(ORIGINAL)==1
    groups=collections.defaultdict(list);scalar_only=[]
    paths=subprocess.check_output(['rg','--files',str(ROOT.parent)],text=True).splitlines()
    import re
    pattern=r'static constexpr float detectorScale\s*=\s*[^;]+;'
    for item in paths:
        p=Path(item)
        if p.name!='dynamics.hpp' or p.is_relative_to(R):continue
        text=p.read_text();assign=tuple(re.findall(pattern,text))
        groups[assign].append(dict(path=str(p),sha256=sha(p)))
        if assign and text!=original and re.sub(pattern,'DETECTOR_SCALE',text)==re.sub(pattern,'DETECTOR_SCALE',original):
            other={}
            for q in (C.SOURCE/'include/focus').glob('*.hpp'):
                if q.name=='dynamics.hpp':continue
                candidate=p.with_name(q.name)
                other[q.name]=candidate.exists() and sha(candidate)==sha(q)
            scalar_only.append(dict(path=str(p),assignments=list(assign),all_other_headers_current=all(other.values()),other_headers=other))
    duplicate=[x for x in scalar_only if x['all_other_headers_current']]
    novelty=dict(complete=True,scanned_headers=sum(map(len,groups.values())),assignment_groups=[dict(assignments=list(k),files=v) for k,v in groups.items()],scalar_only_prior_sources=scalar_only,identical_current_E056_scalar_calibration_found=bool(duplicate),distinction='Prior20d16 analytically changes per-band center/energy/overlap normalization, detector time frequency, or instantaneous whole-bank vector projection. W015/W025/W030 change timing. This changes ONLY the existing global constexpr float detectorScale after unchanged rectified analysis, preserving every analysis, envelope timing, curve, gain, shelf and control expression. No exact current-E056 scalar calibration found.')
    dump(R/'NOVELTY-INVENTORY.json',novelty)
    assert not duplicate,'Prior identical current-E056 scalar-only model exists; report duplicate without new science.'
    shutil.copytree(C.SOURCE/'include',R/'prototype/include')
    training=prior['training_cases'];panel=prior['reserved_panel'];by={c['name']:c for c in baseline['cases']}
    assert len(training)==4 and len(panel)==19 and not set(c['name'] for c in training).intersection(panel)
    files=[R/n for n in ['prepare.py','run.py','minimal.cpp','engineering.cpp','audit.py','finalize.py','PREFLIGHT.json','NOVELTY-INVENTORY.json']]
    files += [ROOT/n for n in ['BASELINE.json','common.py','SCORER.py','CHARTER.md','W025-common-envelope-time-scale/PLAN-FREEZE.json','W011-early-late-discriminator/REPORT.md','W015-attack-scale-calibration/REPORT.md','W025-common-envelope-time-scale/REPORT.md','oracle02-fast/ROOT-ORACLE-FREEZE.json','oracle02-fast/RESULTS.json']]
    files += [ROOT.parent/'parallel20d'/n for n in ['CHARTER.md','HARNESS-PREFLIGHT.md','16-analysis-normalization/REPORT.md','16-analysis-normalization/DERIVATION.md']]
    files += [Path(baseline['library']),Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [C.SOURCE/'tests'/n for n in ['live_dynamics.cpp','live_controls_observed.cpp','live_stability.cpp']]
    pins={str(p):sha(p) for p in files};pins.update(baseline['source_pins'])
    for c in training:
        key='reference_raw' if c['reference_format']=='raw_float32' else 'reference'
        for k in ['input',key]:assert sha(c[k])==c[k+'_sha256'];pins[c[k]]=c[k+'_sha256']
    for name in panel:
        c=by[name]
        for k in ['input','reference']:assert sha(c[k])==c[k+'_sha256'];pins[c[k]]=c[k+'_sha256']
    for p in (R/'prototype/include').rglob('*'):
        if p.is_file():pins[str(p)]=sha(p)
    plan=dict(complete=True,worker='W032',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
      hypothesis='One global detector magnitude normalization may differ after accepted E056. Late SIDE h0 is currently more attenuated and timing-only calibrations fail broad protection.',
      model=dict(parameter='existing constexpr float detectorScale',bounds=[.9,1.1],baseline_cpp='1.00953175f',baseline_coordinate=1.00953175,baseline_actual_float=float(np.float32(1.00953175)),baseline_float_bits=int(np.float32(1.00953175).view(np.uint32)),equation='instantaneous=abs(analysis[b].process(mid))*double(detectorScale); only constexpr float detectorScale changes.',cpp_template='static constexpr float detectorScale=ACTUAL_BINARY32_ROUNDTRIP_LITERALf;',scope='One global positive scalar for every band, rate, signal and control. All analysis/transient/tables/envelope/gain/curves/shelves/controls remain exact source; no new state/allocation/FIFO/latency.',float_identity='Search coordinate binary64 in[.9,1.1]; actual constant is nearest binary32, including normal half-ULP endpoint rounding. Record requested coordinate, actual float value/bits, decimal roundtrip f literal, header/library SHA for each trial. Baseline uses exact original literal/source/library.',static_domain='Scale is finite positive in rounded[.9,1.1]. Finite rectified analysis times this finite scale is nonnegative. Unchanged coefficients0<c<1 yield bounded convex envelope updates for finite nonoverflowing inputs; unchanged gain clamp bounds bandGain[1e-20,1]. No claim that arbitrary huge finite audio cannot overflow upstream.'),
      training_cases=training,training_objective=prior['training_objective'],
      optimizer=dict(bounds=[.9,1.1],evaluations=16,method='Fixed-budget golden section, no global optimality guarantee.',order='Original baseline1.00953175, lower.9, upper1.1; two initial golden interiors then11 updates =13golden evaluations,16total.',branch='fc<=fd retains lower interval on ties.',selection='Minimum finite observed objective; exact objective ties choose earliest trial index. No fallback after reserved results.',weak_identifiability='(maxloss-minloss)/baselineloss<1e-5 flagged.'),
      reserved_panel=panel,reserved_target_cases=prior['reserved_target_cases'],panel_overlap=prior['panel_overlap'],prospective_target=prior['prospective_target'],gates=prior['gates'],candidate_freeze='Exact selected float/source/library/patch/minimal binary frozen after16training evaluations before any reserved output.',
      engineering=dict(required_before_science='Parse scripts, strict JSON; compile minimal baseline and both bound constants; positive/finite/domain, procedural finite output and Threshold0 neutral onset/API0; baseline original source and immutable CAPI identity. No advanced suite before scientific qualification.',conditional='Only if19reserved target+strict/material/clip/means qualify: original coefficient/interpolation/recurrence, partitions/reset and Live tests normal+ASanUBSan, then conditional248; root owns native387/ARM/state/UI/fresh acceptance.',rates=[8000,44100,48000,88200,96000,192000]),
      protocol=prior['protocol'],storage=prior['storage'],data_scope=prior['data_scope'],new_reference_calls=0,production_edits=0,native_wrapper_edits=0,device_actions=0,git_actions=0,pins=pins)
    for name in ['prepare.py','run.py','audit.py','finalize.py']:ast.parse((R/name).read_text())
    json.dumps(dict(scalar=float(np.float32(.9)),bits=int(np.float32(.9).view(np.uint32)),flag=True),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',plan)
    print('W032_FROZEN',sha(R/'PLAN-FREEZE.json'),novelty['scanned_headers'],len(panel),flush=True)
if __name__=='__main__':main()
