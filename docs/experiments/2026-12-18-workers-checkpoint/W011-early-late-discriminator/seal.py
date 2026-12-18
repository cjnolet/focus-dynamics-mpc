from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json
import math

R = Path(__file__).resolve().parent


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(name, data):
    with (R / name).open('x') as f:
        f.write(json.dumps(data, indent=2, allow_nan=False) + '\n')


def main():
    result = read(R / 'RESULT.json')
    plan = read(R / 'PLAN-FREEZE.json')
    assert result['complete']
    assert not result['scientific_hypothesis_supported']
    probes = [c['probe'] for c in result['cases'] if 'probe' in c]
    controls = [c for c in result['cases'] if c['kind'] == 'control']
    table = ['| Threshold | Speed | Early h0 ref / current | Late h0 ref / current | Early / late 64-tap RR |',
             '| --- | --- | --- | --- | --- |']
    pmap = {(p['threshold'], p['speed'], p['kind']): p for p in probes}
    for d in [-24.0, -42.0]:
        for s in [1.0, 25.0]:
            e=pmap[(d,s,'early')]; l=pmap[(d,s,'late')]
            table.append(f"| {d:g} | {s:g} | {e['independent_first64']['reference_h0']:.12g} / {e['independent_first64']['current_h0']:.12g} | {l['independent_first64']['reference_h0']:.12g} / {l['independent_first64']['current_h0']:.12g} | {e['first64']['relative_rms']:.9g} / {l['first64']['relative_rms']:.9g} |")
    full_table=['| Threshold | Speed | Control full RR | Control full absolute RMS | Control peak error |',
                '| --- | --- | --- | --- | --- |']
    for c in controls:
        name=c['case']; m=c['original_scores']['records'][0]
        full_table.append(f"| −{name.split('-t')[1].split('-')[0]} | {int(name.split('-s')[1].split('-')[0])} | {m['relative_rms']:.12g} | {m['absolute_rms']:.12g} | {m['peak_error']:.12g} |")
    text = """# W011 — early/late fixed-index dynamics discriminator

The prospectively registered broad early-dominance hypothesis is **not supported**. Only one of four Threshold/Speed pairs passes the fixed physical-and-relative h0 gate; at least three were required. The separate 64-tap error-norm test also fails its global criterion. This is a completed diagnostic with a negative primary scientific outcome, not a setup failure or a rejected DSP candidate.

The important exception is Threshold −42, Speed 1. Its early h0 error is −0.0016968809068202972, versus −0.00029968470335006714 late; their absolute difference is 0.00139719620347023. Its 64-tap current/reference error L2 norm is 0.009112825346586704 early versus 0.0013327579034420251 late. It passes both early-dominance tests. At the other three controls, the early 64-tap RR is 0.0000032298517928175835 and peak error is 0.0000006854534149169922, which is already strict. All four late 64-tap records fail strict. Threshold −24, Speed 1 actually passes the symmetric **late** 64-tap dominance gate, with L2 error 0.0025377809703897637 late versus 0.0000008113006219033122 early. No pair passes the symmetric late h0 gate because of its fixed 0.001 physical floor.

""" + '\n'.join(table) + """

The fixed early reference h0 is 0.251188188791275 at all four controls. Three current early values are 0.25118887424468994; only deep/fast has already moved to 0.24949130788445473. That is a joint Threshold/Speed activation constraint at this particular event, not evidence for a universal delay. The current/reference h0 ratio at deep/fast is 0.9932445832147374 early and 0.9985796032395343 late: their difference −0.00533502002479691 crosses the separate descriptive 0.005 ratio flag. Only this pair rejects the predefined constant signed additive h0-error test. Neither result uniquely separates a detector law, analysis filter history, per-band gain law, or synthesis response.

The factorial contrasts preserve the interaction rather than average it away: at the early event the signed-error contrast Speed 1 minus 25 is zero at Threshold −24 and −0.0016975663602352142 at Threshold −42. The Threshold −42 minus −24 contrast is the same −0.0016975663602352142 at Speed 1 and zero at Speed 25. All late signed h0 errors remain negative, from −0.00008945167064666748 to −0.00029968470335006714. Exact factorial scalars are retained in RESULT.json.

Original stereo waveform error remains material:

""" + '\n'.join(full_table) + """

The control-stream attack20ms RR values are 0.35436807286187527, 0.005231317255888493, 0.7675892907200363 and 0.42141772800300853 in the same table order. The corresponding late500ms RR values are 0.008961985183082681, 0.009148592121747736, 0.022113866544973014 and 0.009732265201739332. A near-matching 1 ms differential probe therefore does not imply a matching full attack. All 12 streams and 124 original full/named records were recomputed without trimming any prefix or tail; they reproduce root's scores exactly. All full-stream records fail strict, and both unexpected-clipping conventions are zero in every stream. Individual probe-stream full scores and every declared original window remain in RESULT.json.

Every exact source guard passes independently: regenerated quantized MID agrees at uint32 in float32, MID agrees in float64, injected SIDE agrees exactly in float64, and each .npy agrees bitwise with its .f32 partner. Root's positive-zero correction, interrupted first cached validation and successful continuation are retained and pinned; this worker made no new reference/plugin calls. All normalized public readbacks match the frozen plan, and both reference/core API latencies remain zero. The maximum full-stream output MID perturbation is 1.862645149230957e−9 for both reference and current, below the mandatory 1e−8 guard. The same immutable current CAPI and all eight headers plus core_stream.cpp are hash-verified before and after execution. The root oracle's raw128/final-residual, unscoped CAPI execution context was reproduced; this is not a new actual-native/FZ-format test.

All eight 64-tap metrics have an independent Python float/math.fsum reduction, separate from NumPy's metric implementation; maximum scalar difference is zero. Synthetic known-error and gate-boundary checks passed before the scientific freeze. No full kernels, derived audio, or dense sample vectors were saved. Input/reference media remain in their caller-owned read-only locations.

The conservative h0 representation-rounding bounds range from 2.7939677238464355e−8 to 1.043081283569336e−7. The corresponding 64-tap L2 bounds range from 3.7997098797884775e−7 to 7.2512792406830664e−6. These propagate half-ULP binary32 sample intervals only. The three tiny early whole-kernel errors lie below their conservative L2 bounds, whereas deep/fast's early L2 error exceeds its bound by over 1600 times. Those bounds are not uncertainty in vendor DSP behavior, stochastic confidence intervals, or audibility thresholds. There is one root capture per stream and no repeat-capture variance estimate.

The next model needs to represent the joint Threshold/Speed onset behavior while retaining the separately nonzero late transfer shape. Current source uses rectified analysis-band amplitudes, a per-band one-pole attack/release envelope and immediate bandGain-to-BW6-shelf updates; an envelope-law or analysis-history comparison is a concrete next lane. A universal time shift, audio FIFO, or constant h0 gain correction is not justified by these observations. First reuse these full tone/reference streams to constrain the attack trajectory and late response together. If further exact-SIDE timing probes are needed, root must prospectively freeze and serialize a new budget; this diagnostic has not acquired them or fitted a candidate. The 1 ms early and 1500 ms late states alone cannot identify 16 internal band envelopes or distinguish all such models.

Coverage is 48 kHz, one dyadically quantized 1 kHz MID source, Hard knee, Manual Auto Gain, Output −12 nominal, Mix 100, Priority Off, Threshold −24/−42 and nominal Speed 1/25. Actual exposed Speed 25 is 24.999996185302734 and Output is −11.999999046325684, as frozen before capture. No other rates, music programs, parameter automation, Soft knee, audible comparison, hardware CPU, native wrapper, or candidate fresh acceptance was tested here. No production source, Git/index, device, deployment or plugin configuration was changed. No candidate was proposed or promoted.

PLAN-FREEZE.json seals the equations and gates before the first scientific root-output read (SHA d22730a6e523bd109a05c59c57bf727e8a879527d2b8f123c5d2d5c69de81a09). RESULT.json is the complete scalar scientific record. FINAL-PINS.json seals this lane and all external dependencies after the other writers close.
"""
    with (R/'REPORT.md').open('x') as f:
        f.write(text)
    # Validate all artifacts before producing the final seal.
    for p in R.glob('*.json'):
        json.dumps(read(p),allow_nan=False)
    for p in R.glob('*.py'):
        ast.parse(p.read_text())
    expected = dict(plan['pins'])
    expected.update(result['result_pins'])
    for p,h in expected.items():
        assert sha(p)==h,p
    assert all(p.suffix in ['.json','.py','.md'] for p in R.iterdir())
    write('AUDIT.json',dict(complete=True,setup_failure=False,primary_scientific_outcome='NOT_SUPPORTED',
                           primary_early_h0_pairs=sum(p['early_dominant_h0'] for p in result['pair_contrasts']),
                           required_primary_early_h0_pairs=3,
                           independent_kernel_metric_max_delta=result['independent_kernel_metric_max_delta'],
                           root_original_score_max_delta=result['root_full_window_score_max_delta'],
                           all_external_pins_unchanged=True,external_dependency_pins=len(expected),
                           strict_json=True,all_python_ast_parse=True,
                           generated_audio_arrays=0,new_reference_or_plugin_calls=0,
                           no_DSP_candidate=True,no_fresh_acceptance=True))
    own={str(p):sha(p) for p in sorted(R.iterdir()) if p.is_file()}
    write('FINAL-PINS.json',dict(complete=True,sealed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                               no_further_writers=True,lane_files=own,external_pins=expected,
                               own_final_file_excluded=True))
    print('SEALED',sha(R/'FINAL-PINS.json'))


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
