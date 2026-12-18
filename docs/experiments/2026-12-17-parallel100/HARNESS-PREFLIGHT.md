# Avoid repeated harness failures

Apply to future unfrozen execution setup; never rewrite earlier frozen evidence or equations.

1. Use readable normal Python/C++ formatting. Compile every generated Python script with compile(source,filename,"exec") or ast.parse before freezing/executing it. Draft compiler fixes may precede scientific freeze; preserve any earlier error. Do not copy token errors such as else2/else144.
2. Calculate grid/domain/panel counts programmatically from actual lists, never mental multiplication. Verify every intended case/index exists before outputs. Match actual frozen order in coverage reports.
3. JSON scalar conversion must handle NumPy bool/int/float, use allow_nan=False and explicit tagged nonfinite values with zero/undefined flags. Test serialization of a fixture before the long pipeline. Preserve any prior reporting failures additively.
4. Each E### owns unique output/log/error paths. Do not reuse a generic error.json or run.log between experiments. Old files are readonly; fail on accidental overwrite. Close all writers before final pins; do not append a final stdout print after sealing that log.
5. Validate source archives against real tracked paths first. Source-only include/tools/tests/plugin/mpc/CMakeLists.txt; avoid absent src/cmake entries and published docs. Always use absolute archive output paths and lane-local compiler caches.
6. Oracle payload schema must include required bounds, control arrays/counts, frames/endpoints, array shape/finite and exact pins. Validate against a known-good payload WITHOUT loading Waves first. No new oracle permission is granted by this file.
7. Canonical predictions come ONLY from CURRENTMAIN224-PREDICTIONS.json predictions. Primary means are one whole-array record percase, not named full aliases; preserve all original named windows for gates and count duplicates honestly.
8. ARM64 Mac long double is binary64 here; do not call it extended precision. Use independent Decimal/Fraction/fsum where appropriate and state actual precision.
9. No numerical or model fallback after outcomes. Reporting-only corrections remain separate frozen files. Test execution errors and model failures are different outcomes; both retained.
