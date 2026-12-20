# Quick Match A/B audit, 0.4.2 baseline

The user clarified that Quick Match sets Output to match input for a quick A/B comparison. This audit tests that function directly in the actual native Focus plugin, separately from exact IDX editor behavior.

Quick Match met the one-click level goal in the normal cases with Mix 100. Partial Mix and strong limiting exposed limits to that workflow. This audit used the actual Focus 0.4.2 native MPC ABI: 24 cases at 48/96 kHz and 72 button actions.

All 72 actions preserved persistent parameters 1–11, changed only Output (index 0), reset Quick Match (index 12) to zero, moved Output in the correction direction, and respected its -30 to +24 dB range. All 13 parameter IDs and saved-state recall remained intact. The independently traced Focus meter predicted each Output setting within 0.00000382 dB. These control checks are separate from achieving a level match.

The level goal was within 0.1 dB of input in a trailing 1-second stereo RMS window after 2 seconds of settling. One click met it in 12/24 cases: all 10 normal Manual/Auto cases, plus 2 Mix 0 cases already at the input level. The normal cases were within 0.00549 dB after one click. Ten reachable partial-Mix/limiter cases missed that one-click goal; two over-unity cases were constrained by the limiter and Output range.

| Conditions, at both rates | Cases | Residual after one click | Residual after 3 clicks |
|---|---:|---:|---:|
| Mix 100, Manual/Auto, below limiting | 10 | within 0.00549 dB | within 0.0101 dB |
| Mix 0, Manual; already matched | 2 | 0 dB | 0 dB |
| Mix 35, Manual | 2 | -0.594 to -0.591 dB | -0.278 to -0.272 dB |
| Mix 35, Auto | 2 | +0.584 to +0.588 dB | +0.224 to +0.230 dB |
| Mix 75, Manual | 2 | -0.552 to -0.546 dB | -0.040 to -0.028 dB |
| Mix 100, strongly boosted Output | 2 | +10.358 to +10.362 dB | -0.0240 to -0.0239 dB |
| Mix 35, strongly boosted Output | 2 | +4.712 to +4.714 dB | +1.1188 to +1.1189 dB |
| Mix 100, over-unity input with 1.6 peak | 2 | -4.182 to -4.178 dB | unchanged; Output reaches +24 dB |

Positive residual means output louder than input. By click 3, 16/24 cases were within 0.1 dB. Six reachable partial-Mix/limiter cases remained outside, along with the two infeasible over-unity cases.

Output controls the wet contribution, so applying the overall measured offset does not exactly invert a partial Mix. Limiting can flatten Output's response: the first reduction in the boosted Mix 100 case left audio level unchanged, while click 3 matched it. In the over-unity case, input RMS exceeded the limiter ceiling. At Mix 0, small Output drift of about 0.01 dB had no audible dry-path effect; it followed the phases of current-input and delayed-output exponential meters.

Each fresh instance received 3 seconds of stable procedural tone/bus input. A click acted after its 128-frame trigger block. Actual native audio fed an independent trace of Focus's nominal 300 ms exponential stereo-power meter; each reported RMS window used the final second of a subsequent 2-second settle. No waveform alignment or gain fit was used. The exact IDX Quick Match action, algorithm and window remain unverified. Production code, artifacts and devices were unchanged; no IDX queries or raw audio writes occurred.

The native artifact SHA-256 is `748b4502ac14db0fa0ce70cc0cccaaf17d077442a275c723e51ab14a44467142`; native and DSP source hashes matched before/after. No automate/display callbacks were observed by this test host; MPC UI behavior was not tested.

The [sanitized result](measurements/2026-12-16-native-quickmatch-0.4.2.json) retains every case and source/artifact hash. Full scalar windows and parameter states remain in the local ignored `measurements/native-quickmatch-audit-20261216/` directory. Reproduce with the [ABI host](../scripts/verify_native_quickmatch.cpp) and the existing 0.4.2 plugin, from the repository root:

```sh
clang++ -std=c++17 -O2 \
  -isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1 \
  -I"/path/to/mpc-plugin-builder-sdk/framework" \
  scripts/verify_native_quickmatch.cpp -o /tmp/native_quickmatch_audit
/tmp/native_quickmatch_audit \
  "/path/to/focus-dynamics-mpc/mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib" \
  402 > /tmp/native-quickmatch-audit.json 2> /tmp/native-quickmatch-audit.log
```

The published host adds a scope comment and clarifies JSON guard names; its signal, audio processing and checks are unchanged. A zero exit status covers controls/state/range and the ten normal full-wet guards. It does not mean the partial-Mix/limiter level goal passes. Published host source SHA-256: `320437f5d43b2326d352b97937ebc22d5619e0b346002a0b104f6bf303520b61`. The original audited private host SHA-256 was `0c0b1cc090edb7e6ee77d9e79ab8b5da929789c6b73a6d224b71f21c1b24be6b`.
Original audited test-host executable SHA-256: `1f8ab94680e88cf7c8b44362d1caee2661143389107c45f7eddbca954fd51ed4`.
Compiler: Apple clang 21.0.0 (`clang-2100.3.34.2`). Exact local commands and the ABI-header hash are in the concise JSON.

The published reproducer was compiled and rerun against that same frozen native artifact. After normalizing only the renamed JSON guard keys, every reported value equals the original audit exactly: 12/24 one-click and 16/24 three-click goals pass. The report records both executable and output hashes. DSP source and the native binary still match their audited hashes.

The original reproducer is preserved at commit `647ddc4`. The current host additionally accepts an expected native-version argument; use `402` for this historical baseline and `500` for the zero-latency 0.5.0 build. This does not change the dated audit results or their source hashes.
