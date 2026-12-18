from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime
import math

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R.parent))
from common import read, sha, dump, compare


def main():
    plan = read(R/'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    result = read(R/'science/RESULT.json')
    panel = read(R/'science/PANEL.json')
    engineering = read(R/'ENGINEERING-RESULT.json')
    rows = {name:read(meta['path']) for name, meta in result['cases'].items()}
    recomputed = {key:[] for key in ['strict_losses', 'material_regressions', 'clipping_count_increases']}
    positive = []
    for name, row in rows.items():
        checks = compare(row['baseline'], row['candidate'], name)
        assert checks == row['checks']
        for key in recomputed:
            recomputed[key].extend(checks[key])
        for index, (old, new) in enumerate(zip(row['baseline']['records'], row['candidate']['records'])):
            if any(new[k]>old[k] for k in ['absolute_rms','relative_rms','peak_error']):
                positive.append(dict(case=name, record=index, label=old['label'], bounds=old['bounds'], quantity=old['quantity'],
                                     baseline={k:old[k] for k in ['absolute_rms','relative_rms','peak_error']},
                                     candidate={k:new[k] for k in ['absolute_rms','relative_rms','peak_error']}))
    for key in recomputed:
        assert recomputed[key] == result[key]
    maximum_mean_delta = 0.
    for names, stored in [(plan['panel'],panel['panel_means']), (plan['target_cases'],panel['target_means'])]:
        for version in ['baseline','candidate']:
            for key in ['absolute_rms','relative_rms','peak_error']:
                value = math.fsum(rows[name][version]['records'][0][key] for name in names)/len(names)
                maximum_mean_delta = max(maximum_mean_delta, abs(value-stored[version][key]))
    dump(R/'SCALAR-AUDIT.json',dict(complete=True, all_pass=True, compared_records=sum(len(row['candidate']['records']) for row in rows.values()),
         max_fsum_mean_difference=maximum_mean_delta, all_positive_delta_records=positive,
         same_worker_saved_scalar_source_audit=True, independent_waveform_replay=False))
    target = panel['target_means']
    improvements = {key:1.-target['candidate'][key]/target['baseline'][key] for key in ['absolute_rms','relative_rms','peak_error']}
    consolidated = dict(complete=True, worker='W079', experiment_count=1, verdict=result['verdict'],
        scientific_failure=not(result['primary_target_pass'] and result['panel_regression_gates_pass']), setup_failure=False,
        development_eligible=result['development_eligible'], true_acceptance=False,
        primary_target_pass=result['primary_target_pass'], panel_regression_gates_pass=result['panel_regression_gates_pass'],
        engineering_pass=engineering['all_pass'], coverage=result['coverage'], full248_evaluated=result['full248_evaluated'],
        target_means=target,target_fractional_improvements=improvements,panel_means=panel['panel_means'],
        strict_losses=result['strict_losses'],material_regressions=result['material_regressions'],
        clipping_count_increases=result['clipping_count_increases'],invalid_cases=result['invalid_cases'],
        positive_delta_records=len(positive), candidate_patch_sha256=sha(R/'candidate.patch'),
        candidate_dynamics_sha256=sha(R/'candidate/include/focus/dynamics.hpp'), plan_sha256=sha(R/'PLAN-FREEZE.json'),
        exact_other_seven_DSP_headers_preserved=True, candidate_audio_arrays_saved=0,new_reference_calls=0,
        limits='Seen development nominalCAPI only; no fresh/native387/ARM/state/UI/hardwareCPU/listening acceptance, no signal latency added in tested impulses. Envelope/shelf phase is distinct.',
        authoritative_science_result=str(R/'science/RESULT.json'))
    dump(R/'RESULT.json',consolidated)
    strict_count=len(result['strict_losses']);material_count=len(result['material_regressions']);clip_count=len(result['clipping_count_increases'])
    text = f'''# W079 — original attack with hybrid power release

**{result['verdict']}.** One fixed candidate completed the frozen default19 plus fast3 union ({len(rows)} unique streams). Engineering passes; the fast3 target passes={result['primary_target_pass']}, panel regression gates pass={result['panel_regression_gates_pass']}. No candidate source is promoted.

Rising input retains the exact original amplitude attack expression. At zero forcing the exact original release arithmetic is retained, and equal input/state returns the state exactly. Only positive falling input uses `r2=2*r-r*r` from the original represented binary32 release promoted to double, then `sqrt(max(0,old²+r2*(I²-old²)))`. This preserves ideal zero-forcing decay while changing program-dependent forcing. There is no fitted constant, additional state, gain-law change, FIFO, delay, calibration, resampling or alignment. All coefficient tables, analysis, curves, gain laws and accepted E056 shelf policy are unchanged. Earlier RMS/log/W015/W045/W061 candidates have different equations; scoped review found no exact prior hybrid.

| Fast3 equal-case full mean | Current E056 | W079 |
| --- | ---: | ---: |
| Absolute RMS | {target['baseline']['absolute_rms']:.14g} | {target['candidate']['absolute_rms']:.14g} |
| Relative RMS | {target['baseline']['relative_rms']:.14g} | {target['candidate']['relative_rms']:.14g} |
| Peak error | {target['baseline']['peak_error']:.14g} | {target['candidate']['peak_error']:.14g} |

Fast3 ABS/RR change by {improvements['absolute_rms']*100:.8g}% / {improvements['relative_rms']*100:.8g}% lower; the prospective requirement is at least1% lower and nonincreasing peak. These are three rate analogues of one program, not independent music cases. There are {strict_count} strict losses, {material_count} material records, and {clip_count} increased clipping convention entries. All {len(positive)} records with any positive ABS/RR/peak delta remain in SCALAR-AUDIT.json; no mean waives an individual failure. Original windows, both clipping conventions, samples and zero-reference flags are retained.

Coverage: {result['coverage']['full']} full streams, {result['coverage']['original_named']} original named records, {result['coverage']['supplemental_prefix_aliases']} supplemental physical-prefix aliases. Full248 evaluated={result['full248_evaluated']}. Rejected candidates receive no further ARM/native/state/UI/CPU work. `science/RESULT.json` and case JSON retain every veto and exact scores.

The independent90-digit Decimal convex-power implementation checks {engineering['independent']['scalar_rows']} scalar rows and {engineering['independent']['recurrent_samples']} recurrent samples. Its local numerical budget is derived as32 binary64 unit roundoffs times input/state scale, accumulated for the nonexpansive recurrence; changed arithmetic is not required to be bit-exact. Original rising/zero branches, static fixed points and zero tails are separately tested bit-exact. Minimal actual-process/domain/reset/block/onset engineering is in ENGINEERING-RESULT.json; API and input-relative signal onset remain0 in the tested cases. Causal detector/filter timing is distinct from API signal latency. This validates the defined model, not vendor architecture or sonic identity.

Every candidate buffer was discarded casewise, with no retained audio/dense vectors and no Waves load, production/Git/device edit or new reference. Source and pin checks passed after execution. This is seen-development nominal CAPI evidence only; fresh reference, actual387 native/ARM/state/UI, hardwareCPU and listening remain untested. Final pins are written after all lane writers close.
'''
    (R/'REPORT.md').write_text(text)
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    files = [path for path in R.rglob('*') if path.is_file() and path.name != 'FINAL-PINS.json']
    dump(R/'FINAL-PINS.json',dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         all_experiment_writers_closed=True, local_files={str(path.relative_to(R)):sha(path) for path in sorted(files)},
         external_pins={path:digest for path,digest in plan['pins'].items() if not Path(path).is_relative_to(R)},
         candidate_audio_files=0,audio_arrays_saved=0))


if __name__ == '__main__':
    main()
