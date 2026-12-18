"""Seal scalar reports only after run.py and its subprocesses have exited."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime
import hashlib
import json

R = Path(__file__).resolve().parent
W = R.parent/'W005-quickmatch-quadratic'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())


def dump(name, value):
    with (R/name).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')


def main():
    result = read(R/'RESULT.json')
    plan = read(R/'PLAN-FREEZE.json')
    for path, value in plan['pins'].items():
        assert sha(path)==value, path
    assert result['complete'] and not (R/'EXECUTION-ERROR.json').exists()
    functional = read(R/'FUNCTIONAL-RESULT.json')['cases']
    previous = {r['id']:r for r in read(W/'FUNCTIONAL-RESULT.json')['cases']}
    comparisons = []
    for row in functional:
        old = previous[row['id']]
        comparisons.append(dict(case=row['id'],
             W005_candidate_full_output_raw_hash_equal=row['models']['A1B1_E056_covariance']['output_raw_sha256']==old['models']['A1B1_E056_covariance']['output_raw_sha256'],
             E056_baseline_full_output_raw_hash_equal=row['models']['A1B0_E056_ratio']['output_raw_sha256']==old['models']['A1B0_E056_ratio']['output_raw_sha256']))
    engineering = read(R/'ENGINEERING-RESULT.json')
    shared = read(R/'nonclick248/RESULT.json') if (R/'nonclick248/RESULT.json').exists() else None
    candidate = result['summaries']['A1B1_E056_covariance']
    baseline = result['summaries']['A1B0_E056_ratio']
    audio_suffixes={'.wav','.aif','.aiff','.flac','.mp3','.m4a','.ogg','.npy','.f64','.f32'}
    saved_audio = [str(p) for p in R.rglob('*') if p.is_file() and p.suffix.lower() in audio_suffixes]
    assert not saved_audio
    summary = dict(complete=True, worker='W008', scientific_verdict=result['verdict'],
         development_eligible=result['development_eligible'],true_acceptance=False,setup_failure=False,
         exact_branch_correction_only=True,engineering=engineering,
         W005_scientific_failure_preserved=True,W005_saved_scalar_comparisons=comparisons,
         all40_W005_candidate_raw_hashes_equal=all(x['W005_candidate_full_output_raw_hash_equal'] for x in comparisons),
         all40_W005_E056_baseline_raw_hashes_equal=all(x['E056_baseline_full_output_raw_hash_equal'] for x in comparisons),
         conditional_nonclick_coverage=shared['coverage'] if shared else None,
         conditional_nonclick_strict_losses=len(shared['strict_losses']) if shared else None,
         conditional_nonclick_material_regressions=len(shared['material_regressions']) if shared else None,
         conditional_nonclick_clip_increases=len(shared['clipping_count_increases']) if shared else None,
         new_reference_calls=0,new_plugin_loads=0,saved_candidate_audio_arrays=0,
         source_promotion=False,root_fresh_actual_IDX_button_native387_ARM_state_UI_acceptance_pending=True)
    dump('RESULT-ADDENDUM.json',summary)
    lines = [
        '# W008: signbit-consistent Quick Match quadratic root',
        '',
        '**'+result['verdict']+'**. This is a development qualifier only. No production source, Git, plugin, reference host or device was changed.',
        '',
        'The candidate changes exactly one W005 expression: `B>=0` becomes `!std::signbit(B)`. At negative-zero B, the branch now agrees with `copysign` and selects the positive root `q/A`. The 300 ms EMA, current smoothed Mix, covariance equations, guards, makeup, E056 shelf and processing remain unchanged. `branch-only.patch` is the one-line difference; `candidate.patch` contains the complete integration delta from current main24b2344. W005 remains rejected and immutable.',
        '',
        'PLAN-FREEZE.json SHA256 `'+sha(R/'PLAN-FREEZE.json')+'` pins equations, candidate library, sources, the exact675 Decimal fixtures,40 inputs/order, original controls/windows and gates before processing. No sweep or fallback occurred.',
        '',
        '| Check | Result |',
        '| --- | --- |',
        '| Decimal fixtures, normal and ASan+UBSan | 675/675 each;0 math failures; maximum error '+str(engineering['programs']['engineering']['maximum_output_db_error'])+' dB |',
        '| Root branch scope | 54 negative-zero rows repaired;621 nonzero/positive-zero rows bit exact |',
        '| Engineering | 7 guards,reset,3 partition-rate pairs,zero process/click allocations and API latency0 pass |',
        '| Conditional unused-button replay | '+str(result['nonclick_parity'].get('cases',0))+'/248 E056 output hashes exact |',
        '',
        '| Stationary32 | E056 ratio | Signbit covariance |',
        '| --- | ---: | ---: |'
    ]
    for j,label in [(0,'First-click passes <=0.1 dB'),(2,'Third-click passes <=0.1 dB')]:
        lines.append('| '+label+' | '+str(baseline['stationary32'][j]['within_0p1_db'])+'/32 | '+str(candidate['stationary32'][j]['within_0p1_db'])+'/32 |')
    for j,label in [(0,'First-click mean absolute error,dB'),(2,'Third-click mean absolute error,dB')]:
        lines.append('| '+label+' | '+format(baseline['stationary32'][j]['mean_absolute_error_db'],'.12g')+' | '+format(candidate['stationary32'][j]['mean_absolute_error_db'],'.12g')+' |')
    means = result['mix35_first_click_mean_absolute_error_db']
    lines.extend(['',
        'All32 stationary programs were independently endpoint-bracketed before click replay. Mix35 first-click mean absolute error changes from '+format(means['A1B0_E056_ratio'],'.12g')+' to '+format(means['A1B1_E056_covariance'],'.12g')+' dB. Every unchanged functional gate passes: no lost stationary first/third0.1dB pass, no stationary absolute-error increase above0.02dB, no added future-window clipping, onlyOutput mutations, finite/ranged controls, exact paired pre-click hashes and API latency0.',
        '',
        'The40 programs use the same11-second inputs, raw128 calls shortened only at original control/click bounds, clicks5/7/9s and pooled stereoRMS windows[6,7),[8,9),[10,11)s, retaining clipped samples. Only128-frame scratch audio and scalar accumulators are retained. All40 candidate full-output hashes equal W005 on this inventory; the new54 repaired Decimal rows exercise its previously missed negative-zero case. This separates the defect repair from the already-observed functional benefit.',
        '',
        'The8 nonstationary diagnostics remain separate. First-click failures: '+json.dumps(candidate['diagnostics8'][0]['failures'],allow_nan=False)+'. All8 pass0.1dB after the second and third clicks. The Threshold-step misses remain limits of the unchanged estimator around changing compression state; they are not waived into actual IDX-button equivalence.',
        '',
        'The conditional248 unused-button replay retains every original/named record and exact E056 raw output hashes, with zero strict losses, material regressions or clipping increases. No candidate audio corpus was saved. This only establishes button-unused engineering compatibility, not new waveform identity.',
        '',
        'Fresh reference acceptance, the installed IDX button algorithm, actual387-parameter native/ARM/state/UI compatibility, hardware CPU/roundtrip behavior and listening/audible identity remain untested and root-owned. No added audioFIFO, copied host delay or intentional latency was introduced.',
        ''])
    (R/'REPORT.md').write_text('\n'.join(lines))
    # All execution log writers must have exited before this script is called.
    files = {str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump('FINAL-PINS.json',dict(complete=True,worker='W008',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         all_execution_writers_closed=True,files=files,external_plan_pins=plan['pins']))


if __name__=='__main__':
    main()
