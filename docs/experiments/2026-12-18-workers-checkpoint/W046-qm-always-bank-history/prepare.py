from pathlib import Path
import ast
import datetime
import difflib
import hashlib
import json
import shutil
import subprocess

R = Path(__file__).resolve().parent
B = R.parent
W31 = B/'W031-qm-dense-bank-boundary'
W42 = B/'W042-qm-control-history-limits'
W36 = B/'W036-qm-recent-native-acceptance'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

assert not (R/'PLAN-FREEZE.json').exists()
assert shutil.disk_usage(R).free > 4*1024**3
for name in ['run.py', 'prepare.py', 'qualified.py']:
    ast.parse((R/name).read_text())
json.dumps(dict(finite=1., undefined=None), allow_nan=False)
p31, p42 = read(W31/'PLAN-FREEZE.json'), read(W42/'PLAN-FREEZE.json')
assert sha(W31/'candidate/include/focus/dynamics.hpp') == 'f75a66223a5c12a7da1dbbe5a185551c9f154402c4673aae554849febae9c603'
shutil.copytree(W31/'candidate/include', R/'candidate/include')
original = (R/'candidate/include/focus/dynamics.hpp').read_text()
removed = '''        const double at=(analytic+30.)*64./54.;
        const auto lo=std::min(std::size_t(63),std::size_t(std::max(0.,std::floor(at))));
        const double epsilon=1e-6*std::max(inputPower,1e-30);
        if(virtualClipLoss[lo]<=epsilon && virtualClipLoss[lo+1]<=epsilon) {
            if(authority)*authority=1;return analytic;
        }
'''
assert original.count(removed) == 1
candidate = original.replace(removed, '').replace(
    '// Authority:1 exact analytic,2 first upward bracket,3 low endpoint,4 high endpoint.',
    '// Authority:2 first upward bracket,3 low endpoint,4 high endpoint; analytic is never selected.')
(R/'candidate/include/focus/dynamics.hpp').write_text(candidate)
def patch(a, b):
    return ''.join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
(R/'always-bank-only.patch').write_text(patch(original, candidate))
baseline_header = Path(read(B/'BASELINE.json')['source'])/'include/focus/dynamics.hpp'
(R/'candidate.patch').write_text(patch(baseline_header.read_text(), candidate))
for name in ['host.cpp', 'observer.cpp']:
    shutil.copyfile(W31/name, R/name)
WR = Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
(R/'source'/WR.parent).mkdir(parents=True)
shutil.copyfile(W36/'source'/WR, R/'source'/WR)
shutil.copytree(R/'candidate/include', R/'source/include')
for name in ['acceptance.cpp', 'cases.hpp']:
    shutil.copyfile(W36/name, R/name)
flags = ['clang++', '-std=c++17', '-isysroot', 'SDKROOT',
    '-isystem', 'SDKROOT/usr/include/c++/v1',
    '-O3', '-dynamiclib', '-DQM_COVARIANCE=1', '-I'+str(R/'candidate/include')]
builds = []
for name, argv in [('library', flags+[R/'host.cpp', '-o', R/'candidate/library.dylib']),
                   ('observer', flags+[R/'observer.cpp', '-o', R/'observer.dylib'])]:
    argv = [str(v) for v in argv]
    p = subprocess.run(argv, capture_output=True, text=True)
    (R/(name+'-compile.stdout')).write_text(p.stdout)
    (R/(name+'-compile.stderr')).write_text(p.stderr)
    builds.append(dict(name=name, argv=argv, returncode=p.returncode))
    assert p.returncode == 0, p.stderr
dump(R/'BUILD.json', dict(before_any_outputs=True, commands=builds))
model = dict(name='W031_65', experiment_name='W046_always65', source=str(R/'candidate'),
    library=str(R/'candidate/library.dylib'), library_sha256=sha(R/'candidate/library.dylib'),
    observer=str(R/'observer.dylib'), nodes=65)
cases = dict(history8=p42['cases'], **p31['cases'])
for group, values in cases.items():
    for c in values:
        c.setdefault('seed', 0)
assert {g:len(v) for g,v in cases.items()} == dict(history8=8, kink16=16, strong8=8, known40=40)
unused = read(W31/'NONCLICK-PLAN.json')
unused.update(out=str(R/'nonclick248'), library=model['library'], pins={model['library']:model['library_sha256']})
dump(R/'NONCLICK-PLAN.json', unused)
prior_failures = dict(W031_strong_future=read(W31/'RESULT.json')['strong8'],
    W042_context=read(W42/'RESULT.json'),
    W031_threshold_prior=read(W42/'PRIOR-THRESHOLD-FUTURE-MISSES.json'),
    all_exact_prior_files_retained=True, no_prior_gate_waiver=True)
dump(R/'PRIOR-FAILURES-AND-CONTEXT.json', prior_failures)
paths = [p for p in R.rglob('*') if p.is_file()]
paths += [B/'CHARTER.md', B/'BASELINE.json', B/'SCORER.py', B/'common.py',
    B.parent/'parallel20d/CHARTER.md', B.parent/'parallel20d/HARNESS-PREFLIGHT.md', baseline_header]
