"""W066 frozen casewise engineering only; no reference output samples/vendor load."""
from pathlib import Path
import ast, importlib.util, shutil, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w066_engineering', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
np = P.np

def main():
    P.verify()
    assert shutil.disk_usage(P.R).free >= 4*1024**3
    host = P.module(P.HOST, '_w066_host')
    scope = P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py', '_w066_scope')
    Core = scope.make_scoped_core(host.Core, P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    pairs = P.read(P.R/'METADATA-PREFLIGHT.json')['pairs']
    cores, positive, negative = {}, {}, {}
    calls = channel_samples = 0
    for pair in pairs:
        c63, c100 = pair['mix63_case'], pair['mix100_case']
        x = P.generate(c63)
        assert P.hashlib.sha256(x.tobytes()).hexdigest() == pair['input_raw_sha256']
        ys = []
        for c in (c63, c100):
            assert P.G.inverse(P.G.normalized(c['controls'][0]), c['controls'][0]) == c['actual_exposed_core_controls'][0]
            with Core(P.W/'libcurrent-main.dylib', c['rate']) as core:
                assert core.latency == 0
                y = np.empty_like(x)
                for at in range(0, len(x), 128):
                    y[at:at+128] = core.process(x[at:at+128], c['actual_exposed_core_controls'][0])
                    assert core.latency == 0
                calls += core.scope_calls
            ys.append(y)
            channel_samples += y.size
        cores[pair['name']] = P.score(ys[0], ys[1], x, c63)
        # Same prospective nonlinear positive/nonparallel negative as W060.
        n = np.arange(len(x))
        wet = np.tanh(3*x.astype(float))*(.23+.05*np.sin(2*P.A.math.pi*7*n/c63['rate']))[:, None]
        b = P.A.blend(c63['rate'], .63, len(x))[:, None]
        y100 = wet.astype(np.float32)
        y63 = (x+b*(wet-x)).astype(np.float32)
        positive[pair['name']] = P.score(y63, y100, x, c63)
        hist, altered = np.zeros(2), wet.copy()
        for at in range(len(x)):
            hist += .15*(wet[at]-hist)
            if 2*c63['rate'] <= at < 15*c63['rate']//4:
                altered[at] = .7*wet[at]+.3*hist
        wrong = (x+b*(altered-x)).astype(np.float32)
        negative[pair['name']] = P.score(wrong, y100, x, c63)
        del x, ys, wet, b, y100, y63, altered, wrong
    assert all(q['all_budget_pass'] and q['all_records_strict'] and q['headroom_pass'] and q['prefix_numerics_pass'] for q in cores.values())
    assert P.verdict(positive)['status'] == 'NOT_REJECTED_WITHIN_REGISTERED_NUMERICS_CLASS'
    assert P.verdict(negative)['status'] == 'REJECT_SHARED_WET_PARALLEL_MIX_BOTH_KNEES_RATES'
    # Both event and preflight normalized readbacks are mandatory.
    c = pairs[0]['mix100_case']
    rb = {k:dict(normalized_requested=v, normalized_readback=v) for k,v in c['expected_normalized_readbacks'][0].items()}
    h = dict(complete=True, component='IDX LIVE Intelligent Dynamics Stereo',
        preflight=[dict(name=c['name'], readbacks=[P.read(P.R/'CAPTURE-PROPOSAL.json')['cases'][0]['expected_normalized_readbacks'][0]])], cases=[])
    h['preflight'][0]['readbacks'][0] = {k:dict(v) for k,v in rb.items()}
    h['cases'] = [dict(name=c['name'], rate=c['rate'], frames=c['frames'], reported_latency_samples=0,
        events=[dict(frame=0, reported_latency_before_segment=0, reported_latency_after_segment=0, readbacks=rb)])]
    P.A.check_case(c, h)
    h['cases'][0]['events'][0]['readbacks']['mix']['normalized_readback'] = .5
    caught = False
    try: P.A.check_case(c, h)
    except AssertionError: caught = True
    assert caught
    blend = P.read(P.W/'W060-mix-linearity/ENGINEERING.json')['blend_checks']
    assert len(blend) == 4 and all(q['failures'] == 0 for q in blend)
    P.verify()
    P.dump(P.R/'ENGINEERING.json', dict(complete=True, worker='W066', all_pass=True,
        core_pairs=cores, positive_pairs=positive, negative_pairs=negative,
        positive_decision=P.verdict(positive), negative_decision=P.verdict(negative),
        core_streams=8, core_channel_samples=channel_samples, scope_calls=calls,
        core_API_latency_zero=True, wrong_control_readback_rejected=True,
        unchanged_W060_binary32_blend_checks=blend, saved_audio=0, worker_vendor_calls=0))
    print('W066_ENGINEERING_PASS', channel_samples, calls, flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
