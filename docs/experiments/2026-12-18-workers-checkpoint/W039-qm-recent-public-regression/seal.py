from pathlib import Path
import ast, datetime, hashlib, json, subprocess
LANE=Path(__file__).resolve().parent
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
def read(p):return json.loads(p.read_text(),parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
normal=read(LANE/'NORMAL-PUBLIC-RESULT.json')
sanitized=read(LANE/'sanitized-test.stdout')
assert normal==sanitized and normal['all_pass']
assert (LANE/'sanitized-test.stderr').read_bytes()==b''
assert all(r['returncode']==0 for r in read(LANE/'EXECUTION.json')['rows'])
assert '100% tests passed, 0 tests failed out of 9' in (LANE/'normal-ctest.stdout').read_text()
assert subprocess.check_output(['git','-C',str(MAIN),'rev-parse','HEAD^{tree}'],text=True).strip()=='50276acffc2cba8218c8894c5c5326e412cb7618'
assert not subprocess.check_output(['git','-C',str(MAIN),'status','--porcelain'],text=True)
freeze=read(LANE/'SOURCE-FREEZE.json')
for n,h in freeze['source_pins'].items():assert sha(LANE/'source'/n)==h
recent=[r['recent_error_db'] for c in normal['cases'] for r in c['clicks']]
future=[dict(case=c['name'],rate=c['rate'],click=i+1,error_db=r['future_error_db']) for c in normal['cases'] for i,r in enumerate(c['clicks']) if abs(r['future_error_db'])>.1]
review=read(LANE/'INDEPENDENT-EVIDENCE-REVIEW.json')
patches=read(LANE/'PATCH-APPLICATION-CHECK.json')
result=dict(complete=True,worker='W039',verdict='RECOMMEND_PUBLIC_REGRESSION_AND_EXACT_W031_SCOPED_RECENT_AB_PATCH',candidate_scientific_failure=False,unresolved_setup_failure=False,partial_prospective_coverage=False,scoped_recent_AB_root_recommendation=True,true_root_acceptance=False,general_future_eligibility=False,algorithm_changed_from_W031=False,constant_candidate_sha256=sha(LANE/'source/include/focus/dynamics.hpp'),main_base='8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0',main_tree='50276acffc2cba8218c8894c5c5326e412cb7618',new_public_test=dict(normal_pass=True,ASanUBSan_pass=True,normal_sanitized_scalars_identical=True,sanitizer_stderr_empty=True,recent_passes=len(recent),max_recent_abs_db=max(map(abs,recent)),reset_pairs=8,partition_pairs=8,guards=6,unreachable_authority_checks=2,API_onset_zero=True,no_audio_files_or_corpus=True,channels_scratch128=True,future_diagnostic_misses=future),fresh_normal_CTests=9,current32_notifications_rerun_once=True,current_main_audio_hygiene=True,independent_evidence_checks=review['checks'],prior_pin_counts=review['prior_pin_counts'],unused_button248_hashes_exact=True,sealed_W036_native_ARM_state_InputTrim_compatibility_verified=True,all_original5_and_new32_3_future_misses_preserved=True,additional_public_future_misses=len(future),MPC_CPU_measured=False,vendor_button_algorithm_measured=False,mac_cost_ratio_reused=review['mac_cost_ratio'],patch_checks_pass=True,patches={r['patch']:r['sha256'] for r in patches['checks']},production_source_Git_index_SDK_device_edits=False,reference_calls=0,retained_issue_records=['SETUP-INTERRUPTION.json','LOG-EXTRACTION-CORRECTION.json','PACKAGING-CACHE-CORRECTION.json','BASELINE-CONTROL-INTERPRETATION.json'],negative_control='Unchanged baseline fails earlier unreachable-high-Output assertion; original expectation of reaching later past-EMA failure was wrong and retained. No primary baseline error measurement claimed.',limits=['Scoped recent-level A/B only, not general future equality','Prior native/ARM/state/InputTrim suites reused and independently pin-checked/reduced, not rerendered','No hardware execution, MPC CPU, vendor-button, audible or full-sonic identity acceptance'])
(LANE/'RESULT.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
report=f'''# W039: public recent-level Quick Match regression

**Recommend the exact W031 DSP patch and this public regression/documentation for root's scoped recent-A/B decision.** All prospective W039 candidate gates pass. General future eligibility remains **false**. No algorithm, parameter, grid, window, threshold or fallback was changed from W031.

The base is latest main `8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0`, verified through its exact tree `50276acffc2cba8218c8894c5c5326e412cb7618` in the clean read-only PR10 checkout. The isolated archive retains current W024/W029 wrapper and notification regression, all seven other E056 headers and existing core tools/tests. Its only DSP replacement is exact W031 `dynamics.hpp` SHA256 `{result['constant_candidate_sha256']}`. Public changes are four source paths: that header, additive CMake target, `tests/live_quickmatch.cpp`, and sanitized `docs/QUICK-MATCH-RECENT-VALIDATION.md`.

The test and equations/gates/source were frozen before any W039 audio output in PLAN-FREEZE.json and SOURCE-FREEZE.json. Four fixed cases at 48/96 kHz cover partial Mix35 DC0.1/Hard−24/Manual, MID DC0.92/0.94 clipping boundaries at Hard−1.6/Manual/Mix100, and fixed deterministic two-channel multitone/periodic bursts at Hard−18/Manual/Mix100. Actual core clicks occur after exact 5/7/9-second prefixes. Each selected float Output is replayed through a fresh core held constant from frame zero, independently metered from raw float samples using the 300ms exponential-power recurrence. Every clipped sample remains included. There is no fitted gain, search, resampling, alignment, priming, extra reset or FIFO.

**All24 recent checks pass**, maximum absolute error `{result['new_public_test']['max_recent_abs_db']:.12g}` dB versus the frozen ±0.1dB gate. All legal/finite/only-Output checks, eight reset full-hash/command pairs, eight fixed128-versus-irregular full-hash/command pairs, six Mix0/Bypass/fresh-silence guards, two unreachable above-ceiling endpoint guards and API/event-sample onset0 checks pass. Boundary/heavy initial histories actually clip. Each generator uses only 128-sample stereo scratch buffers; no audio files/dense output corpus are written.

The nine applicable CTests pass normally, including the unchanged current32 real-SDK ownership/notification cases exactly once, core/observed-controls/MPC/one-page/Knee/stability/audio-lifecycle tests. The new no-SDK default target independently passes ASan+UBSan with empty stderr, and normal/sanitized scalar outputs are identical. ASan leak detection is disabled as unsupported. CMake Release's final O3 flag is retained in the recorded sanitizer command. The index-dependent hygiene test is excluded only from the Git-free archive and passes separately against unchanged tracked main.

Future errors remain diagnostic failures. This public fixed periodic burst fixture has **six additional misses**: approximately −0.22384dB at48k and −0.22421dB at96k across all three later rectangular windows, despite all recent-EMA checks passing. INDEPENDENT-EVIDENCE-REVIEW.json independently preserves all five prior strong future misses and all three W036 prospective-panel future misses. Original changing-control diagnostics and all old future decisions remain unchanged; none is waived or relabeled. No future criterion is silently asserted passed.

The independent standard-library-only evidence reducer passes **{review['checks']}** scalar/source/pin checks, verifies all W031/W036 final pins, and independently checks all248 distinct button-unused baseline/candidate full-stream SHA pairs. No prior audio is decoded/rerendered. Exact W036 new32 recent96/native48,628,800-sample parity, original75/225 native103,608,300-sample parity, SDK native/ARM32/ARM64, state/recall/reset/InputTrim/metadata engineering are reused as sealed component evidence. Current wrapper and all eight integrated DSP hashes match those components. FQsg/FreqHeads/version505,387 ordered IDs,15 persistent controls,4 programs,statev2/8944 and zero added latency are preserved.

The reused local Mac cost is1.39143519015× E056 (about39.1% more elapsed time), with four65-double bank arrays/2080bytes and no retained audio. MPC CPU, hardware UI/execution, installed vendor button algorithm, listening/audible identity and full sonic identity remain unmeasured/unaccepted.

Three reviewable patches pass `git apply --check` against owned latest-main fixtures: `latest-main-dsp.patch` (header only), `public-regression.patch` (test/CMake/doc only), and `candidate.patch` (combined). PATCH-APPLICATION-CHECK.json pins exact public paths and patch SHA values. No source/Git/index/SDK/device edit, Waves/reference load, install or restart occurred outside this assigned lane.

Retained setup/reporting issues: an initial1000ms tool deadline interrupted CMake configure before any audio; same frozen runner then completed. The first CTest JSON extraction selected the notification result because two lines start with `cases`; the original extraction is retained and corrected by uniquely selecting recent_checks24, with no test rerun. Packaging discovered three generated Python bytecode caches from the existing lifecycle test; only those owned caches were removed and the identical package checks completed. An additive negative-control run of unchanged main correctly fails a public test but stops at its earlier unreachable-Output authority assertion, rather than the later recent-error exception the control wrapper expected; that wrapper expectation failure is retained and does not establish a measured baseline recent error. None changed candidate source, equations, gates or output.

Root owns final scoped acceptance and publication. All writers close before FINAL-PINS.json; only source/scalar reports/private build products and hashes remain.
'''
(LANE/'REPORT.md').write_text(report)
json_count=0;python_count=0
for p in LANE.rglob('*.json'):read(p);json_count+=1
for p in LANE.glob('*.py'):ast.parse(p.read_text());python_count+=1
files={str(p.relative_to(LANE)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in LANE.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json'}
(LANE/'FINAL-PINS.json').write_text(json.dumps(dict(complete=True,worker='W039',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed=True,strict_JSON_files=json_count,parsed_Python_files=python_count,files=files),indent=2,allow_nan=False)+'\n')
print('W039 sealed',len(files),'files; recommend scoped recent-only integration; future false')