for folder, names in [(W31, ['PLAN-FREEZE.json','RESULT.json','REPORT.md','run.py','host.cpp','observer.cpp','scope.dylib']),
    (W42, ['PLAN-FREEZE.json','RESULT.json','REPORT.md','run.py','meter.cpp','meter.dylib','ENDPOINT-FEASIBILITY.json','PRIOR-THRESHOLD-FUTURE-MISSES.json']),
    (W36, ['PLAN-FREEZE.json','RESULT.json','REPORT.md','cases.hpp','acceptance.cpp']),
    (B/'W026-qm-clipped-counterfactual-bank', ['run.py','PLAN-FREEZE.json','scope.dylib']),
    (B/'W028-qm-bank-error-decomposition', ['run.py']),
    (B/'W023-quickmatch-limiting-witness', ['run.py']),
    (B/'W008-quickmatch-signbit', ['PLAN-FREEZE.json','FUNCTIONAL-RESULT.json'])]:
    paths += [folder/n for n in names]
paths += list((W31/'candidate/include').rglob('*.hpp'))
for group, values in cases.items():
    for c in values:
        paths.append((W42 if group == 'history8' else W31)/'cases'/(c['id']+'.json'))
        if group == 'history8':
            paths.append(W42/'endpoints'/(c['id']+'.json'))
        elif group == 'strong8':
            paths.append(B/'W026-qm-clipped-counterfactual-bank/functional-cases'/(c['id']+'.json'))
        elif group == 'known40':
            assert sha(c['input']) == c['input_sha256']
            paths.append(Path(c['input']))
SDK = Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk/framework')
paths += [SDK/n for n in ['mpc_plugin.h','mpc_vst2_abi.h','mpc_resources.h']]
plan = dict(worker='W046', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    before_any_scientific_outputs=True, new_model_count=1, model=model, cases=cases,
    scope=str(W31/'scope.dylib'), observer=str(R/'observer.dylib'),
    hypothesis='Always selecting from the existing65-node history bank corrects W042 historical-control recent mismatches without losing E056 first/third future A/B passes.',
    exact_source_change='Only remove initial analytic clipLoss-cell shortcut in counterfactualOutput and update authority comment. Keep analytic argument/positive-quadratic guards,65grid,300ms EMA,20ms virtualgain states, actualaudio, moments and UNUSED clipLoss collection unchanged.',
    equations=dict(grid='G_j=-30+54*j/64dB,j0..64',
        selection='Always scan j0..63; FIRST Pj<=inputPower<=Pj+1 AND Pj+1>Pj. f=(inputPower-Pj)/(Pj+1-Pj); manual=10^(Gj/20)+f*(10^(Gj+1/20)-10^(Gj/20)); select float32 clamp20log10manual[-30,24]. If no upwardbracket select endpoint whose power closest toinputPower,tie low. Analytic isNEVER output.',
        recent='Independent rawfloat binary64 EMA alpha=1-exp(-1/(rate*.300)); P+=alpha*(.5*(L²+R²)-P). Selected float32 Output constant fromframe0 in fresh CAPI/review cores, original complete nonOutput controls/history; stop before original5/7/9s clicks.',
        future='Original fullsample stereo rectangularRMS[6,7),[8,9),[10,11); preserve BOTH.989999/.99 clippingcounts and ALLpast/futureerrors. No omittedclip samples.'),
    order='Before candidateclicks: syntheticmeter and history8 constantendpoints verify exact no-button hashes against pinned W042. Then ALL history8; ALL DC16, strong8, known40 even afterscientificfailure. Conditional32new/nativeengineering/domain/block/reset/API0/sanitizers and248button-unused ONLY if allqualificationgates pass.',
    gates=dict(history='All24 reachable past errors<=.1dB; loseNOE056reachablepastpass. ALSO retainallfuture and loseNOE056futurefirst/third.1dBpass. Future equality isNOT waived tocorrectpast.',
        DC16='Every16recentfirst/third<=.1dB; reportallthree',
        strong8='Every8recentfirst/third<=.1dB; retainW031fiveoriginalfuturemisses/context',
        quiet40='All32stationaryfirst/third.1passes retained; noabsdegradation>.02dBvsW031/W008;8diagnosticsseparate',
        functional_engineering='onlyOutput/legal/finite/API0/FPrestored; pairedpreclick+nonbuttonendpointhashesexact; scalarselectionreconstructed; independentrawclosedformEMA<=1e-12 andcoreoutputpower<=1e-7; allfreshCAPI/reviewuint32bitexact',
        conditional='ExistingW03632fixednewpanel onexactunchangedwrapperwithcandidateheaders,allreachablepast<=.1,nativecorebitexact; normal/ASanUBSan7guards,6ratepartitionpairs,64syntheticbankcells,reset/noalloc/API0;248unusedrawhashesexact'),
    limitations=['ALL model data seen development, no fresh/native387 acceptance by worker','No claim of vendorbutton or futureidentity; W042 context semantics retained','Root owns prospective fresh independent native acceptance','No Waves/ref/Git/device/production/UI/audioarrays/no subagents','No retuning, additionalmodel or fallback afteroutputs'],
    pins={str(p.resolve()):sha(p) for p in paths})
dump(R/'PLAN-FREEZE.json', plan)
(R/'endpoints').mkdir()
(R/'cases').mkdir()
print('FROZEN', sha(R/'PLAN-FREEZE.json'))
