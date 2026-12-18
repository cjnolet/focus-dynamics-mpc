Additive adapter for the same W038 reference experiment. The original PLAN, generator, scorer and FINAL-PINS remain immutable.

Use the existing repository virtual environment:

```
"PRIVATE-WORKSPACE/focus-dynamics-mpc/.venv/bin/python" root_capture_adapter.py --destination /absolute/path/to/NEW_CAPTURE_DIRECTORY
```

`--destination` must not exist. The adapter creates `capture-plan.json`, `SCHEMA.json`, `ADAPTER-RESULT.json` and two shared input NPY/raw pairs, preserving the exact eight cases/order and frozen source. It never loads or starts the capture host. Root must independently freeze the existing host/component/cached validation and execute the same eight scientific streams once, with no replacement after an outcome.

After capture, root supplies a JSON attestation with these four booleans explicitly true:

```
{
  "root_serialized_capture": true,
  "cached_validation_uint32_exact": true,
  "component_pins_verified": true,
  "once_only_no_retry": true
}
```

Convert and score the existing result:

```
python analyze_host_report.py \
  --capture-plan /absolute/path/capture-plan.json \
  --host-report /absolute/path/HOST-REPORT.json \
  --attestation /absolute/path/ROOT-ATTESTATION.json \
  --output /absolute/path/NEW_W038_REFERENCE_RESULT.json
```

This verifies every case/frame/order, normalized request/readback/parser, public inverse float, before/after/final API latency, raw length and SHA. It writes a strict scalar `NEW_W038_REFERENCE_RESULT-MANIFEST.json` with the original scorer's required keys, then invokes the unchanged `root_protocol.analyze`. A local reader binding accepts each existing raw float32 pair directly; it does not create a duplicate NPY reference corpus, change global NumPy, modify any score/mask/gate or run processing. Capture inputs and root-authorized reference files remain root-owned. All original input/full-waveform frames are retained for the analysis.

`ROOT-CAPTURE-ADAPTER-FREEZE.json` pins both new helper sources before scientific capture. `ROOT-CAPTURE-ADAPTER-TEST.json` records the eight-case schema/materializer check and complete temporary-directory cleanup. No old file was rewritten.
