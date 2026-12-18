from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast, difflib, shutil, subprocess

R = Path(__file__).resolve().parent
W13 = R.parent / 'W013-bypass-wet-target-latch'
W19 = R.parent / 'W019-bypass-detector-pause'
assert shutil.disk_usage(R).free >= 4 * 1024**3
baseline = read(R.parent / 'BASELINE.json')
for p, h in baseline['source_pins'].items():
    assert sha(p) == h, p
for lane in [W13, W19]:
    for p, h in read(lane / 'CANDIDATE-FREEZE.json')['source_pins'].items():
        assert sha(p) == h, p
for p in R.glob('*.py'):
    ast.parse(p.read_text())
json.dumps(dict(valid=True, finite=0.), allow_nan=False)
pins = {}
for p in [R.parent/'CHARTER.md', R.parent/'BASELINE.json', R.parent/'common.py', R.parent/'SCORER.py'] + sorted(R.glob('*.py')) + sorted(R.glob('*.cpp')):
    pins[str(p)] = sha(p)
for name in ['W010-bypass-gain-clock', 'W013-bypass-wet-target-latch', 'W019-bypass-detector-pause']:
    for n in ['REPORT.md', 'RESULT.json', 'candidate.patch', 'CANDIDATE-FREEZE.json']:
        p = R.parent/name/n
        pins[str(p)] = sha(p)
for oracle, count in [('oracle01-bypass', 10), ('oracle04-bypass-makeup', 8)]:
    O = R.parent/oracle
    for n in ['reference/capture-plan.json', 'RESULTS.json']:
        p = O/n
        pins[str(p)] = sha(p)
    payload = read(O/'reference/capture-plan.json')
    assert len(payload['cases']) == count
    old = {c['name']: c for c in read(O/'RESULTS.json')['cases']}
    for c in payload['cases']:
        raw = Path(old[c['name']].get('reference_raw_file', O/'reference'/(c['name']+'-reference.f32')))
        for p in [Path(c['input']), raw]:
            pins[str(p)] = sha(p)
dump(R/'PLAN-FREEZE.json', dict(
    complete=True, worker='W021', before_first_candidate_output=True,
    baseline_commit=baseline['main_commit'],
    hypothesis='Literal global interaction union of exact W013 wet-Parameter latch and exact W019 analysis/envelope/bandGain pause, retaining exact W010 gain-target latch and squared bypass blend.',
    exact_model=dict(
        base='EXACT W013 sanitized heldWetParameters cache: last active request or first nonempty initially bypassed request; requested Bypass and Mix stay live. Exact W010 combined gain-target latch, continuous 20ms gain smoother, requestedBypass blend squared.',
        addition='EXACT W019 one-line if(!p.bypass) around entire 16-band analysis.process(mid), energy envelope and bandGain loop. Analysis filter memories, energy and bandGain hold during requested Bypass.',
        continuing='Audio shelves process input. ThresholdDrive/ThresholdAmplitude/Knee smoothers and Speed/curve setters use W013 held Parameters; held-target mastergain and meters continue. Initial detector energy0/bandGain1 and W013 initial cache behavior unchanged.',
        excluded='No custom constants, reset, variants, case selector, nested ceiling, audio-filter pause, FIFO, staging or added latency.'),
    no_sweep_or_fallback=True,
    motivation='W013 and W019 each partially reduced W010 strong-limiting clipping failure independently; no interaction outcome used in model choice.',
    data_status='18 oracle01+04 programs and canonical248 are seen development. W018/05 new reference data not read before candidate freeze and excluded from this worker.',
    execution_order=dict(oracle01=10, oracle04=8, canonical=baseline['default_panel'], conditional248='Only after oracle01+04 regression gates, >=1percent oracle01 meanABS and meanRR improvement vs E056, engineering+active identity, and unchanged default19 regression+zero-fraction bypass target gates.'),
    gates=dict(strict='Retain baseline RR AND peak<=1e-4 records.', material='RR/peak perrecord increase<=max(.001,.05baseline)+1e-10RR/1e-8peak.', clipping='No increased percase unexpected absY>=.989999 or legacy.99 when absRef<.9.', means='Primary/nested ABS/RR/peak nonincreasing within1e-10/1e-10/1e-8.', useful='Oracle01 fullmean ABS AND RR >=1percent lower versus E056.', canonical_target='live-bypass fractions0; fullABS/RR/peak nonincreasing.'),
    chronology='fresh-knee09 Bypass128352..184992; control-3-post20ms184992..186912 is LEAVE Bypass with simultaneous Output/Auto/Mix/other edits. Preserve this guard and all parent rejections.',
    engineering='Literal union invariants; unchanged W013 latch test; analysis/energy/bandGain pause; continuous audio/gain/held-target control clocks; initialBypass; resume first active sample; blocks1/37/128/511, reset/fresh/zero, allocations0, CAPI0, core/controls/stability normal+ASanUBSan, all nonBypass default19+8 procedural identity.',
    protocol='Freshcore raw128 at original boundaries, full waves/windows, no gain/time/phase fit, alignment, masks, resampling, reset/priming or clipped omission. Candidate audio discarded casewise; scalars/hashes only.',
    limits='No Waves/reference loads, Git/device/production edits, native387/ARM/UI/state/hardware/listening acceptance.', pins=pins))

