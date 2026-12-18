"""Minimal fixed engineering/core/mocks for W055, with no reference load."""
from pathlib import Path
import argparse, ast, hashlib, importlib.util, json, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w055_test_protocol', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
np = P.np

def main():
    P.verify_pins()
    cs, pairs = P.cases()
    by = {c['name']: c for c in cs}
    host = P.module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w055_corehost')
    scope = P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py', '_w055_scope')
    Core = scope.make_scoped_core(host.Core, P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    core_rows, positive, negative = {}, {}, {}
    frames = scope_calls = 0
    hashes = {}
    for pair in pairs:
        cm, ca = [by[pair[k]] for k in ['manual', 'auto']]
        x = P.generate(cm)
        assert np.array_equal(x.view(np.uint32), P.E.generate(cm).view(np.uint32))
        hashes[pair['name']] = hashlib.sha256(x.tobytes()).hexdigest()
        ys = []
        for c in [cm, ca]:
            assert set(c['controls'][0]) == P.G.CONTROL_KEYS
            assert P.G.inverse(P.G.normalized(c['controls'][0]), c['controls'][0]) == c['actual_exposed_core_controls'][0]
            with Core(P.W/'libcurrent-main.dylib', c['rate']) as h:
                assert h.latency == 0
                y = np.empty_like(x)
                for at in range(0, len(x), 128):
                    y[at:at+128] = h.process(x[at:at+128], c['actual_exposed_core_controls'][0])
                    assert h.latency == 0
                scope_calls += h.scope_calls
            assert y.shape == x.shape and np.isfinite(y).all()
            ys.append(y)
            frames += len(y)
        core_rows[pair['name']] = P.pair_score(ys[0], ys[1], cm, ca)
        active = np.arange(len(x)) >= 2*c['rate']
        gm, _ = P.E.states(cm, cm['actual_exposed_core_controls'])
        ga, _ = P.E.states(ca, ca['actual_exposed_core_controls'])
        # Nonlinear/dynamic wet path shared exactly; no scalar is fitted.
        wet = np.tanh(3*x.astype(float))*.23
        ym = (gm[:, None]*wet).astype(np.float32)
        ya = (ga[:, None]*wet).astype(np.float32)
        positive[pair['name']] = P.pair_score(ym, ya, cm, ca)
        upstream_changed = wet.copy()
        upstream_changed[active, 0] *= .96
        upstream_changed[active, 1] *= 1.03
        wrong = (ga[:, None]*upstream_changed).astype(np.float32)
        negative[pair['name']] = P.pair_score(ym, wrong, cm, ca)
        del x, ys, ym, ya, wrong, wet, upstream_changed
    assert all(q['all_records_strict'] and q['headroom_pass'] and q['prefix_guard_pass'] for q in core_rows.values())
    assert P.decision(positive)['status'] == 'NOT_REJECTED_ON_REGISTERED_FULLWET_PANEL'
    assert P.decision(negative)['status'] == 'FALSIFIED_FULLWET_SHARED_WAVEFORM'
    # Check control-readback verifier with a synthetic schema-conformant report,
    # then require it rejects one deliberately wrong public normalized readback.
    acquire = P.module(P.R/'root_acquire.py', '_w055_acquire_test_only')
    c = cs[0]
    event = dict(frame=0, reported_latency_before_segment=0, reported_latency_after_segment=0,
                 readbacks={k: dict(normalized_requested=v, normalized_readback=v)
                            for k, v in c['expected_normalized_readbacks'][0].items()})
    h = dict(name=c['name'], rate=c['rate'], frames=c['frames'], reported_latency_samples=0, events=[event])
    assert acquire.check_host_case(c, h) == c['actual_exposed_core_controls']
    h['events'][0]['readbacks']['mix']['normalized_readback'] = .5
    caught = False
    try:
        acquire.check_host_case(c, h)
    except AssertionError:
        caught = True
    assert caught
    result = dict(complete=True, worker='W055', all_pass=True, model_streams=8,
                  model_channel_samples=2*frames, scope_calls=scope_calls, API0=True,
                  core_pairs=core_rows, positive_mock_decision=P.decision(positive),
                  negative_mock_decision=P.decision(negative), positive_mock_pairs=positive,
                  negative_mock_pairs=negative, source_raw_sha256=hashes,
                  control_readback_negative_detected=True, worker_reference_calls=0,
                  retained_audio_files=0, no_candidate_DSP=True)
    P.verify_pins()
    P.dump(P.R/'ENGINEERING-RESULT.json', result)
    print('W055_ENGINEERING_PASS', 'samples', 2*frames, 'scope', scope_calls, flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
