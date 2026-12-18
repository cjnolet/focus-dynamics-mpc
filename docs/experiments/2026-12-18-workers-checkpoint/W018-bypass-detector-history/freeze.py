"""Freeze W018 before any model science or new reference acquisition."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast
import datetime
import hashlib
import json
import shutil

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
import prepare_payload as P


def main():
    assert not (R / 'ORACLE-PROPOSAL-FREEZE.json').exists()
    assert not (R / 'MODEL-PREFLIGHT-RESULT.json').exists()
    assert shutil.disk_usage(R).free > 4 * 1024**3
    baseline = C.read(ROOT / 'BASELINE.json')
    assert baseline['main_commit'] == '24b2344c79671a05df915f083f3846def5ed91bc'
    source_pins = baseline['source_pins']
    for p, expected in source_pins.items():
        assert C.sha(p) == expected, p
    candidate = C.read(ROOT / 'W010-bypass-gain-clock/CANDIDATE-FREEZE.json')
    for p, expected in candidate['source_pins'].items():
        assert C.sha(p) == expected, p
    schema = C.read(R / 'PROPOSAL-SCHEMA-VALIDATION.json')
    synthetic = C.read(R / 'SYNTHETIC-PREFLIGHT.json')
    assert schema['all12_valid'] and schema['all_temporary_audio_removed']
    assert synthetic['known_impulse_kernel_exact']
    paths = [R / q for q in ('prepare_payload.py', 'analyze.py', 'freeze.py',
                             'PROPOSAL-SCHEMA-VALIDATION.json', 'SYNTHETIC-PREFLIGHT.json')]
    paths += [ROOT / q for q in ('CHARTER.md', 'common.py', 'BASELINE.json',
        'libcurrent-main.dylib', 'W010-bypass-gain-clock/libcandidate.dylib',
        'W010-bypass-gain-clock/REPORT.md', 'W010-bypass-gain-clock/RESULT.json',
        'W010-bypass-gain-clock/CANDIDATE-FREEZE.json',
        'W013-bypass-wet-target-latch/REPORT.md', 'W014-bypass-nested-ceiling/REPORT.md',
        'W014-bypass-nested-ceiling/CHRONOLOGY-CORRECTION.json',
        'W016-bypass-output-only-latch/REPORT.md',
        'oracle04-bypass-makeup/ROOT-ORACLE-FREEZE.json',
        'oracle04-W010-replay/RESULT.json', 'oracle04-W016-replay/RESULT.json')]
    paths += [P.SCHEMA, P.KNOWN, Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')]
    for p in paths:
        if p.suffix == '.py':
            ast.parse(p.read_text(), filename=str(p))
    pins = {str(p): C.sha(p) for p in paths}
    pins.update(source_pins)
    pins.update(candidate['source_pins'])
    proposal = dict(
        complete=True, worker='W018-bypass-detector-history',
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        frozen_before_model_scientific_outputs=True,
        frozen_before_new_reference_acquisition=True,
        source_commit=baseline['main_commit'], new_reference_budget=12,
        generator_sha256=C.sha(R / 'prepare_payload.py'),
        primary_hypothesis='The reference normalized SIDE response after leaving Bypass is practically invariant to MID content presented only while Bypassed, as required by a complete bypass hold of relevant wet detector/audio state.',
        opposite_hypothesis='Bypassed MID history changes the reference post-exit SIDE response, contradicting complete wet detector/audio-state isolation for these inputs. This does not identify which internal state changed.',
        motivation='Prior W010 combined Output+AutoGain target latch passes all8 new oracle04 makeup probes while W016 pure manual-Output latch does not. Yet W010 still fails a canonical bypass-exit limiting guard. W013 wet-control target latch and W014 nested clipping do not remove it. These12 streams vary audio MID history at fixed controls instead of reusing those control-latch hypotheses.',
        fixed_design=dict(rate=48000, frames=91200, seconds=1.9,
            tone='.25sin(2pi1000*(n-9600)/48000), n9600..76799; zeros otherwise; rint(value*65536)/65536 to binary32 and canonical positive zero',
            histories={'continue1k': 'same tone throughout', 'zero': 'replace MID24000..57599 with exact+0',
                       'tone4k': 'replace MID24000..57599 with equally quantized .25sin(2pi4000*(n-9600)/48000)'},
            invariants='All MID samples uint32-identical before24000 and from57600 onward. Every MID-only control and three SIDE probes within a history have exact same MID32/MID64; side64 equals specified impulse.',
            bypass_enter=24000, bypass_leave=57600,
            side='First-ever SIDE1/64 one-sample impulse at57600+{0,48,960}; one separate MID-only control per history. L=M+S,R=M-S.',
            controls='Threshold-42,Hard,Manual,Output-12,Speed1,Mix100,Priority0,Off,Bell1000,Tilt0; only Bypass changes false/true/false.',
            bounds=[0,24000,57600,91200], streams=12,
            order=[c['name'] for c in P.cases(Path('UNMATERIALIZED'))]),
        primary_equation='k_history,offset[j]=((L-R)_probe-(L-R)_same-history-control)/(2*(1/64)) at original event+j, j0..63. Compare ALL3 unordered history pairs at ALL3 offsets, nine contrasts, without sign/direction selection.',
        primary_reference_invariance_gate='All64 taps in all9 contrasts must satisfy abs(kA-kB)<=0.001+uA+uB. u=(sum spacing(abs(probeL/R))+spacing(abs(controlL/R)))/(4*(1/64)), assigning halfULP to each stored binary32 value. One excess rejects practical first64 invariance; none supports invariance only at this resolution, not exact equality or proof of internal hold.',
        physical_resolution='0.001 normalized gain equals1.5625e-5 output SIDE at known input1/64 (~-96.12dBFS). Propagated halfULP is representation uncertainty only, not plugin nondeterminism.',
        required_differential_guards='Exact sourceMID32uint32+MID64+SIDE64 and .npy/.f32 uint32identity. Reference/current output MID probe-minus-control peak<=1e-8 and pre-probe stereo difference0. Reference guard failure marks primary interpretation invalid; all original waveforms/metrics remain reported.',
        secondary_diagnostics='Same9 comparisons over fixed longtail64..streamend and allremaining0..streamend; normalized kernel h0/first64L2/sum/min/max/peakindex/longtailL2/onset/lastsignificant/hash only. Control post-exit stereo and MID differences for all3 history pairs. No alternate gate substitutes for primary.',
        current_models={
            'E056': 'Exact immutable current-main libcurrent-main.dylib; detectors and audio states run whileBypassed. Predict some post-exit history sensitivity.',
            'W010': 'Exact previously rejected combined gain-target latch and 20ms squared-bypass blend library; detectors/audio states remain currentE056/live. Predict same qualitative history sensitivity; constant controls do not make this a new target-latch fit.'},
        model_testing='Freeze before all24 currentE056/W010 outputs. Process fresh core each stream raw128 shortened only declared control boundaries; compare block37 bitexact. Re-run same immutable models against root reference; every full stereo plus all declared windows and both unexpected-clipping conventions.',
        ordinary_close_match_gates='Report RR AND peak<=1e-4 for every full/named stereo and first64/longtail normalized SIDE record; preserve zero-energy/undefined-relative flags. These diagnostic close-match flags do not define candidate promotion.',
        latency='Actual CAPI latency readback before/after every segment must0. Root normalized parameter readbacks/API0 must match. Report input-relative first nonzero/significant SIDE tap separately; no latency/gain/time/phase fit.',
        acquisition='Root alone may materialize/capture exactly12NEW reference streams plus its mandatory existing cached validation. Worker never loads Waves. Root retains authorized private capture input/output; casewise worker validation cleans transient files on success/failure.',
        storage='Only scalarJSON, source, reports and pins in lane; current arrays/kernels transient in memory, no derived dense audio files. No broad source copy, SDK, Git, device or production changes.',
        limitations='Fixed48k mechanistic identification at one control setting, three histories and offsets. No candidate/fresh acceptance/audibility/complete vendor architecture/native387/ARM/state/UI/hardware test. Invariance can miss hidden-state changes; noninvariance may arise in detector OR audio memory and does not isolate them.',
        pins=pins)
    # Verify strict serialization before making the immutable plan concrete.
    json.dumps(proposal, allow_nan=False)
    C.dump(R / 'ORACLE-PROPOSAL-FREEZE.json', proposal)
    print('W018_FROZEN', C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'))


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
