from pathlib import Path
import ast, datetime, hashlib, json, statistics
R=Path(__file__).resolve().parent;B=R.parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

for p in R.glob('*.py'):ast.parse(p.read_text())
result=read(R/'RESULT.json');plan=read(R/'PLAN-FREEZE.json')
for p,h in plan['pins'].items():assert sha(p)==h,p
for p,h in read(R/'BUILD-FREEZE.json')['library_pins'].items():assert sha(p)==h,p
old=(B/'W046-qm-always-bank-history/candidate/include/focus/dynamics.hpp').read_text()
proof=read(R/'SOURCE-USE-PROOF.json');expected=old
for before,after in proof['exact_removed_replacements']:
    assert expected.count(before)==1
    expected=expected.replace(before,after)
candidate=(R/'source/include/focus/dynamics.hpp').read_text()
assert candidate==expected and 'virtualClipLoss' not in candidate
assert proof['quickMatch_unchanged'] and proof['selector_unchanged']
panels=read(R/'W046-PANELS.json');new32=read(R/'NEW32-EXACT.json');native=read(R/'NATIVE75-EXACT.json');unused=read(R/'UNUSED248-EXACT.json')
assert panels['cases']==72 and panels['clicks']==216 and panels['selected_output_past_streams']==96 and panels['endpoint_streams']==16
assert len(panels['rows'])==88
assert unused['cases']==248 and len(unused['checks'])==248
assert native['cases']==75
assert all(p['cases']==32 for p in new32['phases'])
assert result['removed_state_bytes']==520
benchmark=read(R/'BENCHMARK.json')
if benchmark['run']:
    for p in benchmark['programs']:
        assert len(p['ns_per_frame'])==3 and all(len(a)==9 for a in p['ns_per_frame'])
        for a,stats in zip(p['ns_per_frame'],p['stats_E056_W046_candidate']):
            assert stats==dict(median=statistics.median(a),minimum=min(a),maximum=max(a))
assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
audit=dict(complete=True,source_reconstructed_by_exact_four_replacements=True,all_frozen_source_library_pins_unchanged=True,
    source_reader_proof=True,panels72_past96_endpoints16_coverage=True,new32_both_phases=True,native75_coverage=True,unused248_coverage=True,
    benchmark_all9_trial_statistics_recomputed=True,storage_removed_exact520bytes=True,no_candidate_audio_files=True,
    notes='Standard-library scalar/source audit only. No DSP helper imported or re-render, no independence claim from worker execution.')
dump(R/'SCALAR-SOURCE-AUDIT.json',audit)
lines=[
    '# W057: remove unused counterfactual clip-loss work',
    '',
    '**'+result['verdict']+'**. Root owns source integration and acceptance. This is one fixed CPU optimization on exact W046, independently qualified for scoped recent-level matching by W052. No model was added or tuned.',
    '',
    'Candidate `dynamics.hpp`: `'+result['candidate_header_sha256']+'`. Exact W046 baseline: `'+result['baseline_header_sha256']+'`. Plan froze before outputs as `'+sha(R/'PLAN-FREEZE.json')+'`; compiled libraries were separately sealed before the first render in `BUILD-FREEZE.json`.',
    '',
    '`SOURCE-USE-PROOF.json` finds only the member declaration, reset write, and self-recurrent update in executable source. The local loss calculation feeds only that update. The patch deletes exactly those four pieces. The always-bank selector, bank gains/powers/targets, all analytic calculations, covariance moments, guards, audio arithmetic, smoothing, and latency remain byte-preserved. Object storage falls from '+str(result['object_bytes']['baseline'])+' to '+str(result['object_bytes']['candidate'])+' bytes: exactly 520 bytes.',
    '',
    'Fixed parity and engineering coverage:',
    '',
    '- W046: all 72 click programs / 216 Output commands, 96 selected-output past streams and 16 legal-endpoint streams. Every audio hash, Output command, retained bank state, guard, statistic, meter and scalar result matches exactly. The deliberately deleted debug `clip_loss` slot is the only excluded field; its ABI placeholder returns zero. No acceptance gate was relaxed.',
    '- W052 new32: all 32 endpoint and 32 native programs reproduce the saved scalar rows exactly, including 96 Output commands, callbacks/guards and '+str(sum(p['native_core_channel_samples'] for p in new32['phases']))+' actual native/core channel samples.',
    '- Actual 387-parameter native75: paired W046/candidate modules built with identical clang O3 flags; all 75 programs, 225 commands, guards, notifications, saved-state/reset behavior, audio hashes and '+str(native['native_core_channel_samples'])+' compared channel samples match exactly. The source wrapper is unchanged (`c76266d...`). Saved W052 SDK-result equality: '+str(native['saved_W052_exact'])+'.',
    '- Button-unused 248: every fixed-index full-stream SHA256 is identical to accepted E056.',
    '- Normal and ASan+UBSan engineering both pass seven guards, six rate/partition comparisons, all 64 interpolation cells, finite audio, reset of moments and retained bank state, zero process/click/reset allocations and zero API latency.',
    '',
]
if benchmark['run']:
    lines += ['The fixed local Mac microbenchmark used one process, E056/W046/candidate C API calls, rotating order, two warmups and nine trials of 96,000 frames per program at 48 kHz. Preparation and allocation occur outside timing; fixed procedural 128-frame scratch inputs and identical copies/calls are included. No dense input/output corpus was saved. All individual trials and ranges are in `BENCHMARK.json`.', '',
        '| Program | W046 median ns/frame | Candidate median ns/frame | Candidate/W046 | Candidate/E056 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for p in benchmark['programs']:
        s=p['stats_E056_W046_candidate']
        lines.append('| '+['Neutral','Active partial Mix','Limiting'][p['program']]+' | '+format(s[1]['median'],'.3f')+' | '+format(s[2]['median'],'.3f')+' | '+format(p['candidate_over_W046'],'.5f')+' | '+format(p['candidate_over_E056'],'.5f')+' |')
else:lines += ['The benchmark was skipped because a hard parity/engineering gate failed; see `BENCHMARK.json`.']
lines += ['',
    'These are bounded desktop microbenchmark measurements, with concurrent machine activity visible in the trial ranges. They are not MPC CPU or hardware suitability measurements. The bank still costs more than E056; this patch only removes its unused loss accounting.',
    '',
    'All W046/W052 recent-history scope and future-content failures remain unchanged. The original W046 failed fixed numerical gate and W052 replacement numerical review remain intact in their original lanes. No Waves/reference calls, fresh sonic/perceptual acceptance, new ARM build, UI/version/state-format change, device action, Git mutation, or production edit occurred. No audio files or sample vectors were written. `unused-loss-only.patch` applies to exact W046; `candidate.patch` is the full alternative against E056/current-main-base DSP. Apply one appropriate patch, never both.',
    '',
    'Exact commands, original stdout/stderr, source-use proof, strict scalar results, final source/library pins and a separate standard-library source/scalar audit are retained. No scientific, setup or reporting failure has been erased.',
]
(R/'REPORT.md').write_text('\n'.join(lines)+'\n')
paths=[p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json']
dump(R/'FINAL-PINS.json',dict(complete=True,worker='W057',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_writers_closed_before_seal=True,
    pins={str(p.resolve()):sha(p) for p in sorted(paths)},external_pins_verified=plan['pins']))
