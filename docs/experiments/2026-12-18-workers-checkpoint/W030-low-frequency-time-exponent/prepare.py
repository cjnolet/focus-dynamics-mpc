from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, collections, datetime, json, shutil, subprocess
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
    paths = subprocess.check_output(['rg','--files',str(ROOT.parent)],text=True).splitlines()
    for item in paths:
        p=Path(item)
        if p.name!='dynamics.hpp' or p.is_relative_to(R): continue
        lines=tuple(s.strip() for s in p.read_text().splitlines() if 'timeFactor[b]=' in s or 'timeFactor[b] =' in s)
        groups[lines].append(dict(path=str(p),sha256=sha(p)))
    novelty = dict(complete=True,scanned_headers=sum(map(len,groups.values())),
        assignment_patterns=[dict(lines=list(k),files=v) for k,v in groups.items()],
        exact_prior_beta_model_found=any(any('pow(' in s for s in k) for k in groups),
        distinction='W015 scales attack globally; W025 scales attack and release globally. W030 changes only the low-frequency exponent of the existing timeFactor, preserving all f>=500Hz exactly and all original coefficient tables/interpolation/state laws. Prior analytic Speed changes interpolation; detector models change state law. No duplicated beta calibration found in scanned timeFactor assignments.')
    assert not novelty['exact_prior_beta_model_found'], 'Prior pow timeFactor requires review'
    dump(R/'NOVELTY-INVENTORY.json',novelty)
    shutil.copytree(C.SOURCE/'include', R/'prototype/include')
    assert (R/'prototype/include/focus/dynamics.hpp').read_text().count(ORIGINAL)==1
    files=[Path(__file__).resolve(),R/'run.py',R/'minimal.cpp',R/'engineering.cpp',R/'PREFLIGHT.json',R/'audit.py',R/'finalize.py',R/'NOVELTY-INVENTORY.json',
        ROOT/'BASELINE.json',ROOT/'common.py',ROOT/'SCORER.py',ROOT/'CHARTER.md',
        ROOT/'W025-common-envelope-time-scale/PLAN-FREEZE.json',
        ROOT/'oracle02-fast/ROOT-ORACLE-FREEZE.json',ROOT/'oracle02-fast/RESULTS.json',
        ROOT.parent/'parallel20d/CHARTER.md',ROOT.parent/'parallel20d/HARNESS-PREFLIGHT.md',
        Path(baseline['library']),Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    files += [ROOT/f/'REPORT.md' for f in ['W003-fast-dynamics','W015-attack-scale-calibration','W025-common-envelope-time-scale']]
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
    plan=dict(complete=True,worker='W030',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        baseline_commit=baseline['main_commit'],
        hypothesis='A frequency-dependent time correction confined below500Hz may preserve already accurate high bands while improving fast/deep multitone transitions; global tau scaling failed W015/W025.',
        model=dict(parameter='beta',bounds=[0.,1.5],baseline=.5,
            equation='timeFactor[b]=max(1,float(pow(float(500.f/frequency[b]),double(beta)))) with current stored float frequencies. beta=.5 uses EXACT original max(1.f,sqrt(500.f/frequency[b])) source/library.',
            scope='Only one timeFactor preparation assignment changes. Frequency grid, analysis, original attack/release table expressions/floor/storage/interpolation, envelope state/curve/shelf/routing remain exact. All frequencies>=500Hz produce exactly1.f for beta>=0, so their coefficient tables are unchanged. No added state/FIFO/allocation/latency.',
            cpp_template='timeFactor[b]=std::max(1.f,float(std::pow(500.f/frequency[b],BETA_DOUBLE_LITERAL)));',
            static_domain='All16 fixed frequencies are positive finite. beta in[0,1.5] yields finite timeFactor>=1; highbands exactly1; sr in[8000,192000] and ms in[1,400] yield positive finite tau and0<c<1. Existing convex interpolation and E+=(x-E)c preserve the nonnegative finite detector interval. Release/attack physical tau ratio remains max(10,2ms)/ms.'),
        training_cases=training,training_objective=prior['training_objective'],
        optimizer=dict(bounds=[0.,1.5],evaluations=16,method='Fixed-budget golden section; heuristic, no global optimum guarantee.',
            order='baseline beta.5, lower0, upper1.5, two golden interiors then11 updates =13golden evaluations. Exactly16total.',
            branch='fc<=fd retains lower interval on ties.',selection='Minimum finite observed objective; ties abs(beta-.5) then trialindex. No post-reserved fallback.',
            weak_identifiability='(maxloss-minloss)/baselineloss<1e-5 flagged.'),
        reserved_panel=panel,reserved_target_cases=prior['reserved_target_cases'],panel_overlap=prior['panel_overlap'],
        prospective_target=dict(min_absolute_rms_fraction=.01,min_relative_rms_fraction=.01),
        gates=prior['gates'],candidate_freeze='Freeze selected beta/source/library/patch after16training evaluations before any reserved output.',
        engineering=dict(required_before_reserved='Baseline exact source/library and all4 training scalar scores; minimal selected C++ checks across6rates for finite/domain/highband table identity, threshold0 neutral onset/API0. Initial science before expensive engineering allowed.',
            conditional='ONLY if reserved target+strict/material/clip/means qualify: full analytic coefficients/interpolation/closedform recurrence, blocks/reset and original Live tests normal+ASanUBSan, then conditional248; root still owns native387/ARM/state/UI/freshacceptance.',rates=[8000,44100,48000,88200,96000,192000]),
        protocol=prior['protocol'],storage=prior['storage'],data_scope=prior['data_scope'],
        new_reference_calls=0,production_edits=0,native_wrapper_edits=0,device_actions=0,git_actions=0,pins=pins)
    for name in ['prepare.py','run.py','audit.py','finalize.py']:ast.parse((R/name).read_text())
    json.dumps(dict(scalar=float(np.float32(.5)),zero_flag=True),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',plan)
    print('W030_FROZEN',sha(R/'PLAN-FREEZE.json'),novelty['scanned_headers'],len(panel),flush=True)
if __name__=='__main__':main()
