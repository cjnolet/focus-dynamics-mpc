"""Private exact-law implementation check. No vendor loads or retained audio."""
from pathlib import Path
import ast, ctypes, difflib, importlib.util, shutil, subprocess, sys
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location('_w062_engineering', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)

def render(c, library, block, frames=None):
    CH = P.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w062_core')
    SC = P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py', '_w062_scope')
    Core = SC.make_scoped_core(CH.Core, P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    x = P.generate(c)
    count = c['frames'] if frames is None else frames
    y = P.np.empty((count, 2), P.np.float32)
    with Core(library, c['rate']) as core:
        assert core.latency == 0
        for a, z, p in zip(c['bounds'], c['bounds'][1:], c['actual_exposed_core_controls']):
            for n in range(a, min(z, count), block):
                end = min(n+block, z, count)
                y[n:end] = core.process(x[n:end], p)
        scope_calls = core.scope_calls
    return y, scope_calls

def main():
    P.verify()
    ast.parse(Path(__file__).read_text())
    assert shutil.disk_usage(P.R).free >= 4*1024**3
    candidate = P.R/'candidate'
    (candidate/'include/focus').mkdir(parents=True)
    for source in sorted((P.SOURCE/'include/focus').glob('*.hpp')):
        shutil.copyfile(source, candidate/'include/focus'/source.name)
    source = P.SOURCE/'include/focus/dynamics.hpp'
    old = source.read_text()
    needle = '        p.output=std::clamp(finite(p.output,0.f),-30.f,24.f);'
    replacement = needle+'\n        p.output=float(std::copysign(std::floor(std::abs(double(p.output))*10.+.5)/10.,double(p.output)));'
    assert old.count(needle) == 1
    new = old.replace(needle, replacement)
    (candidate/'include/focus/dynamics.hpp').write_text(new)
    patch = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile='a/include/focus/dynamics.hpp', tofile='b/include/focus/dynamics.hpp'))
    (P.R/'candidate.patch').write_text(patch)
    argv = ['clang++', '-std=c++17', '-O3', '-isysroot', 'SDKROOT',
        '-isystem', 'SDKROOT/usr/include/c++/v1',
        '-I'+str(candidate/'include'), '-dynamiclib', str(P.SOURCE/'tools/core_stream.cpp'),
        '-o', str(P.R/'libquantized.dylib')]
    P.dump(P.R/'ENGINEERING-PLAN.json', dict(complete=True, scope='Single exact W059 Output-only law; no model alternatives/sweep.',
        source_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'), candidate_header_sha256=P.sha(candidate/'include/focus/dynamics.hpp'),
        patch_sha256=P.sha(P.R/'candidate.patch'), script_sha256=P.sha(Path(__file__)), argv=argv,
        rate_order=[48000, 96000], full_raw_block=128, prefix1024_blocks=[1,37,512],
        gates='Independent full audio predictor maxabs<=1e-8; all full samples retained; variable-block prefixes/reset bitexact;API0/onset0. No retained audio.',
        note='Engineering only; original strict fresh reference gates remain unchanged.'))
    result = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    P.dump(P.R/'BUILD.json', dict(argv=argv, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr))
    assert result.returncode == 0
    rows = []
    for c in P.cases():
        predicted, events = P.predict(c, 'output_quantized')
        y, calls = render(c, P.R/'libquantized.dylib', 128)
        assert P.np.isfinite(y).all() and y.shape == predicted.shape
        error = float(P.np.max(abs(y.astype(float)-predicted.astype(float))))
        assert error <= 1e-8
        patterns = []
        for block in (1,37,512):
            short, unused = render(c, P.R/'libquantized.dylib', block, 1024)
            exact = P.np.array_equal(short.view(P.np.uint32), y[:1024].view(P.np.uint32))
            assert exact
            patterns.append(dict(block=block, prefix_frames=1024, bitexact=True))
            del short
        repeat, unused = render(c, P.R/'libquantized.dylib', 128, 1024)
        assert P.np.array_equal(repeat.view(P.np.uint32), y[:1024].view(P.np.uint32))
        first = int(P.np.flatnonzero(P.np.any(y != 0., axis=1))[0])
        assert first == 0
        event_rows = []
        for event in events:
            i = event['frame']
            event_error = float(P.np.max(abs(y[i].astype(float)-predicted[i].astype(float))))
            assert event_error <= 1e-8
            event_rows.append(dict(frame=i, source_first_gain=event['first_gain'], peak_error=event_error))
        rows.append(dict(name=c['name'], frames=len(y), API_latency=0, input_onset=0, output_onset=first,
            max_absolute_error=error, mathematical_predictor_bitexact=bool(P.np.array_equal(y.view(P.np.uint32), predicted.view(P.np.uint32))),
            scoped_calls=calls, blocks=patterns, fresh_reset_prefix1024_bitexact=True, event_sample_checks=event_rows))
        del y, predicted, repeat
    P.dump(P.R/'ENGINEERING.json', dict(complete=True, all_pass=True, cases=rows,
        reference_loads=0, saved_audio=0, production_edits=0))
    print('ENGINEERING_PASS', flush=True)

if __name__ == '__main__': main()
