from pathlib import Path
import ast,datetime,hashlib,json
P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(),parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
dump=lambda p,v:Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(P/'PLAN-FREEZE.json')
    for path,h in plan['scientific_source_and_harness_pins'].items():assert sha(P/path)==h,path
    for path,h in plan['read_only_main_pins'].items():assert sha(path)==h,path
    for path,h in read(P/'CLIPPING-ADDENDUM-FREEZE.json')['pins'].items():assert sha(P/path)==h,path
    public=read(P/'PUBLIC-RECENT72.json');fresh=read(P/'fresh.stdout');clip=read(P/'clipping.stdout')
    dump(P/'FRESH-ENGINEERING-RESULT.json',fresh);dump(P/'CLIPPING-ENGINEERING-RESULT.json',clip)
    assert read(P/'ctest-RESULT.json')['returncode']==0
    assert public['all_pass'] and public['recent_checks']==72 and public['recent_failures']==0
    assert fresh['all_pass'] and clip['all_pass']
    errors=[abs(r['recent_error_db']) for c in public['cases'] for r in c['clicks']]
    main=Path('PRIVATE-WORKTREES/focus-quickmatch-history/focus-dynamics-mpc')
    differences=[]
    for path in (P/'source').rglob('*'):
        if not path.is_file() or '__pycache__' in str(path):continue
        rel=path.relative_to(P/'source')
        assert (main/rel).is_file(),rel
        if sha(path)!=sha(main/rel):differences.append(str(rel))
    assert differences==['include/focus/dynamics.hpp'],differences
    media=[str(p.relative_to(P)) for p in P.rglob('*') if p.is_file() and p.suffix in ['.wav','.f32','.f64','.npy','.npz','.flac','.aiff']]
    assert not media,media
    result=dict(complete=True,worker='W098',experiment_count=1,
        verdict='QUALIFIED_CURRENT_MAIN_ENGINEERING_REQUIRES_ROOT_FRESH_NATIVE_REVIEW',
        development_eligible=True,true_acceptance=False,production_changes=0,
        main='a880d13acb4c4ba8e0e84c0f1865585950a0fbed',
        original_dynamics_sha256='5315d84c772addd11ef3496ef7e72fa4d0322518a3e3839c14c35c78838924c7',
        candidate_dynamics_sha256=plan['candidate_sha256'],
        model='EXACT frozen W094 direct physical-domain half-up quantizer, before makeup.',
        source_scope=differences,compiler_candidate_dependency_verified=True,
        wrapper_identity='Unchanged real387 wrapper; original SDK tests exercise metadata/FQsg/FreqHeads/version505/4programs/statev2-8944 and hostownership.',
        unchanged_CTest_passed=11,unchanged_CTest_failed=0,public_recent_checks=72,
        public_recent_failures=0,public_maximum_recent_error_dB=max(errors),
        public_future_diagnostic_failures=public['future_diagnostic_failures'],
        public_reset_pairs=public['reset_pairs'],public_partition_pairs=public['partition_pairs'],
        fresh_recent_checks=fresh['recent_checks'],fresh_maximum_recent_error_dB=fresh['maximum_error_dB'],
        fresh_raw_neutral_checks=fresh['neutral_raw_checks'],fresh_new_raw_authority_checks=fresh['unprocessed_raw_authority_checks'],
        quantizer_exact_anchor_checks=fresh['quantizer_anchors'],
        fresh_actual_initial_clip_cases=sum(c['initial_clipped']>0 for c in fresh['cases']),
        additive_strong_clip_checks=clip['checks'],additive_strong_clip_max_error_dB=clip['maximum_error_dB'],
        additive_all_cases_really_clip=all(c['initial_clipped']>0 for c in clip['cases']),
        additive_all_endpoint_brackets=all(c['low']<=0<=c['high'] for c in clip['cases']),
        API_zero=True,no_FIFO_or_staging=True,
        original_failures_retained=['Initial syntax-only compiler could not find standard algorithm header; explicit established SDK flags correct setup without source/gate changes.',
            'W094 still misses11/94 under original W062 peak1e-6; common gates are a different prospectively frozen study.',
            'Public recent-level future diagnostics retain22 misses; this is not future prediction acceptance.'],
        additional_clipping_scope='Prospective addendum prepared while public72 running, after10otherCTests pass, before any addedcase outputs. Originalfresh12 retained; no model/gate changes.',
        coverage_limits=['No fresh vendor captures in this worker.','No all248 waveform replay on THIS main-compatible header (W094 frozenE056 full248 remains separate evidence).','No new ARM build, actual native dynamic-module automation96/state48 panel, MPC CPU/hardware test, or listening/sonic-identity acceptance.'],
        vendor_loads=0,saved_audio_files=0,original_main_pins_unchanged=True,
        recommendation='Root independently reviews exact hunks and candidate hash, obtains prospective fresh reference acceptance and fullcurrentmain248/native387/ARM/state coverage before promotion; preserve all original precision misses.')
    dump(P/'RESULT.json',result)
    report='''# W098: Output quantization on current-main Quick Match

**Engineering qualification passes; production and sonic acceptance remain open.** The exact W094 law was integrated into a private copy of main `a880d13`, preserving the current Quick Match implementation and real 387-parameter wrapper. Candidate dynamics SHA256 is `aeb0e82c69ce7752ce279caef97d2ee6c04e2b8bc375e904a31132178d68c15c`.

The physical float32 Output is multiplied by 10 in float32, rounded with `floor(double(scaled)+.5)`, clamped to the legal ordinal range, then reconstructed as float32 `.1*bin`. Actual and counterfactual target gains apply this law before makeup. Counterfactual interpolation uses the quantized manual endpoint amplitudes. Sanitized raw host Output remains the `processedOutput` authority; the settled neutral guard compares against the quantized effective gain. No bank-size, state, wrapper, delay, FIFO or audio-retention change was made. The sole changed source file is `include/focus/dynamics.hpp`; the minimal patch is supplied without replacing the whole header.

| Engineering panel | Result |
| --- | --- |
| All unchanged current-source CTests | 11/11 pass |
| Existing recent-level Quick Match | 72/72 within .1 dB; maximum .0481388603 dB |
| Existing future-window diagnostics | 22 misses retained; not an acceptance gate |
| Fresh off-grid Threshold/Mix/Knee histories | 12/12 within .1 dB; maximum .0343904910 dB |
| Fresh raw neutral / newly requested raw authority | 4/4 and 4/4 pass |
| Exact signed-tie and near-tie anchors | 7/7 pass |
| Additional off-grid strong-clipping histories | 8/8 within .1 dB; maximum .00867687543 dB |

The fresh12 use six fixed Output/Mix/Auto/level configurations at48/96kHz, with non-Output history at1.5s and click at2s. Independently replaying each selected constant Output preserves that entire non-Output history. All endpoint brackets pass; four of these12 actually clip before the click. A separately frozen additive eight-case panel uses Output17.25/23.35, Mix35/100 and both rates, Threshold0→−12 at1.5s. All eight genuinely clip before the event (4,032–287,300 channel samples) and retain independent endpoint brackets. This additive plan was recorded while the public72 test ran, after10 other CTests had passed, before added-case outputs. No model, original test, gate, fallback or outcome-selected retuning was used. All original rows remain.

The compiler's actual `-H` dependency tree proves the unchanged SDK notification test traverses the copied real wrapper's quoted relative include to this candidate header. Its resolved SHA matches the frozen candidate. This explicitly avoids W052's old-header include error. Original SDK metadata/state/ownership tests pass, retaining FreqHeads, FQsg,387 IDs,four programs,statev2/8,944bytes and latency0. Existing24 reset and24 irregular-partition replay pairs also pass.

An initial syntax-only compile lacked the standard `algorithm` header. The error occurred before scientific processing, was retained, and was corrected with the already established explicit macOS SDK/libc++ flags. No candidate/test changes resulted. Final verification rechecks every frozen copied source/harness and original-main pin, and finds no retained audio/array file. Build products and copied source stay private.

This does not resolve W094's11/94 misses under W062's original peak≤1e−6 test, establish exact IDX button behavior, or prove audible identity. The current-main integration has not yet received fresh vendor-reference acceptance, its own full248 waveform replay, new ARM builds, actual native module automation/state panels, MPC CPU/hardware or listening validation. W094's frozen-E056 full248 evidence remains separate. Root should independently review the exact patch and complete those scoped checks before promotion. No production/shared-worktree/Git/vendor/device change occurred.
'''
    (P/'REPORT.md').write_text(report)
    for p in P.glob('*.py'):ast.parse(p.read_text())
    for p in P.glob('*.json'):read(p)
    files={str(p.relative_to(P)):sha(p) for p in P.iterdir() if p.is_file() and p.name!='FINAL-PINS.json' and p.suffix in ['.json','.md','.cpp','.py','.patch','.stdout','.stderr']}
    files['build/Testing/Temporary/LastTest.log']=sha(P/'build/Testing/Temporary/LastTest.log')
    dump(P/'FINAL-PINS.json',dict(complete=True,worker='W098',all_writers_closed_before_seal=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_original_plan_and_main_pins_unchanged=True,
        candidate_dynamics_sha256=plan['candidate_sha256'],files=files,generated_audio_saved=0,vendor_loads=0,
        verdict=result['verdict'],true_acceptance=False))
    print(json.dumps(dict(verdict=result['verdict'],candidate=plan['candidate_sha256'],final_pins_sha256=sha(P/'FINAL-PINS.json'))))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
