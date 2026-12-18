from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, json, math, re, shutil, subprocess
import numpy as np
R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
read, sha, dump = C.read, C.sha, C.dump
ORIGINAL = 'timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(ROOT/'BASELINE.json')
    prior = read(ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json')
    for p,h in baseline['source_pins'].items(): assert sha(p)==h,p
    assert sha(baseline['library'])==baseline['library_sha256']
    groups = collections.defaultdict(list)
    paths = subprocess.check_output(['rg','--files',str(ROOT.parent.parent)],text=True).splitlines()
    for item in paths:
        p=Path(item)
        if p.name!='dynamics.hpp' or p.is_relative_to(R): continue
        lines=tuple(s.strip() for s in p.read_text().splitlines() if 'timeFactor[b]=' in s or 'timeFactor[b] =' in s)
        groups[lines].append(dict(path=str(p),sha256=sha(p)))
    pivot_assignments=[]
    for lines,files in groups.items():
        for line in lines:
            for expression in re.findall(r'sqrt\(([^()]*)/frequency\[b\]\)',line):
                if expression!='500.f':pivot_assignments.append(dict(line=line,files=files))
    novelty = dict(complete=True,scanned_headers=sum(map(len,groups.values())),
        assignment_patterns=[dict(lines=list(k),files=v) for k,v in groups.items()],
        exact_prior_pivot_model_found=bool(pivot_assignments),suspect_pivot_assignments=pivot_assignments,
        distinction='W034 varies only the physical sqrt pivot F, exponent exactly.5. W030 varies the low-frequency exponent with pivot fixed500; W033 caps that different exponent model; W025 scales every band attack and release globally. F>=125 and<=4000, all bands at/above F retain timeFactor1. No identical varying-pivot model found in all available measurement dynamics headers.')
    assert not novelty['exact_prior_pivot_model_found'], 'Prior non500 sqrt pivot requires review'
    dump(R/'NOVELTY-INVENTORY.json',novelty)
    shutil.copytree(C.SOURCE/'include', R/'prototype/include')
    assert (R/'prototype/include/focus/dynamics.hpp').read_text().count(ORIGINAL)==1
    files=[Path(__file__).resolve(),R/'run.py',R/'minimal.cpp',R/'engineering.cpp',R/'PREFLIGHT.json',R/'preflight.py',R/'audit.py',R/'finalize.py',R/'NOVELTY-INVENTORY.json',
        ROOT/'BASELINE.json',ROOT/'common.py',ROOT/'SCORER.py',ROOT/'CHARTER.md',
        ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json',
        ROOT/'oracle02-fast/ROOT-ORACLE-FREEZE.json',ROOT/'oracle02-fast/RESULTS.json',
        ROOT.parent/'parallel20d/CHARTER.md',ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md',
        Path(baseline['library']),Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [ROOT/f/'REPORT.md' for f in ['W003-fast-dynamics','W015-attack-scale-calibration','W025-common-envelope-time-scale','W030-low-frequency-time-exponent']]
    pins={str(p):sha(p) for p in files};pins.update(baseline['source_pins'])
    training=prior['training_cases'];panel=prior['reserved_panel'];by={c['name']:c for c in baseline['cases']}
    assert len(training)==4 and len(panel)==19
    assert not set(c['name'] for c in training).intersection(panel)
    for c in training:
        key='reference_raw' if c['reference_format']=='raw_float32' else 'reference'
        for k in ['input',key]:
            assert sha(c[k])==c[k+'_sha256'];pins[c[k]]=c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);assert x.dtype==np.float32 and x.shape[1]==2;del x
    for name in panel:
        for k in ['input','reference']:
            c=by[name];assert sha(c[k])==c[k+'_sha256'];pins[c[k]]=c[k+'_sha256']
    for p in (R/'prototype/include').rglob('*'):
        if p.is_file():pins[str(p)]=sha(p)
    plan=dict(complete=True,worker='W034',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=baseline['main_commit'],
        hypothesis='Moving the existing sqrt envelope-time pivot can improve near1kHz fast/deep transitions without globally slowing every high band; slope and all coefficient laws remain exact.',
        model=dict(parameter='F_hz_binary32',bounds=[125.,4000.],baseline=500.,
            equation='timeFactor[b]=max(1.f,sqrt(F_binary32/frequency[b])); exponent exactly.5; float division, std::sqrt float and float storage unchanged. F500 uses exact original source/library.',
            scope='Only the existing500.f numerator literal changes. Frequency grid, analysis, both attack/release laws/floor/storage/interpolation, envelope state/curve/shelf/routing unchanged. All frequencies>=F produce exactly1.f and original coefficient tables. No added state/FIFO/allocation/latency.',
            cpp_template='timeFactor[b]=std::max(1.f,std::sqrt(EXACT_BINARY32_HEX_LITERAL/frequency[b]));',
            actual_value='Optimizer coordinates are binary64 log2(F). Requested2**coordinate is rounded once to binary32. Pin requested coordinate/value, actual float value/uint32bits/exact hex float literal, source and library for each evaluation. Baseline and bounds use exact500/125/4000.',
            static_domain='All16 stored frequencies are positive finite. F in[125,4000] yields finite1<=timeFactor<=sqrt(4000/minFrequency); all f>=F give1. At sr in[8000,192000],ms in[1,400], original taus are positive finite and0<c<1; unchanged convex interpolation and E+=(x-E)c preserve nonnegative finite detector intervals. Physical tau ratio remains max(10,2ms)/ms.'),
        training_cases=training,training_objective=prior['training_objective'],
        optimizer=dict(physical_bounds=[125.,4000.],coordinate='log2(F_hz)',coordinate_bounds=[math.log2(125.),math.log2(4000.)],evaluations=16,method='Fixed-budget golden section in LOG2F; heuristic, no global optimum guarantee.',
            order='baseline500, lower125, upper4000, two log2 golden interiors then11updates =13golden evaluations. Exactly16total.',
            branch='fc<=fd retains lower interval on ties.',selection='Earliest finite observed argmin by(objective,trialindex). No post-reserved fallback.',
            weak_identifiability='(maxloss-minloss)/baselineloss<1e-5 flagged.'),
        reserved_panel=panel,reserved_target_cases=prior['reserved_target_cases'],panel_overlap=prior['panel_overlap'],
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
        gates=prior['gates'],candidate_freeze='Freeze selected actual binary32 pivot/source/library/patch after16training evaluations before any reserved output.',
        engineering=dict(required_before_reserved='Before science: baseline source/library pins plus baseline/bounds minimal C++ checks across6rates. Before reserved: all4 baseline training scalar scores exact and selected minimal C++ checks across6rates for finite/domain/highband table identity, threshold0 neutral onset/API0. Initial science before expensive engineering allowed.',
            conditional='ONLY if reserved target+strict/material/clip/means qualify: full analytic coefficients/interpolation/closedform recurrence, blocks/reset and original Live tests normal+ASanUBSan, then conditional248; root still owns native387/ARM/state/UI/freshacceptance.',rates=[8000,44100,48000,88200,96000,192000]),
        protocol=prior['protocol'],storage=prior['storage'],data_scope=prior['data_scope'],
        new_reference_calls=0,production_edits=0,native_wrapper_edits=0,device_actions=0,git_actions=0,pins=pins)
    for name in ['prepare.py','run.py','audit.py','finalize.py']:ast.parse((R/name).read_text())
    json.dumps(dict(scalar=float(np.float32(.5)),zero_flag=True),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',plan)
    print('W034_FROZEN',sha(R/'PLAN-FREEZE.json'),novelty['scanned_headers'],len(panel),flush=True)
if __name__=='__main__':main()
