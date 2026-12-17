# FOCUS / IDX Live: ten-agent development results

The ten-worker batch tested ten DSP variants across eight model lanes and two behavior/format lanes against source commit `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`. An additional fixed coordinator interaction was also tested. **No experimental DSP candidate qualified for promotion.** This archive changes documentation and research artifacts only.

Read [RESULTS.md](RESULTS.md) for the coverage table and findings. [RESULTS.json](RESULTS.json) holds the consolidated status. Each lane retains its scalar scores, failure records, prospective design/gate records and available source diff. Patches are rejected research prototypes; do not apply them as production fixes.

The unchanged release baseline contains 224 full streams and 4259 named windows (4483 records), all previously seen development evidence. Only the two curve-smoothing arms completed every record. Other model lanes stopped at declared necessary failures; their partial coverage is explicit. Independent workers and saved-array reviews do not make this fresh validation. No listening or ABX test established audible identity.

The baseline requires preservation of strict passes (relative RMS and peak error both ≤1e-4), per-record regression limits of max(.001, .05 × baseline), no per-case increase in unexpected clipping count, and unchanged means in all declared nested scopes. Comparisons retain the original inputs, controls, event boundaries and raw128 blocks; no gain, phase or time fitting is used. All observed API signal-latency readbacks remain zero; control timing and filter phase are separate quantities. No audio delay was added.

Root independently verified 8191 pin checks across 3665 unique files and rescored 537 saved complete arrays. The saved-array review includes additive engineering outputs and is broader than some lanes’ original necessary scoring; it does not expand their original coverage claims.

Two reporting details matter:

- Lane05 has 146 newly clipped **locations** in case08, while its total unexpected clipping count falls from 1273 to 1198. Its 427 material regressions still reject it. The original worker wording is retained with an explicit correction.
- Lane08 retains the original v1 extra exact-float64 preflight stop and a separate same-source v2 sonic diagnostic under the originally requested static tolerance. Both are reported; v1 was not relabeled a pass. The sonic diagnostic fails case08.

The native wrapper is bit-exact to the core at its actual exposed values, while tiny nominal-versus-exposed float differences can trigger large core changes. The native 387 IDs, four programs, UID FQsg, state v2/8944 bytes and FreqHeads contract remain unchanged. Quick Match tests identify level-target misses in FOCUS, but the actual IDX button algorithm was not measured and no direct IDX Quick Match mismatch is claimed.

Licensed reference audio, input/output waveforms, dense arrays, binaries, raw state chunks and SDK/vendor code are excluded. Paths beginning PRIVATE-RESEARCH, PRIVATE-WORKSPACE or PRIVATE-WORKTREES identify omitted local artifacts. SHA-256 hashes preserve their provenance. The public scalar records alone cannot recreate the licensed reference captures. [PUBLICATION-MANIFEST.json](PUBLICATION-MANIFEST.json) records both original and sanitized hashes; original hashes mentioned inside copied reports refer to the private originals.

No production DSP, MPC UI, plugin version, installed plugin or device was changed by these experiments or this publication.
