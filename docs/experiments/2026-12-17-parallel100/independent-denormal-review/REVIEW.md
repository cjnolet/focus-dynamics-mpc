# ARM64 denormal environment explains the fresh native/CAPI mismatch

The additive diagnostic confirms the FPCR hypothesis. All 24 fresh native renders reproduce their original raw SHA-256 hashes. The default CAPI environment reproduces the original 20 exact streams and four mismatches. Setting only ARM64 FPCR.FZ bit24 around each unchanged CAPI process call yields bit-exact native/CAPI output in all24 streams, for main and clean E056 across all12 original fresh cases.

| Fresh case | Models | Default mismatch samples per model | Default maximum error | FZ-scoped result |
| --- | --- | ---: | ---: | --- |
| bootstrap05,48kHz | main and clean E056 | 561 | 1.1390987060680719e-38 | Bit-exact |
| bootstrap05,96kHz | main and clean E056 | 2870 | 1.1720671951680883e-38 | Bit-exact |
| Other10 cases | main and clean E056 | 0 | 0 | Bit-exact |

Every differing sample in the default condition is a subnormal float32 tail; no differing sample has a normal float32 value on either side. These are measured execution-environment differences. The original default-condition mismatch flags and exact errors remain in `REVIEW.json`, alongside the new scoped result. The original root-native236 results were not edited or waived.

The SDK's `ScopedDenormalsOff` enables FZ for `internalProcess` and restores the saved register. This review compiled an independent additive C++ function-pointer shim with the same scope boundary. Preparation, input/parameter conversion, Python allocation and comparison remain outside the scope. The process-call shim saves all FPCR bits, sets savedFPCR OR16777216, calls the original CAPI process symbol, then restores the exact savedFPCR. No DSP, SDK, native host, shared helper or production source changed.

All80,652 process calls recorded FPCR0→16777216→0 and checked the surrounding caller register. Eight known configurations also test preservation of non-FZ rounding/default-NaN bits and pre-enabled FZ, normally and under ASan/UBSan. Both unit runs pass. All native hashes, original parameter readbacks, state/fresh-instance checks, raw128 calls shortened only at original event boundaries, measured API0 readings and native output onsets are retained. There is no audio fit, added reset, priming, alignment or delay.

The protocol/source/library/data/native-hash pins were frozen before any unit test or replay: `FREEZE.json` SHA-256 `1ad831e1c9e11dae0f3f812eb1df38597217d2abe5fca2f1519532ac05d5d0f7`. Each case used a `TemporaryDirectory`; all new input/config/output/state files were removed after the case. Only scalar diagnostic reports, sources, the compiled shim/unit tests and pins remain. No Waves instance or device was accessed. This is engineering evidence, adds no experiment to the100 count, and makes no sonic-identity or model-acceptance claim.

For later readback-matched native verification:

```python
ScopedCore = scoped_core.make_scoped_core(core_host.Core, shim_library)
with ScopedCore(core_library, sample_rate) as core:
    y = core.process(x, controls)
```

`scoped_core.py` reuses the existing core-host constructor, marshalling, latency and lifecycle; its proxy scopes only the final foreign process call. `fpcr_scope.cpp` is explicitly ARM64-only and fails compilation on other architectures. Do not silently treat this diagnostic as an implementation for the SDK's separate ARM32 or x86 denormal modes.