(R/'source/include/focus').mkdir(parents=True)
for q in (SOURCE/'include/focus').glob('*.hpp'):
    shutil.copyfile(q, R/'source/include/focus'/q.name)
p = R/'source/include/focus/dynamics.hpp'
old = p.read_text()
w13 = (W13/'source/include/focus/dynamics.hpp').read_text()
w19 = (W19/'source/include/focus/dynamics.hpp').read_text()
start = '            for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);'
pause = '            if(!p.bypass)for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);'
assert w13.count(start) == 1 and w19.count(pause) == 1
new = w13.replace(start, pause)
p.write_text(new)
for q in (R/'source/include/focus').glob('*.hpp'):
    if q.name != 'dynamics.hpp':
        assert sha(q) == sha(SOURCE/'include/focus'/q.name)
for name, before in [('candidate.patch', old), ('from-W013.patch', w13), ('from-W019.patch', w19)]:
    (R/name).write_text(''.join(difflib.unified_diff(before.splitlines(True), new.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
assert (R/'from-W013.patch').read_text().count('\n+') == 2
flags = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1', '-I'+str(R/'source/include')]
builds = [dict(name='libcandidate.dylib', argv=flags+['-dynamiclib', str(SOURCE/'tools/core_stream.cpp'), '-o', str(R/'libcandidate.dylib')])]
for name, file in [('core', 'live_dynamics.cpp'), ('controls', 'live_controls_observed.cpp'), ('stability', 'live_stability.cpp'), ('interaction-engineering', None), ('latch-engineering', None)]:
    for sanitized in [False, True]:
        n = name + ('-sanitized' if sanitized else '')
        if file:
            sources = [str(SOURCE/'tests'/file)]
        elif name == 'interaction-engineering':
            sources = [str(R/'interaction_engineering.cpp'), str(SOURCE/'tools/core_stream.cpp')]
        else:
            sources = [str(R/'target_latch_engineering.cpp')]
        builds.append(dict(name=n, argv=flags+(['-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer'] if sanitized else [])+sources+['-o', str(R/n)]))
dump(R/'CANDIDATE-FREEZE.json', dict(complete=True, before_first_candidate_output=True, plan_sha256=sha(R/'PLAN-FREEZE.json'), source_pins={str(p):sha(p) for p in sorted((R/'source/include/focus').glob('*.hpp'))}, patch_sha256=sha(R/'candidate.patch'), from_w013_sha256=sha(R/'from-W013.patch'), from_w019_sha256=sha(R/'from-W019.patch'), builds=builds))
for b in builds:
    r = subprocess.run(b['argv'], capture_output=True, text=True)
    (R/(b['name']+'.compile.stdout')).write_text(r.stdout)
    (R/(b['name']+'.compile.stderr')).write_text(r.stderr)
    assert r.returncode == 0, (b['name'], r.stderr)
dump(R/'CANDIDATE-BUILDS.json', dict(complete=True, before_science=True, artifacts={b['name']:sha(R/b['name']) for b in builds}))
dump(R/'SCORER-PLAN.json', dict(library=str(R/'libcandidate.dylib'), out=str(R/'currentmain-scoring'), panel=baseline['default_panel'], target_cases=['live-bypass-steps-r48000'], target=dict(min_absolute_rms_fraction=0., min_relative_rms_fraction=0.), diagnostic_full248=False, pins={str(R/n):sha(R/n) for n in ['PLAN-FREEZE.json','CANDIDATE-FREEZE.json','CANDIDATE-BUILDS.json','libcandidate.dylib']}))
print('W021 literal union candidate/library/gates frozen before science', flush=True)
