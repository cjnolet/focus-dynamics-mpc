W055 is ready for the root coordinator's independently reviewed serialized acquisition. The worker has not loaded Waves or called the root driver. See ROOT-ACQUISITION-REQUEST.json for hashes and the exact command arguments.

Run only as root coordinator, choosing a new, nonexistent destination:

```sh
"PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python" \
  "PRIVATE-RESEARCH/workers100e/W055-autogain-fullwet-equal-target/root_acquire.py" \
  --destination "/absolute/path/to/NEW_ROOT_ORACLE08_DIRECTORY" \
  --root-serialized
```

The driver rechecks the scientific freeze, owned scripts, original host and reference component pins. It first runs the one existing cached validation program and requires its complete raw uint32 output to equal the pinned original with reported latency zero. It then captures exactly eight new scientific streams in frozen order, with a fresh plugin per program and the reused original raw128 host.

Each scientific input is generated from exact W038 equations in a root-owned TemporaryDirectory. Both input files and temporary host work are removed before the next stream; only the authorized raw reference, its readback report and hashed transient capture plan remain. Input paths in retained plans intentionally identify deleted transient files; their hashes preserve provenance. The complete input corpus is never materialized. On failure, retain ERROR.json and every completed raw reference; do not silently repeat captures or replace the destination.

The driver verifies every normalized control request/readback, public inverse control, event boundary, full shape/finite result and reported before/after/final latency. ACQUISITION-RESULT.json supplies the required root attestation. The unchanged frozen protocol immediately scores all four pairs, all nine original windows and all stereo/MID/SIDE quantities, retaining both the raw comparison and known public-control-encoding correction. REFERENCE-RESULT.json is scalar only. It adds no signal alignment or artificial delay.

Auto Output is exactly −18 dB at Mix100. Manual Output comes from the pre-existing float32 Threshold/Knee makeup law; it was selected before any new reference. Hard targets match bit-for-bit. Soft normalized Output cannot represent the desired physical float exactly, leaving one target quantum. The prescribed actual-control smoother ratio corrects that known encoding difference without estimating a gain from audio; raw pair errors remain explicit.

Prefix and headroom guards, strict/strong gates and two-rate interpretation are in PLAN-FREEZE.json. A passing full-wet relation would constrain the already measured partial-Mix discrepancy; it would not identify a unique routing or establish sonic identity. A failing relation would retain internal nonlinearity and Auto/Output-dependent processing as alternatives. No production correction is proposed by this experiment.
