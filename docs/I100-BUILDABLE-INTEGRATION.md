# Buildable I100 desktop experiment (unreleased)

The actual Processor and owned feedback headers from the sample-exact I100 VST3
are integrated into the plugin build. Version remains 0.5.5. No 1.0 release,
new installed plugin, or catalog submission is part of this source integration.

Enable the experiment explicitly in a fresh desktop build directory:

```sh
cmake -S . -B build/i100 -DCMAKE_BUILD_TYPE=Release \
  -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_EXPERIMENTAL_I100_FEEDBACK=ON \
  -DFOCUS_JUCE_SOURCE_DIR=/path/to/reviewed-JUCE-8.0.12
cmake --build build/i100 --parallel
ctest --test-dir build/i100 --output-on-failure
```

The option defaults OFF. Its off branch reconstructs the H100 Processor and
retains the hardened original wrapper generator. The opt-in branch selects the
pinned I100 generator at configure time, writes only outside JUCE, refuses a
different existing destination, and checks the complete generated C++ against
the tested wrapper after disclosed CRLF-to-LF normalization. Definitions and
headers are private to the desktop Processor and VST3 targets; no SDK checkout,
shared JUCE interface, core DSP equation, or native MPC feedback path is changed
by enabling this option.

A fresh macOS arm64 Release build passed all twelve configured CTests and strict
signature verification. Its actual VST3 reproduced every original sample-stream
hash across twelve music profiles and two neutral onset cases, using the frozen
inputs, physical requests, callbacks, metadata and onset gates. This replay made
zero reference/native-oracle loads and retained no output audio. No new RMS
statistics were computed; the twelve complete streams reproduce the prior I100
sample-exact results. See the [sanitized integration measurements](measurements/2026-12-19-i100-buildable-integration.json)
and [original music evidence](IDX-LIVE-I100-REAL-MUSIC.md).

## Qualification limits

Fresh instances and complete integer-Hz request histories are caller
preconditions. They are not a reliable runtime fence: the framework can round
fractional physical requests before capture. General saved-state restore,
reset/reprepare, fractional history and concurrent writers are unqualified;
the incoming history image is not fully reset across those lifecycle events.
The experimental route can synchronously lock, retain controller references,
and call controller/host notifications from processing. Callback thread legality
and real-time behavior across hosts have not been qualified. This option is
an explicit research build, not a production-safety switch.

The rejected I099 safeguard is excluded. Other hosts, full-song listening/ABX,
and the native MPC feedback port remain separate work. The installed MPC 0.5.5
preview is the H100 native candidate, not this sample-exact VST3. Reported MPC
Priority display and Threshold dial issues are being addressed separately.
The user has put release/catalog publication on hold.

Focus-owned source is MIT licensed by the owner's choice. External JUCE and SDK
licenses remain applicable; their implementations are not bundled here.
