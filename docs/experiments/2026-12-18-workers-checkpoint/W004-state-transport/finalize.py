from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
S=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(n,v):
    with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
plan=read(R/'PLAN-FREEZE.json');run=read(R/'RESULT.json');panel=read(R/'scoring/PANEL.json');audit=read(R/'PARTITION-AND-AUDIT.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
parity={p.name:sha(p)==sha(S/'include/focus'/p.name) for p in (R/'source/include/focus').glob('*.hpp')}
assert [k for k,v in parity.items() if not v]==['live_shelf.hpp']
dump('SOURCE-PARITY.json',dict(complete=True,headers_equal_to_main=parity,only_changed_runtime_header='include/focus/live_shelf.hpp',candidate_sha256=sha(R/'source/include/focus/live_shelf.hpp'),baseline_main=plan['source_commit'],no_wrapper_UI_or_serialization_edits=True))
eng=run['engineering']['runs'][0]['result'];peak=max(c['maximum_finite_output'] for c in eng['cycle_records'])
summary=dict(complete=True,worker='W004',hypothesis=plan['hypothesis'],verdict='REJECT_FIXED_TRANSPORT',
    source_promotion=False,formal_engineering_criterion_pass=run['engineering_pass'],practical_switching_stability_failure=True,
    largest_finite_synthetic_section_output=peak,synthetic_nonfinite_rows=eng['cycles']['failures'],
    stability_scope='No nonfinite rows within65536frames, but4.382e150growth is a practicalfailure; no global switching bound or hardware safety claim.',
    coverage=run['audio']['coverage'],full248_evaluated=False,primary_target_pass=panel['primary_target_pass'],
    target_means=panel['target_means'],panel_means=panel['panel_means'],
    strict_loss_records=len(run['audio']['strict_losses']),material_records=len(run['audio']['material_regressions']),
    material_unique_cases=sorted({r['case'] for r in run['audio']['material_regressions']}),
    unexpected_clip_convention_records=run['audio']['clipping_count_increases'],
    raw37_128_cases=audit['cases'],audit_records=audit['records'],audit_maximum_scalar_delta=audit['maximum_scalar_delta'],
    existing_stationary_regression_pass=True,new_reference_queries=0,candidate_audio_arrays_saved=0,
    original_source_commit=plan['source_commit'],candidate_shelf_sha256=sha(R/'source/include/focus/live_shelf.hpp'),
    no_audio_FIFO_or_intentional_delay=True,native_ARM_CPU_state_UI_or_listening_acceptance_not_performed=True,
    Git_production_or_device_changes=0)
dump('SUMMARY.json',summary)
report='''# W004: residual-feedback future-preserving state transport

Rejected. The globally defined transport does not improve the six heavy/fast targets and introduces Priority/Tilt regressions plus nine extra clipped channel samples in one strong-processing case. Its extreme synthetic switching response also reaches **4.382354263370336e150**, a practical stability failure even though no row became nonfinite within the fixed 65,536-frame test. The earlier formal finite-check pass must not be read as a useful stability guarantee.

Only `include/focus/live_shelf.hpp` differs from accepted main24b2344. At each actual pole-coefficient change, the candidate preserves the old residual-feedback predictions `h1=-a1*e1-a2*e2` and `h2=-a1*h1-a2*e1` by solving `e1new=(-a1new*h1-h2)/a2new`, `e2new=(-h1-a1new*e1new)/a2new`. Exact unchanged coefficients skip the map. Physical input histories, current numerator, E056 first-return projection and two-unity clearing, per-channel counters, gain law, geometry and controls stay fixed. No FIFO, deliberate delay, new control or case-specific selector is added.

This differs from earlier20c/09: that model preserves the COMPLETE DF2T zero-input output tail without physical input histories or the E056 policy. W004 preserves only the residual-feedback future while physical `x1/x2` feed the new numerator. With nonzero input history, these are different time-varying systems. The positive solve denominator follows from `a2=(p+1/p-k)/(p+1/p+k)>=(2-k)/(2+k)>0` for `p>0`, `k=1/Q<2`. That algebra establishes invertibility, not arbitrary-switching stability.

All four engineering targets run normally and under ASan/UBSan. Declared checks pass: 504 constant-section and168 cascade comparisons (exact to accepted E056),864 coefficient/domain rows,3,528 feedback-continuity rows,7,056 same-setter/composition checks,72 reset and72 channel checks. Minimum measured `a2` equals the analytic lower bound0.017332380121; minimum floating Jury margin is4.21885e-15. Feedback prediction normalized error is at most9.094e-16; setter composition at most6.685e-15. All144 switching rows remain finite, **with the enormous growth above retained as a rejection reason**. Existing Live core/control/observable stationary regression targets also pass; the latter gives1.0051049689 future/recent power at96k. Those narrower passes do not rescue switching or sonic failures. This is local desktop engineering, not MPC CPU or device validation.

The prospectively fixed19-case panel contains825 original named records plus2 supplemental prefix aliases (846 records including19 primary full streams). The six-target mean absolute RMS error worsens0.1061999600→0.1062312558, failing the required1% reduction. Relative RMS worsens0.2576672305→0.2577323907. All19 means also worsen in ABS/RR, despite a tiny mean-peak decrease.

There are0 strict losses,18 original material records—all in the same `adjust-priority-tilt-r48000` program—and1 case with increased unexpected clipping: `fresh-knee09-limiting-mixed-guard-r96000`4292→4301. Both0.989999 and legacy0.99 counts record the same nine added channel samples; they are not two independent failures. The18 material windows overlap and are not18 independent programs. Full248 extension was not earned. No fresh reference, native/ARM format or audible-identity acceptance is claimed.

A separately frozen raw37 replay reproduces every raw128 output hash on all19 cases. A separate squared-sum reduction checks all846 candidate metric records, their strict/zero flags and both clip conventions; maximum scalar difference is9.312e-15. Each case's candidate audio is discarded after scoring. No generated audio arrays, new reference captures, SDK source, wrapper/UI change, production edit, Git mutation or device action occurred.

`PLAN-FREEZE.json` binds the source, library, protocol and target before outputs. `RESULT.json` preserves the originally executed formal engineering verdict; `SUMMARY.json` adds the explicitly observed practical switching failure without changing that result or its thresholds. `scoring/RESULT.json` and `scoring/PANEL.json` retain every gate and window. Source parity, own patch and closed file pins are beside this report. No alternate model, constant, frequency, time or case rule was tried after failure.
'''
(R/'REPORT.md').write_text(report)
pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
dump('FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W004',files=pins,
    all_writers_closed_before_seal=True,candidate_audio_arrays_saved=0,reference_queries=0))
for name,h in pins.items():assert sha(R/name)==h,name
print('W004_SEALED',len(pins),sha(R/'FINAL-PINS.json'),sha(R/'SUMMARY.json'))
