from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, math, shutil, subprocess

R = Path(__file__).resolve().parent
C = R.parent
SOURCE = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def command(name, argv):
    p = subprocess.run([str(v) for v in argv], capture_output=True, text=True, timeout=1800)
    (R/(name+'.stdout')).write_text(p.stdout)
    (R/(name+'.stderr')).write_text(p.stderr)
    assert p.returncode == 0, (name, p.stderr)
    return p.stdout

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free >= 4*1024**3
    baseline = read(C/'BASELINE.json')
    for p, h in baseline['source_pins'].items():
        assert sha(p) == h, p
    prior = read(C/'W084-priority-before-normalization-slew/PLAN-FREEZE.json')
    for name in ['CHARTER.md', 'DISPATCH-NOTES.md']:
        shutil.copyfile(C/name, R/('READ-'+name))
    original = (SOURCE/'include/focus/dynamics.hpp').read_text()
    template = (C/'W084-priority-before-normalization-slew/candidate/include/focus/dynamics.hpp').read_text()
    assert template.count('rawPriorityStep=1800./double(sr);') == 1
    wrapper = (SOURCE/'tools/core_stream.cpp').read_text()
    for name in ['focus_core_new', 'focus_core_free', 'focus_core_latency', 'focus_core_reset', 'focus_core_process']:
        # C ABI is the sole public symbol surface. Hidden C++ inline/weak definitions
        # prevent dyld coalescing a different trial's Dynamics implementation.
        marker = {'focus_core_new':'void* ', 'focus_core_free':'void ', 'focus_core_latency':'int ', 'focus_core_reset':'void ', 'focus_core_process':'void '}[name] + name + '('
        assert wrapper.count(marker) == 1
        wrapper = wrapper.replace(marker, '__attribute__((visibility("default"))) '+marker)
    (R/'core_stream.cpp').write_text(wrapper)
    exports = ['_focus_core_'+s for s in ['new', 'free', 'latency', 'reset', 'process']]
    (R/'exports.txt').write_text('\n'.join(exports)+'\n')
    flags = ['/usr/bin/clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT', '-isystem', 'SDKROOT/usr/include/c++/v1']
    trials = []
    for k in range(17):
        alpha = 2.**(-2.+k/4.)
        trials.append(dict(id='k%02d'%k, k=k, alpha=alpha, alpha_hex=alpha.hex(), db_per_second=1800.*alpha))
    trials.append(dict(id='infinity', k=None, alpha=None, alpha_hex=None, db_per_second=None))
    build_rows = []
    for t in trials:
        dest = R/'trials'/t['id']
        (dest/'include/focus').mkdir(parents=True,exist_ok=True)
        for p in sorted((SOURCE/'include/focus').glob('*.hpp')):
            shutil.copyfile(p, dest/'include/focus'/p.name)
        source = original if t['id']=='infinity' else template.replace('rawPriorityStep=1800./double(sr);', 'rawPriorityStep=(1800.*'+t['alpha_hex']+')/double(sr);')
        (dest/'include/focus/dynamics.hpp').write_text(source)
        (dest/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True), source.splitlines(True), fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp')))
        lib = dest/'library.dylib'
        argv = flags+['-fvisibility=hidden', '-fvisibility-inlines-hidden', '-I'+str(dest/'include'), '-dynamiclib', str(R/'core_stream.cpp'), '-Wl,-exported_symbols_list,'+str(R/'exports.txt'), '-o', str(lib)]
        command('compile-'+t['id'], argv)
        nm = command('nm-'+t['id'], ['/usr/bin/nm', '-gU', str(lib)])
        actual = sorted(line.split()[-1] for line in nm.splitlines() if line.strip())
        assert actual == sorted(exports), actual
        t.update(library=str(lib), library_sha256=sha(lib), source_sha256=sha(dest/'include/focus/dynamics.hpp'), patch=str(dest/'candidate.patch'))
        build_rows.append(dict(id=t['id'], argv=argv, exported_symbols=actual))
        if t['id'] != 'infinity':
            minimal = dest/'minimal'
            argv = flags+['-I'+str(dest/'include'), '-DTEST_DBPS='+float(t['db_per_second']).hex(), str(R/'minimal.cpp'), '-o', str(minimal)]
            command('compile-minimal-'+t['id'], argv)
            t['minimal'] = str(minimal)
            build_rows.append(dict(id=t['id']+'-minimal', argv=argv))
    by = {c['name']:c for c in baseline['cases']}
    panel = prior['panel']
    reserved = [n for n in by if n not in panel]
    assert len(panel)==24 and len(reserved)==224 and len(set(panel+reserved))==248
    reviewed = [C/'W084-priority-before-normalization-slew'/n for n in ['PLAN-FREEZE.json','REPORT.md','RESULT.json','candidate.patch','minimal.cpp','prepare.py','run.py','INDEPENDENT-NUMERIC-AUDIT.json','INDEPENDENT-SCALAR-AUDIT.json','FINAL-PINS.json']]
    reviewed += [C/'W076-discrete-curve-snap'/n for n in ['REPORT.md','RESULT.json','FAILURE-CLASSIFICATION.json']]
    paths = [p for p in R.rglob('*') if p.is_file()]
    paths += [C/'BASELINE.json', C/'common.py', C/'SCORER.py', Path(baseline['library']), SOURCE/'tools/core_stream.cpp']
    paths += list((SOURCE/'include/focus').glob('*.hpp')) + reviewed
    # BASELINE.json freezes the entire original inventory; hash each used array again
    # before access. All data remain caller-owned/read-only.
    for n in panel:
        for key in ['input','reference','baseline_output']:
            p = Path(by[n][key]); assert sha(p)==by[n][key+'_sha256']; paths.append(p)
    for p in R.glob('*.py'):
        ast.parse(p.read_text())
    json.dumps(dict(finite=1., null=None, flag=True), allow_nan=False)
    plan = dict(complete=True, worker='W085', experiment_count=1, trial_count_finite=17,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), before_any_scientific_outputs=True,
        baseline_commit=baseline['main_commit'], current_main_integration_warning='Main a880d13 includes new QuickMatch code. Read-only research header is NOT a production replacement; root integrates selected hunks only.',
        model='W084 raw Priority BEFORE normalization topology unchanged: instantaneous Tilt, original globally coupled float normalization, exact float endpoint, first/discrete snap, event-sample update. One GLOBAL rate=1800*alpha dB/s for all bands, controls, cases and events; no case/knob gates.',
        grid='alpha=2^(-2+k/4), k=0..16, ascending k; plus infinity as EXACT unmodified E056 control', trials=trials,
        equations=prior['equations'] | dict(free_parameters=1,global_rate_db_per_second='1800*alpha',alternatives=17,rate='rawPriorityStep=(1800.*alpha)/double(sr), alpha exact frozen binary64 hexadecimal constant. Infinity is unmodified E056 source and has no slew state.'),
        train=panel, target_cases=prior['target_cases'], reserved=reserved, full_order=panel+reserved,
        gates=prior['gates'], target=prior['target'],
        selection='Evaluate all17 finite trials on ALL fixed24 training cases. Hard feasibility: finite output, no strict loss/material record/clipping increase; alltrain ABS/RR/peak means nonincrease (1e-10/1e-10/1e-8) and EVERY nonempty root-group TRAIN INTERSECTION means nonincrease under the same tolerances, explicitly distinct from full-group coverage. Require >=1% primary3 ABS and RR improvement, primary peak nonincrease+1e-8. Among feasible finite trials choose earliest ascending-k argmin of primary3 absolute_rms. Infinity must reproduce exact E056 audio/scalar records on alltrain; it cannot be selected as fallback. If no feasible finite rate: reject, reserve224 untouched.',
        conditional_full='Seal chosen source/library/patch and selection BEFORE accessing reserved224. Run full248 once for immutable chosen candidate with unchanged all strict/material/clip/nested means gates. No tuning/model alternatives/fallback after outcomes. Prior W084 and W080/W081 failures remain frozen. Root must preserve current main a880d13 QuickMatch5315 and387 wrapper; hunk integration only.',
        engineering=dict(rates=[8000,44100,48000,88200,96000,192000], all_finite_before_science='C++ first-target/exact endpoint, reset/empty/domain, bounded signed move, independent reciprocal rate and closed-form oracle, API0/impulse onset. Python36 static plus18 Tilt-only E056 identities,18 irregular/event partitions,12 reset comparisons per finite trial. Infinity exact E056 source receives the same Python engineering. Alpha1 must reproduce W084 audio hash AND complete scalars on all24 train streams before selection.',
            numeric_budget='Coefficient abs error <=8*eps*max(1,oracle), oracle=1/(sr/DBPS). Signed min-move abs error<=16*eps*max(1,abs(before),abs(target)). Closed form start+sign*min(abs(distance),n*oracle); error<=32*eps*(n+1)*max(1,abs(start),abs(target),n*oracle). Completion by ceil(abs(distance)/oracle)+3. Binary64 operation-count budget fixed before outputs; exact only raw targets/normalization/endpoints/static/block/reset. Loop at most32768 samples, stops2 samples after exact settling.'),
        processing='Fresh core each stream, originalraw128 shortened only original controlbounds, originalwindows. Scalar JSON and output hashes only; discard candidate buffers casewise. No fitted gain/time/phase, alignment/resampling/staging/priming/reset/audioFIFO.',
        library_isolation='All18 compiled -fvisibility=hidden/-fvisibility-inlines-hidden and linker exported_symbols_list. nm -gU must show EXACTLY five focus_core C ABI symbols; no public C++/weak implementation exports. All library/source pins sealed before any output.',
        budget=dict(max_jobs=2,min_free_bytes=4*1024**3), permissions=dict(reference_calls=0,git_mutations=0,production_edits=0,device_actions=0,subagents=0,audio_files_created=0),
        builds=build_rows,pins={str(p):sha(p) for p in paths})
    dump(R/'PLAN-FREEZE.json', plan)
    print('FROZEN', sha(R/'PLAN-FREEZE.json'), 'finite',17,'control',1,'train',24,'reserved',224,flush=True)

if __name__ == '__main__':
    main()
